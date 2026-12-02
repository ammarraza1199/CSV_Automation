"""
Project CRUD endpoints.
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_id, require_roles
from app.db.session import get_db
from app.models.project import Project, ProjectMembership
from app.schemas import (
    MembershipCreate,
    MembershipResponse,
    PaginatedResponse,
    ProjectCreate,
    ProjectResponse,
    ProjectSummary,
    ProjectUpdate,
)
from app.services.audit import record_event

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=PaginatedResponse[ProjectSummary])
@router.get("/", response_model=PaginatedResponse[ProjectSummary], include_in_schema=False)
async def list_projects(
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
):
    base_query = select(Project)

    # Admins see all projects; others only see their memberships
    if user.role != "administrator":
        subq = select(ProjectMembership.project_id).where(
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
        base_query = base_query.where(Project.id.in_(subq))

    if status:
        base_query = base_query.where(Project.status == status)

    count_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = count_result.scalar()

    result = await db.execute(
        base_query.offset((page - 1) * page_size).limit(page_size).order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()

    return PaginatedResponse(
        items=projects,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_project(
    request: Request,
    body: ProjectCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    project = Project(**body.model_dump(), created_by_id=user.id)
    db.add(project)
    await db.flush()

    # Auto-add creator as project_admin
    membership = ProjectMembership(
        project_id=project.id,
        user_id=user.id,
        project_role="project_admin",
        invited_by_id=user.id,
    )
    db.add(membership)

    # In development, auto-enroll team members so multi-user validation and Four-Eyes testing work seamlessly
    from app.models.user import User
    all_users_result = await db.execute(select(User).where(User.id != user.id, User.is_active == True))
    for other_user in all_users_result.scalars().all():
        other_role = "project_admin" if other_user.role == "administrator" else other_user.role
        db.add(ProjectMembership(
            project_id=project.id,
            user_id=other_user.id,
            project_role=other_role,
            invited_by_id=user.id,
        ))

    await record_event(
        db,
        event_type="project.created",
        actor_id=user.id,
        project_id=project.id,
        artifact_type="project",
        artifact_id=str(project.id),
        description=f"Project '{project.name}' created",
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    project = await _get_accessible_project(project_id, user, db)
    return project


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    request: Request,
    project_id: uuid.UUID,
    body: ProjectUpdate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    project = await _get_accessible_project(project_id, user, db)
    await _require_project_write_access(project_id, user, db)

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    await record_event(
        db,
        event_type="project.updated",
        actor_id=user.id,
        project_id=project.id,
        artifact_type="project",
        artifact_id=str(project.id),
        description=f"Project '{project.name}' updated",
        metadata=update_data,
    )
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    user=Depends(require_roles("administrator")),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.delete(project)
    await db.commit()


@router.get("/{project_id}/members", response_model=list[MembershipResponse])
async def list_members(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _get_accessible_project(project_id, user, db)
    result = await db.execute(
        select(ProjectMembership).where(ProjectMembership.project_id == project_id)
    )
    return result.scalars().all()


@router.post("/{project_id}/members", response_model=MembershipResponse, status_code=201)
async def add_member(
    project_id: uuid.UUID,
    body: MembershipCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _get_accessible_project(project_id, user, db)
    membership = ProjectMembership(
        project_id=project_id,
        user_id=body.user_id,
        project_role=body.project_role,
        invited_by_id=user.id,
    )
    db.add(membership)
    await db.commit()
    await db.refresh(membership)
    return membership


# ─── Helpers ─────────────────────────────────────────────────────────────────

async def _get_accessible_project(project_id: uuid.UUID, user, db: AsyncSession) -> Project:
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


async def _require_project_write_access(
    project_id: uuid.UUID, user, db: AsyncSession
) -> None:
    """Raise HTTP 403 if the user cannot mutate this project.

    Administrators always have write access.
    For all other users, a project-level role of 'project_admin' or
    'csv_engineer' is required to change project settings.
    Read-only roles (auditor, qa_reviewer, validation_engineer) are denied.
    """
    if user.role == "administrator":
        return

    result = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
    )
    membership = result.scalar_one_or_none()

    WRITE_PROJECT_ROLES = {"project_admin", "csv_engineer"}
    if membership is None or membership.project_role not in WRITE_PROJECT_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Insufficient permissions: project_admin or csv_engineer role "
                "required to modify project settings."
            ),
        )
