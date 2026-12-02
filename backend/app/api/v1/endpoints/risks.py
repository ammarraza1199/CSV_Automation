"""
Multi-Methodology Pharmaceutical Risk Intelligence endpoints.
Supports 8 methodologies:
1. FMEA (Failure Mode and Effects Analysis)
2. 5x5 Risk Matrix
3. HAZOP (Hazard and Operability Study)
4. Fault Tree Analysis (FTA)
5. HACCP (Hazard Analysis Critical Control Point)
6. Bowtie Analysis
7. Cybersecurity Risk Assessment (NIST CSF 2.0)
8. AI Risk Assessment (NIST AI RMF 1.0)

Includes explainable methodology recommendations, mitigation tracking,
and consolidated ICH Q9(R1) risk register.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.project import Project, ProjectMembership
from app.models.risk import (
    Risk,
    RiskVersion,
    RiskMitigation,
    RiskReview,
    RiskMethodologyRecommendation,
)
from app.schemas import PaginatedResponse, RiskCreate, RiskResponse, RiskUpdate
from app.services.audit import record_event
from app.services.risk_engine.methodologies import normalize_any_risk_level
from app.services.risk_engine.recommender import recommend_risk_methodology

router = APIRouter(prefix="/projects/{project_id}/risks", tags=["Risks"])

WRITE_ROLES = {"administrator", "csv_engineer", "validation_engineer"}
APPROVAL_ROLES = {"administrator", "qa_reviewer", "system_owner"}


def calculate_risk_level(scores: dict | None) -> str:
    """Calculate deterministic risk level based on FMEA scoring.
    Severity (1-5), Occurrence (1-5), Detectability (1-5) -> RPN = S * O * D
    RPN >= 50 -> Critical
    RPN >= 25 -> High
    RPN >= 10 -> Medium
    RPN < 10  -> Low
    """
    if not scores or not isinstance(scores, dict):
        return "Not assessed"
    severity = int(scores.get("severity", 1))
    occurrence = int(scores.get("occurrence", 1))
    detectability = int(scores.get("detectability", 1))
    rpn = severity * occurrence * detectability
    if rpn >= 50 or severity >= 5:
        return "Critical"
    elif rpn >= 25 or severity >= 4:
        return "High"
    elif rpn >= 10:
        return "Medium"
    else:
        return "Low"


async def _check_project_access(project_id: uuid.UUID, user, db: AsyncSession) -> None:
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user.role == "administrator":
        return
    result = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")


async def _get_risk(project_id: uuid.UUID, risk_id: uuid.UUID, db: AsyncSession) -> Risk:
    result = await db.execute(
        select(Risk).where(Risk.id == risk_id, Risk.project_id == project_id)
    )
    risk = result.scalar_one_or_none()
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found")
    return risk


# --- Multi-Methodology Pydantic Request Models ---

class MethodologyRecommendRequest(BaseModel):
    system_name: str
    system_type: str | None = None
    gamp_category: int | None = None
    intended_use: str | None = None
    has_ai_components: bool = False
    is_continuous_process: bool = False


class MitigationCreateRequest(BaseModel):
    action_title: str
    description: str
    mitigation_type: str = "PREVENTIVE"  # PREVENTIVE, DETECTIVE, CORRECTIVE
    assigned_to_id: uuid.UUID | None = None
    target_completion_date: datetime | None = None


class MitigationUpdateRequest(BaseModel):
    status: str | None = None  # OPEN, IN_PROGRESS, COMPLETED, VERIFIED_EFFECTIVE
    verification_notes: str | None = None
    actual_completion_date: datetime | None = None


# --- Standard CRUD Endpoints ---

@router.get("", response_model=PaginatedResponse[RiskResponse])
@router.get("/", response_model=PaginatedResponse[RiskResponse], include_in_schema=False)
async def list_risks(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
    methodology: str | None = Query(None),
):
    """Lists project risks with optional status and methodology filtering."""
    await _check_project_access(project_id, user, db)
    base = select(Risk).where(Risk.project_id == project_id)
    if status_filter:
        base = base.where(Risk.status == status_filter)
    if methodology:
        base = base.where(Risk.methodology == methodology)

    count_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = count_result.scalar() or 0

    query = (
        base.order_by(Risk.created_at.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    items = result.scalars().all()

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size if total > 0 else 0,
    )


@router.post("", response_model=RiskResponse, status_code=status.HTTP_201_CREATED)
async def create_risk(
    project_id: uuid.UUID,
    body: RiskCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Creates a risk item in any of the 8 supported methodologies."""
    await _check_project_access(project_id, user, db)
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot create risk assessments.",
        )

    result = await db.execute(
        select(func.count(Risk.id)).where(Risk.project_id == project_id)
    )
    count = result.scalar() or 0
    risk_id = f"RSK-{count + 1:03d}"

    methodology = body.methodology or "fmea"
    pre_level = body.calculated_pre_risk_level or normalize_any_risk_level(methodology, body.pre_mitigation_scores or {})
    post_level = body.calculated_post_risk_level or normalize_any_risk_level(methodology, body.post_mitigation_scores or {})

    risk = Risk(
        project_id=project_id,
        risk_id=risk_id,
        current_version=1,
        status="draft",
        methodology=methodology,
        methodology_data=body.methodology_data,
        normalized_risk_level=pre_level,
        category=body.category,
        source_finding_id=body.source_finding_id,
        failure_mode=body.failure_mode,
        cause=body.cause,
        effect=body.effect,
        impact_description=body.impact_description,
        current_controls=body.current_controls,
        proposed_controls=body.proposed_controls,
        rationale=body.rationale,
        pre_mitigation_scores=body.pre_mitigation_scores,
        post_mitigation_scores=body.post_mitigation_scores,
        calculated_pre_risk_level=pre_level,
        calculated_post_risk_level=post_level,
        is_ai_generated=body.is_ai_generated,
    )
    db.add(risk)
    await db.flush()

    version = RiskVersion(
        risk_id=risk.id,
        version_number=1,
        status="draft",
        snapshot={
            "failure_mode": risk.failure_mode,
            "methodology": methodology,
            "pre_scores": risk.pre_mitigation_scores,
            "pre_level": pre_level,
        },
        change_reason=f"Initial {methodology.upper()} risk assessment entry",
        changed_by_id=user.id,
    )
    db.add(version)

    await record_event(
        db,
        event_type="risk.created",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="risk",
        artifact_id=str(risk.id),
        artifact_version=1,
        description=f"Risk {risk_id} ({methodology.upper()}) created with initial level '{pre_level}'",
    )
    await db.commit()
    await db.refresh(risk)
    return risk


