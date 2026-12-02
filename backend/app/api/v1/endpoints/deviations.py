"""
Deviation and CAPA workflow endpoints — investigation, root cause, corrective actions, and closure.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.deviation import CAPAAction, Deviation
from app.models.project import Project, ProjectMembership
from app.schemas import (
    CAPAActionCreate,
    CAPAActionResponse,
    DeviationCreate,
    DeviationResponse,
    DeviationUpdate,
)
from app.services.audit import record_event

router = APIRouter(prefix="/projects/{project_id}/deviations", tags=["Deviations & CAPA"])

APPROVAL_ROLES = {"administrator", "qa_reviewer", "system_owner"}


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


async def _get_deviation(project_id: uuid.UUID, deviation_id: uuid.UUID, db: AsyncSession) -> Deviation:
    result = await db.execute(
        select(Deviation)
        .options(selectinload(Deviation.capa_actions))
        .where(Deviation.id == deviation_id, Deviation.project_id == project_id)
    )
    dev = result.scalar_one_or_none()
    if not dev:
        raise HTTPException(status_code=404, detail="Deviation not found")
    return dev


@router.get("", response_model=list[DeviationResponse])
async def list_deviations(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    status_filter: str | None = Query(None, alias="status"),
):
    await _check_project_access(project_id, user, db)
    query = (
        select(Deviation)
        .options(selectinload(Deviation.capa_actions))
        .where(Deviation.project_id == project_id)
        .order_by(Deviation.created_at.desc())
    )
    if status_filter:
        query = query.where(Deviation.status == status_filter)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=DeviationResponse, status_code=status.HTTP_201_CREATED)
async def create_deviation(
    project_id: uuid.UUID,
    body: DeviationCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)

    result = await db.execute(
        select(func.count(Deviation.id)).where(Deviation.project_id == project_id)
    )
    count = result.scalar() or 0
    dev_id = f"DEV-{count + 1:03d}"

    deviation = Deviation(
        project_id=project_id,
        deviation_id=dev_id,
        status="open",
        title=body.title,
        description=body.description,
        impact_assessment=body.impact_assessment,
        root_cause=body.root_cause,
        test_execution_id=body.test_execution_id,
        reported_by_id=user.id,
    )
    db.add(deviation)
    await db.flush()

    await record_event(
        db,
        event_type="deviation.created",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="deviation",
        artifact_id=str(deviation.id),
        description=f"Deviation {dev_id} reported: {deviation.title}",
    )
    await db.commit()
    return await _get_deviation(project_id, deviation.id, db)


@router.get("/{deviation_id}", response_model=DeviationResponse)
async def get_deviation(
    project_id: uuid.UUID,
    deviation_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    return await _get_deviation(project_id, deviation_id, db)


@router.patch("/{deviation_id}", response_model=DeviationResponse)
async def update_deviation(
    project_id: uuid.UUID,
    deviation_id: uuid.UUID,
    body: DeviationUpdate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    dev = await _get_deviation(project_id, deviation_id, db)

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(dev, field, value)

    await record_event(
        db,
        event_type="deviation.updated",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="deviation",
        artifact_id=str(dev.id),
        description=f"Deviation {dev.deviation_id} updated by {user.email}",
    )
    await db.commit()
    return await _get_deviation(project_id, dev.id, db)


@router.post("/{deviation_id}/capa", response_model=CAPAActionResponse, status_code=status.HTTP_201_CREATED)
async def add_capa_action(
    project_id: uuid.UUID,
    deviation_id: uuid.UUID,
    body: CAPAActionCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    dev = await _get_deviation(project_id, deviation_id, db)

    capa = CAPAAction(
        deviation_id=dev.id,
        action_type=body.action_type,
        description=body.description,
        status="in_progress",
        owner_id=body.owner_id or user.id,
        due_date=body.due_date,
    )
    db.add(capa)
    dev.status = "capa_planned"

    await record_event(
        db,
        event_type="capa.created",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="capa_action",
        artifact_id=str(dev.id),
        description=f"CAPA action added to {dev.deviation_id}: {body.description}",
    )
    await db.commit()
    await db.refresh(capa)
    return capa


@router.post("/{deviation_id}/close", response_model=DeviationResponse)
async def close_deviation(
    project_id: uuid.UUID,
    deviation_id: uuid.UUID,
    closure_notes: str | None = None,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in APPROVAL_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only QA reviewer, system owner, or administrator roles may close deviations.",
        )
    dev = await _get_deviation(project_id, deviation_id, db)

    # Four-eyes check: the user who reported the deviation cannot close it
    if dev.reported_by_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Segregation of duties violation: The user who reported this deviation cannot close it.",
        )

    dev.status = "closed"
    dev.root_cause_accepted_by_id = user.id

    for capa in dev.capa_actions:
        if capa.status != "complete":
            capa.status = "complete"
            capa.closed_at = datetime.now(timezone.utc)
            capa.closure_notes = closure_notes

    await record_event(
        db,
        event_type="deviation.closed",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="deviation",
        artifact_id=str(dev.id),
        description=f"Deviation {dev.deviation_id} closed by {user.email}",
    )
    await db.commit()
    return await _get_deviation(project_id, dev.id, db)
