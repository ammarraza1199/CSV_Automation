"""
Requirements workbench endpoints — review, edit, accept/reject.
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.project import Project, ProjectMembership
from app.models.requirement import Requirement, RequirementVersion
from app.schemas import (
    PaginatedResponse,
    RequirementCreate,
    RequirementResponse,
    RequirementUpdate,
)
from app.services.audit import record_event

router = APIRouter(prefix="/projects/{project_id}/requirements", tags=["Requirements"])

# Roles that may WRITE/create requirements
WRITE_ROLES = {"administrator", "csv_engineer", "validation_engineer"}

# Roles that may APPROVE/REJECT requirements (four-eyes: must be different from author)
APPROVAL_ROLES = {"administrator", "qa_reviewer", "system_owner"}

# Roles that are always read-only
READ_ONLY_ROLES = {"auditor"}


@router.get("", response_model=PaginatedResponse[RequirementResponse])
@router.get("/", response_model=PaginatedResponse[RequirementResponse], include_in_schema=False)
async def list_requirements(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
    category: str | None = None,
    is_ai_generated: bool | None = None,
):
    await _check_project_access(project_id, user, db)

    base = select(Requirement).where(Requirement.project_id == project_id)
    if status_filter:
        base = base.where(Requirement.status == status_filter)
    if category:
        base = base.where(Requirement.category == category)
    if is_ai_generated is not None:
        base = base.where(Requirement.is_ai_generated == is_ai_generated)

    count_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = count_result.scalar()

    result = await db.execute(
        base.offset((page - 1) * page_size).limit(page_size).order_by(Requirement.req_id)
    )
    reqs = result.scalars().all()

    return PaginatedResponse(
        items=reqs, total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.post("", response_model=RequirementResponse, status_code=201)
@router.post("/", response_model=RequirementResponse, status_code=201, include_in_schema=False)
async def create_requirement(
    request: Request,
    project_id: uuid.UUID,
    body: RequirementCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    _check_can_write(user)

    # Generate next req_id
    result = await db.execute(select(func.count(Requirement.id)).where(Requirement.project_id == project_id))
    count = result.scalar() or 0
    req_id = f"REQ-{count + 1:03d}"

    req = Requirement(
        project_id=project_id,
        req_id=req_id,
        statement=body.statement,
        category=body.category,
        source_excerpt=body.source_excerpt,
        source_document_id=body.source_document_id,
        is_ai_generated=False,
        created_by_id=user.id,
        status="draft",
    )
    db.add(req)
    await db.flush()

    version = RequirementVersion(
        requirement_id=req.id,
        version_number=1,
        statement=req.statement,
        status=req.status,
        category=req.category,
        change_reason="Manually created",
        changed_by_id=user.id,
        snapshot={"statement": req.statement, "category": req.category},
    )
    db.add(version)

    await record_event(
        db, event_type="requirement.created",
        actor_id=user.id, project_id=project_id,
        artifact_type="requirement", artifact_id=str(req.id), artifact_version=1,
        description=f"Requirement {req_id} created manually",
    )
    await db.commit()
    await db.refresh(req)
    return req


@router.get("/{requirement_id}", response_model=RequirementResponse)
async def get_requirement(
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    return await _get_req(project_id, requirement_id, db)


@router.patch("/{requirement_id}", response_model=RequirementResponse)
async def update_requirement(
    request: Request,
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    body: RequirementUpdate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    _check_not_auditor(user)
    req = await _get_req(project_id, requirement_id, db)

    old_snapshot = {
        "statement": req.statement,
        "category": req.category,
        "status": req.status,
    }

    update_data = body.model_dump(exclude_unset=True)
    change_reason = update_data.pop("change_reason", "Human review update")

    status_changed = "status" in update_data and update_data["status"] != req.status

    for field, value in update_data.items():
        setattr(req, field, value)

    # Bump version if content changed
    content_fields = {"statement", "category", "ambiguity_flag", "testability_flag"}
    if content_fields & set(update_data.keys()):
        req.current_version += 1
        # Controlled re-approval: if previously accepted, revert to draft upon content alteration
        if req.status == "accepted" and "status" not in update_data:
            req.status = "draft"
            req.reviewed_by_id = None

        version = RequirementVersion(
            requirement_id=req.id,
            version_number=req.current_version,
            statement=req.statement,
            status=req.status,
            category=req.category,
            change_reason=change_reason,
            changed_by_id=user.id,
            snapshot={"statement": req.statement, "category": req.category, "status": req.status},
        )
        db.add(version)

    if "status" in update_data and update_data["status"] in ("accepted", "rejected"):
        req.reviewed_by_id = user.id
        event_type = f"requirement.{update_data['status']}"
    else:
        event_type = "requirement.updated"

    await record_event(
        db, event_type=event_type,
        actor_id=user.id, project_id=project_id,
        artifact_type="requirement", artifact_id=str(req.id),
        artifact_version=req.current_version,
        description=f"Requirement {req.req_id} {update_data.get('status', 'updated')}",
        metadata={"old": old_snapshot, "new": update_data},
    )
    await db.commit()
    await db.refresh(req)
    return req


class StatusDecisionRequest(BaseModel):
    review_notes: str | None = None


@router.post("/{requirement_id}/accept", response_model=RequirementResponse)
async def accept_requirement(
    request: Request,
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    body: StatusDecisionRequest | None = None,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    return await _set_status(request, project_id, requirement_id, "accepted", user, db, body)


@router.post("/{requirement_id}/reject", response_model=RequirementResponse)
async def reject_requirement(
    request: Request,
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    body: StatusDecisionRequest | None = None,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    return await _set_status(request, project_id, requirement_id, "rejected", user, db, body)


@router.get("/{requirement_id}/versions")
async def get_requirement_versions(
    project_id: uuid.UUID,
    requirement_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    await _get_req(project_id, requirement_id, db)
    result = await db.execute(
        select(RequirementVersion)
        .where(RequirementVersion.requirement_id == requirement_id)
        .order_by(RequirementVersion.version_number)
    )
    return result.scalars().all()


# ─── Helpers ─────────────────────────────────────────────────────────────────

async def _check_project_access(project_id: uuid.UUID, user, db: AsyncSession):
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


async def _get_req(project_id: uuid.UUID, requirement_id: uuid.UUID, db: AsyncSession) -> Requirement:
    result = await db.execute(
        select(Requirement).where(
            Requirement.id == requirement_id,
            Requirement.project_id == project_id,
        )
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    return req


def _check_can_write(user):
    """Raise 403 if the user is not permitted to create or modify requirements."""
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot create or modify requirements.",
        )


def _check_not_auditor(user):
    if user.role == "auditor":
        raise HTTPException(status_code=403, detail="Auditors cannot modify requirements")


async def _set_status(request, project_id, requirement_id, new_status, user, db, body: StatusDecisionRequest | None = None):
    await _check_project_access(project_id, user, db)

    # Four-eyes: only designated approval roles may accept or reject
    if user.role not in APPROVAL_ROLES:
        await record_event(
            db, event_type="requirement.unauthorized_approval_attempt",
            actor_id=user.id, project_id=project_id,
            artifact_type="requirement", artifact_id=str(requirement_id),
            description=f"Unauthorized approval attempt by {user.email} (role: {user.role})",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Only qa_reviewer, system_owner, or administrator roles may "
                f"{new_status} requirements (Four-Eyes Principle)."
            ),
        )

    req = await _get_req(project_id, requirement_id, db)

    # 21 CFR Part 11: Rejection requires a mandatory review rationale
    if new_status == "rejected" and (not body or not body.review_notes or not body.review_notes.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Review rationale is mandatory when rejecting a requirement (21 CFR Part 11).",
        )

    # Four-eyes: approver must not be the original author (for human-authored requirements)
    if not req.is_ai_generated and req.created_by_id and req.created_by_id == user.id:
        await record_event(
            db, event_type="requirement.self_approval_rejected",
            actor_id=user.id, project_id=project_id,
            artifact_type="requirement", artifact_id=str(req.id),
            description=f"Self-approval attempt rejected for {req.req_id} by {user.email}",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Segregation-of-duties violation: the author of a requirement cannot "
                "approve their own requirement (Four-Eyes Principle, 21 CFR Part 11 § 11.10(i))."
            ),
        )

    req.status = new_status
    req.reviewed_by_id = user.id
    if body and body.review_notes:
        req.review_notes = body.review_notes.strip()

    req.current_version += 1
    version = RequirementVersion(
        requirement_id=req.id,
        version_number=req.current_version,
        statement=req.statement,
        status=req.status,
        category=req.category,
        change_reason=f"Status changed to {new_status} by {user.email} (role: {user.role})" + (f" | Rationale: {req.review_notes}" if req.review_notes else ""),
        changed_by_id=user.id,
        snapshot={"status": new_status, "reviewed_by": str(user.id), "review_notes": req.review_notes},
    )
    db.add(version)
    await record_event(
        db, event_type=f"requirement.{new_status}",
        actor_id=user.id, project_id=project_id,
        artifact_type="requirement", artifact_id=str(req.id),
        artifact_version=req.current_version,
        description=f"Requirement {req.req_id} {new_status} by {user.email}" + (f" (Rationale: {req.review_notes})" if req.review_notes else ""),
    )
    await db.commit()
    await db.refresh(req)
    return req