@router.get("/{risk_id}", response_model=RiskResponse)
async def get_risk(
    project_id: uuid.UUID,
    risk_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    return await _get_risk(project_id, risk_id, db)


@router.patch("/{risk_id}", response_model=RiskResponse)
async def update_risk(
    project_id: uuid.UUID,
    risk_id: uuid.UUID,
    body: RiskUpdate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot modify risk assessments.",
        )
    risk = await _get_risk(project_id, risk_id, db)

    update_data = body.model_dump(exclude_unset=True)
    change_reason = update_data.pop("change_reason", "Risk assessment update")

    meth = update_data.get("methodology", risk.methodology)
    if "pre_mitigation_scores" in update_data:
        update_data["calculated_pre_risk_level"] = normalize_any_risk_level(meth, update_data["pre_mitigation_scores"])
        update_data["normalized_risk_level"] = update_data["calculated_pre_risk_level"]
    if "post_mitigation_scores" in update_data:
        update_data["calculated_post_risk_level"] = normalize_any_risk_level(meth, update_data["post_mitigation_scores"])

    for field, value in update_data.items():
        setattr(risk, field, value)

    # Controlled re-approval: if previously accepted, revert to draft upon modification
    if risk.status == "accepted" and "status" not in update_data:
        risk.status = "draft"

    risk.current_version += 1
    version = RiskVersion(
        risk_id=risk.id,
        version_number=risk.current_version,
        status=risk.status,
        snapshot={
            "failure_mode": risk.failure_mode,
            "methodology": risk.methodology,
            "pre_scores": risk.pre_mitigation_scores,
            "post_scores": risk.post_mitigation_scores,
            "status": risk.status,
        },
        change_reason=change_reason,
        changed_by_id=user.id,
    )
    db.add(version)

    await record_event(
        db,
        event_type="risk.updated",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="risk",
        artifact_id=str(risk.id),
        artifact_version=risk.current_version,
        description=f"Risk {risk.risk_id} updated: {change_reason}",
    )
    await db.commit()
    await db.refresh(risk)
    return risk


@router.post("/{risk_id}/accept", response_model=RiskResponse)
async def accept_risk(
    request: Request,
    project_id: uuid.UUID,
    risk_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Formal QA Reviewer four-eyes risk acceptance."""
    await _check_project_access(project_id, user, db)
    if user.role not in APPROVAL_ROLES:
        await record_event(
            db,
            event_type="risk.unauthorized_approval_attempt",
            actor_id=user.id,
            project_id=project_id,
            artifact_type="risk",
            artifact_id=str(risk_id),
            description=f"Unauthorized risk approval attempt by {user.email}",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only QA reviewer, system owner, or administrator roles may accept risks.",
        )

    risk = await _get_risk(project_id, risk_id, db)
    risk.status = "accepted"
    risk.reviewed_by_id = user.id
    risk.current_version += 1

    version = RiskVersion(
        risk_id=risk.id,
        version_number=risk.current_version,
        status="accepted",
        snapshot={"status": "accepted", "reviewed_by": str(user.id)},
        change_reason=f"Risk accepted by {user.email} ({user.role})",
        changed_by_id=user.id,
    )
    db.add(version)

    await record_event(
        db,
        event_type="risk.accepted",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="risk",
        artifact_id=str(risk.id),
        artifact_version=risk.current_version,
        description=f"Risk {risk.risk_id} accepted by {user.email}",
    )
    await db.commit()
    await db.refresh(risk)
    return risk


# --- Methodology Recommendations, Mitigations, and Unified Register ---

@router.post("/recommend-methodology")
async def api_recommend_risk_methodology(
    project_id: uuid.UUID,
    body: MethodologyRecommendRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """
    Evaluates system characteristics and GAMP classification to provide an
    explainable AI recommendation for the optimal risk assessment methodology.
    """
    await _check_project_access(project_id, user, db)

    recommendation = await recommend_risk_methodology(
        system_name=body.system_name,
        system_type=body.system_type,
        gamp_category=body.gamp_category,
        intended_use=body.intended_use,
        has_ai_components=body.has_ai_components,
        is_continuous_process=body.is_continuous_process,
    )

    rec_record = RiskMethodologyRecommendation(
        project_id=project_id,
        system_name=body.system_name,
        system_type=body.system_type,
        gamp_category=body.gamp_category,
        intended_use=body.intended_use,
        recommended_methodology=recommendation["recommended_methodology"],
        secondary_methodologies=recommendation.get("secondary_methodologies"),
        rationale=recommendation["rationale"],
        risk_factors=recommendation.get("risk_factors"),
    )
    db.add(rec_record)
    await db.commit()

    return recommendation


@router.post("/{risk_id}/mitigations")
async def add_risk_mitigation(
    project_id: uuid.UUID,
    risk_id: uuid.UUID,
    body: MitigationCreateRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Adds an actionable mitigation task conforming to ICH Q9(R1) Risk Control."""
    await _check_project_access(project_id, user, db)
    risk = await _get_risk(project_id, risk_id, db)

    mitigation = RiskMitigation(
        risk_id=risk.id,
        action_title=body.action_title,
        description=body.description,
        mitigation_type=body.mitigation_type,
        status="OPEN",
        assigned_to_id=body.assigned_to_id or user.id,
        target_completion_date=body.target_completion_date,
    )
    db.add(mitigation)
    await record_event(
        db,
        event_type="risk.mitigation_added",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="risk",
        artifact_id=str(risk.id),
        description=f"Mitigation '{body.action_title}' added for Risk {risk.risk_id}",
    )
    await db.commit()
    await db.refresh(mitigation)

    return {
        "id": str(mitigation.id),
        "action_title": mitigation.action_title,
        "description": mitigation.description,
        "mitigation_type": mitigation.mitigation_type,
        "status": mitigation.status,
    }


@router.patch("/{risk_id}/mitigations/{mitigation_id}")
async def update_risk_mitigation(
    project_id: uuid.UUID,
    risk_id: uuid.UUID,
    mitigation_id: uuid.UUID,
    body: MitigationUpdateRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Updates mitigation action progress and logs QA effectiveness verification."""
    await _check_project_access(project_id, user, db)
    await _get_risk(project_id, risk_id, db)

    mitigation = await db.get(RiskMitigation, mitigation_id)
    if not mitigation or mitigation.risk_id != risk_id:
        raise HTTPException(status_code=404, detail="Mitigation not found")

    if body.status:
        mitigation.status = body.status
    if body.verification_notes:
        mitigation.verification_notes = body.verification_notes
    if body.actual_completion_date:
        mitigation.actual_completion_date = body.actual_completion_date

    # If status is VERIFIED_EFFECTIVE, record QA verification stamp
    if body.status == "VERIFIED_EFFECTIVE":
        if user.role not in APPROVAL_ROLES:
            raise HTTPException(status_code=403, detail="Only QA or Admin can verify mitigation effectiveness.")
        mitigation.verified_by_id = user.id
        mitigation.verified_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(mitigation)

    return {
        "id": str(mitigation.id),
        "status": mitigation.status,
        "verification_notes": mitigation.verification_notes,
        "verified_at": mitigation.verified_at.isoformat() if mitigation.verified_at else None,
    }


@router.get("/register/consolidated")
async def get_consolidated_risk_register(
    project_id: uuid.UUID,
    methodology: str | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """
    Returns the unified pharmaceutical risk register consolidating all 8 methodologies.
    Includes normalized risk tiers, counts, and mitigation tracking.
    """
    await _check_project_access(project_id, user, db)

    query = select(Risk).where(Risk.project_id == project_id)
    if methodology:
        query = query.where(Risk.methodology == methodology)
    if status_filter:
        query = query.where(Risk.status == status_filter)

    result = await db.execute(query.order_by(Risk.created_at.asc()))
    risks = result.scalars().all()

    # Calculate summary metrics across all risks
    total_risks = len(risks)
    critical_count = 0
    high_count = 0
    medium_count = 0
    low_count = 0
    methodology_counts: Dict[str, int] = {}

    items = []
    for r in risks:
        norm_level = r.normalized_risk_level or r.calculated_pre_risk_level or "Medium"
        if norm_level == "Critical":
            critical_count += 1
        elif norm_level == "High":
            high_count += 1
        elif norm_level == "Medium":
            medium_count += 1
        else:
            low_count += 1

        meth = r.methodology or "fmea"
        methodology_counts[meth] = methodology_counts.get(meth, 0) + 1

        # Fetch mitigations count
        m_res = await db.execute(
            select(func.count(RiskMitigation.id)).where(RiskMitigation.risk_id == r.id)
        )
        mit_count = m_res.scalar() or 0

        items.append({
            "id": str(r.id),
            "risk_id": r.risk_id,
            "methodology": meth,
            "failure_mode": r.failure_mode,
            "cause": r.cause,
            "effect": r.effect,
            "status": r.status,
            "normalized_risk_level": norm_level,
            "calculated_pre_risk_level": r.calculated_pre_risk_level,
            "calculated_post_risk_level": r.calculated_post_risk_level,
            "methodology_data": r.methodology_data,
            "pre_mitigation_scores": r.pre_mitigation_scores,
            "post_mitigation_scores": r.post_mitigation_scores,
            "mitigations_count": mit_count,
            "source_finding_id": str(r.source_finding_id) if r.source_finding_id else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    return {
        "summary": {
            "total_risks": total_risks,
            "critical": critical_count,
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
            "by_methodology": methodology_counts,
        },
        "items": items,
    }
