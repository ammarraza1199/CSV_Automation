"""
21 CFR Part 11 Compliance Agent API endpoints — intake, applicability assessment,
compliance checking, findings management, and deliverable generation.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.execution import Evidence
from app.models.part11 import (
    Part11Assessment,
    Part11Control,
    Part11Deliverable,
    Part11Finding,
    RegulatorySource,
)
from app.models.project import Project, ProjectMembership
from app.models.requirement import Requirement
from app.models.test_case import TestCase
from app.schemas import (
    Part11AssessmentCreate,
    Part11AssessmentResponse,
    Part11AssessmentUpdate,
    Part11ControlResponse,
    Part11DeliverableResponse,
    Part11FindingResponse,
    RegulatorySourceResponse,
)
from app.services.audit import record_event
from app.services.part11.compliance_checker import ComplianceChecker
from app.services.part11.deliverables_generator import DeliverablesGenerator
from app.services.part11.knowledge_service import (
    OFFICIAL_PART11_CONTROLS,
    OFFICIAL_SOURCES,
    RegulatoryKnowledgeService,
)

router = APIRouter(prefix="/projects/{project_id}/part11", tags=["21 CFR Part 11 Compliance"])

APPROVAL_ROLES = {"administrator", "qa_reviewer", "system_owner"}


async def _check_project_access(project_id: uuid.UUID, user, db: AsyncSession) -> Project:
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user.role == "administrator":
        return project
    result = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")
    return project


@router.get("/controls", response_model=list[Part11ControlResponse])
async def list_regulatory_controls(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Retrieve official 21 CFR Part 11 controls baseline (§ 11.10 - § 11.300)."""
    await _check_project_access(project_id, user, db)
    controls = RegulatoryKnowledgeService.get_all_controls()
    return [
        Part11ControlResponse(
            id=uuid.uuid5(uuid.NAMESPACE_DNS, c["control_id"]),
            control_id=c["control_id"],
            source_id="21-CFR-11",
            clause=c["clause"],
            title=c["title"],
            description=c["description"],
            control_type=c["control_type"],
            default_severity=c["default_severity"],
        )
        for c in controls
    ]


@router.get("/sources", response_model=list[RegulatorySourceResponse])
async def list_regulatory_sources(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """List verified regulatory source documents."""
    await _check_project_access(project_id, user, db)
    return [
        RegulatorySourceResponse(
            id=uuid.uuid5(uuid.NAMESPACE_DNS, s["source_id"]),
            source_id=s["source_id"],
            title=s["title"],
            url=s["url"],
            version=s["version"],
            source_type=s["source_type"],
            is_active=True,
            checksum=None,
            retrieved_at=datetime.now(timezone.utc),
        )
        for s in OFFICIAL_SOURCES
    ]


@router.get("/assessment", response_model=Part11AssessmentResponse | None)
async def get_assessment(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Get active Part 11 applicability assessment."""
    await _check_project_access(project_id, user, db)
    result = await db.execute(
        select(Part11Assessment)
        .options(selectinload(Part11Assessment.findings), selectinload(Part11Assessment.deliverables))
        .where(Part11Assessment.project_id == project_id)
        .order_by(Part11Assessment.assessment_version.desc())
    )
    return result.scalars().first()


@router.post("/assessment", response_model=Part11AssessmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assessment(
    project_id: uuid.UUID,
    body: Part11AssessmentCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Create or update the Part 11 applicability intake assessment (P11-D01)."""
    project = await _check_project_access(project_id, user, db)

    # Check existing version count
    count_res = await db.execute(
        select(Part11Assessment).where(Part11Assessment.project_id == project_id)
    )
    existing = count_res.scalars().all()
    version = len(existing) + 1

    assessment = Part11Assessment(
        project_id=project_id,
        system_name=body.system_name or project.system_name or project.name,
        system_version=body.system_version or project.system_version or "1.0.0",
        intended_use=body.intended_use,
        regulated_process=body.regulated_process or project.business_process,
        system_boundary=body.system_boundary or project.scope_description,
        record_types=body.record_types or ["Batch Records", "Audit Logs", "Analytical Data"],
        applicable_predicate_rules=body.applicable_predicate_rules or ["21 CFR Part 211", "21 CFR Part 820"],
        relies_on_electronic_records=body.relies_on_electronic_records,
        replaces_handwritten_signatures=body.replaces_handwritten_signatures,
        is_open_system=body.is_open_system,
        customer_sops=body.customer_sops,
        status="draft",
        assessment_version=version,
        assessed_by_id=user.id,
        rationale=body.rationale,
    )
    db.add(assessment)
    await db.flush()

    await record_event(
        db,
        event_type="part11.assessment_created",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="part11_assessment",
        artifact_id=str(assessment.id),
        artifact_version=version,
        description=f"Part 11 Applicability Assessment v{version} created by {user.email}",
    )
    await db.commit()

    # Re-fetch with relationships loaded
    result = await db.execute(
        select(Part11Assessment)
        .options(selectinload(Part11Assessment.findings), selectinload(Part11Assessment.deliverables))
        .where(Part11Assessment.id == assessment.id)
    )
    return result.scalar_one()


@router.post("/evaluate", response_model=list[Part11FindingResponse])
async def evaluate_compliance(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Run deterministic and evidence-backed compliance checks against all 17 Part 11 controls."""
    await _check_project_access(project_id, user, db)

    # 1. Fetch active assessment
    assess_res = await db.execute(
        select(Part11Assessment).where(Part11Assessment.project_id == project_id).order_by(Part11Assessment.assessment_version.desc())
    )
    assessment = assess_res.scalars().first()
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Part 11 applicability assessment must be created prior to compliance evaluation.",
        )

    # 2. Gather project artifacts
    reqs_res = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    requirements = reqs_res.scalars().all()

    tc_res = await db.execute(select(TestCase).where(TestCase.project_id == project_id))
    test_cases = tc_res.scalars().all()

    ev_res = await db.execute(
        select(Evidence).join(Evidence.execution)
    )
    evidence_list = ev_res.scalars().all()

    # 3. Run checker
    eval_findings = ComplianceChecker.run_compliance_check(
        assessment=assessment,
        requirements=requirements,
        test_cases=test_cases,
        evidence_list=evidence_list,
    )

    # 4. Upsert findings
    existing_f_res = await db.execute(
        select(Part11Finding).where(Part11Finding.project_id == project_id)
    )
    existing_findings = {f.control_id: f for f in existing_f_res.scalars().all()}

    saved_findings = []
    for ef in eval_findings:
        ctrl_id = ef["control_id"]
        if ctrl_id in existing_findings:
            f = existing_findings[ctrl_id]
            f.status = ef["status"]
            f.finding_description = ef["finding_description"]
            f.observed_condition = ef["observed_condition"]
            f.recommended_remediation = ef["recommended_remediation"]
            f.severity = ef["severity"]
        else:
            f = Part11Finding(
                project_id=project_id,
                assessment_id=assessment.id,
                finding_id=ef["finding_id"],
                control_id=ctrl_id,
                source_clause=ef["source_clause"],
                status=ef["status"],
                finding_description=ef["finding_description"],
                expected_control=ef["expected_control"],
                observed_condition=ef["observed_condition"],
                severity=ef["severity"],
                recommended_remediation=ef["recommended_remediation"],
                remediation_status="open",
            )
            db.add(f)
        saved_findings.append(f)

    await record_event(
        db,
        event_type="part11.compliance_checked",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="part11_findings",
        artifact_id=str(assessment.id),
        description=f"Part 11 compliance evaluation executed across {len(eval_findings)} controls by {user.email}",
    )
    await db.commit()
    return saved_findings


@router.get("/findings", response_model=list[Part11FindingResponse])
async def list_findings(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    status_filter: str | None = Query(None, alias="status"),
):
    await _check_project_access(project_id, user, db)
    query = select(Part11Finding).where(Part11Finding.project_id == project_id).order_by(Part11Finding.control_id.asc())
    if status_filter:
        query = query.where(Part11Finding.status == status_filter)
    result = await db.execute(query)
    return result.scalars().all()


@router.patch("/findings/{finding_id}", response_model=Part11FindingResponse)
async def update_finding(
    project_id: uuid.UUID,
    finding_id: uuid.UUID,
    reviewer_decision: str | None = None,
    remediation_status: str | None = None,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Record human review decision or remediation status on a compliance finding."""
    await _check_project_access(project_id, user, db)
    if user.role == "auditor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Auditor role has read-only access and cannot update compliance findings.",
        )
    f = await db.get(Part11Finding, finding_id)
    if not f or f.project_id != project_id:
        raise HTTPException(status_code=404, detail="Finding not found")

    if reviewer_decision:
        f.reviewer_decision = reviewer_decision
    if remediation_status:
        f.remediation_status = remediation_status

    await record_event(
        db,
        event_type="part11.finding_disposition",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="part11_finding",
        artifact_id=str(f.id),
        description=f"Finding {f.finding_id} ({f.source_clause}) updated: decision='{reviewer_decision}', remediation='{remediation_status}'",
    )
    await db.commit()
    await db.refresh(f)
    return f


@router.post("/deliverables/generate", response_model=list[Part11DeliverableResponse])
async def generate_deliverables(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Generate all 12 Part 11 deliverables defined in GQ-ADLC-P11-URS-001 (P11-D01 to P11-D12)."""
    project = await _check_project_access(project_id, user, db)

    assess_res = await db.execute(
        select(Part11Assessment).where(Part11Assessment.project_id == project_id).order_by(Part11Assessment.assessment_version.desc())
    )
    assessment = assess_res.scalars().first()
    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Part 11 applicability assessment must be completed before compiling deliverables.",
        )

    findings_res = await db.execute(
        select(Part11Finding).where(Part11Finding.project_id == project_id).order_by(Part11Finding.control_id)
    )
    findings = findings_res.scalars().all()

    deliverables_manifests = DeliverablesGenerator.generate_all_deliverables(
        project=project,
        assessment=assessment,
        findings=findings,
        context_data={},
    )

    # Upsert deliverables
    existing_deliv_res = await db.execute(
        select(Part11Deliverable).where(Part11Deliverable.project_id == project_id)
    )
    existing_delivs = {d.deliverable_code: d for d in existing_deliv_res.scalars().all()}

    saved_deliverables = []
    for dm in deliverables_manifests:
        code = dm["deliverable_code"]
        if code in existing_delivs:
            d = existing_delivs[code]
            d.version += 1
            d.content_json = dm["content_json"]
            d.status = "draft"
        else:
            d = Part11Deliverable(
                project_id=project_id,
                assessment_id=assessment.id,
                deliverable_code=code,
                deliverable_title=dm["deliverable_title"],
                version=1,
                status="draft",
                content_json=dm["content_json"],
            )
            db.add(d)
        saved_deliverables.append(d)

    await record_event(
        db,
        event_type="part11.deliverables_generated",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="part11_deliverables",
        artifact_id=str(assessment.id),
        description=f"Generated {len(saved_deliverables)} Part 11 deliverables (P11-D01 to P11-D12) by {user.email}",
    )
    await db.commit()
    return saved_deliverables


@router.post("/deliverables")
async def compile_deliverables_alias(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Compiles the 12 Part 11 deliverables and returns count for UI action."""
    saved = await generate_deliverables(project_id=project_id, user=user, db=db)
    return {
        "status": "success",
        "deliverables_generated": len(saved),
        "deliverables": [Part11DeliverableResponse.model_validate(d) for d in saved],
    }


@router.get("/deliverables", response_model=list[Part11DeliverableResponse])
async def list_deliverables(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    result = await db.execute(
        select(Part11Deliverable)
        .where(Part11Deliverable.project_id == project_id)
        .order_by(Part11Deliverable.deliverable_code.asc())
    )
    return result.scalars().all()


@router.post("/assessment/approve", response_model=Part11AssessmentResponse)
async def approve_assessment(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Four-eyes approval for Part 11 applicability assessment and compliance baseline."""
    await _check_project_access(project_id, user, db)
    if user.role not in APPROVAL_ROLES:
        await record_event(
            db,
            event_type="part11.unauthorized_approval_attempt",
            actor_id=user.id,
            project_id=project_id,
            description=f"Unauthorized Part 11 approval attempt by {user.email} (role: {user.role})",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only QA reviewer, system owner, or administrator roles may approve Part 11 assessments.",
        )

    assess_res = await db.execute(
        select(Part11Assessment).where(Part11Assessment.project_id == project_id).order_by(Part11Assessment.assessment_version.desc())
    )
    assessment = assess_res.scalars().first()
    if not assessment:
        raise HTTPException(status_code=404, detail="No assessment found to approve.")

    # Four-eyes check: author of assessment cannot self-approve
    if assessment.assessed_by_id and assessment.assessed_by_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Segregation of duties violation: The assessor cannot approve their own Part 11 assessment.",
        )

    assessment.status = "approved"
    assessment.approved_by_id = user.id
    assessment.approved_at = datetime.now(timezone.utc)

    await record_event(
        db,
        event_type="part11.assessment_approved",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="part11_assessment",
        artifact_id=str(assessment.id),
        artifact_version=assessment.assessment_version,
        description=f"Part 11 Assessment approved by {user.email} ({user.role})",
    )
    await db.commit()

    result = await db.execute(
        select(Part11Assessment)
        .options(selectinload(Part11Assessment.findings), selectinload(Part11Assessment.deliverables))
        .where(Part11Assessment.id == assessment.id)
    )
    return result.scalar_one()
