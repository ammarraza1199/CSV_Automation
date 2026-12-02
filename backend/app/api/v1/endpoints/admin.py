"""
Health, jobs, audit events, and admin endpoints.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user_id, require_roles
from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.job import WorkflowJob
from app.models.project import ProjectMembership
from app.models.user import User
from app.schemas import AuditEventResponse, HealthResponse, UserCreate, UserResponse, UserUpdate, WorkflowJobResponse
from app.services.audit import record_event
from app.core.security import hash_password

health_router = APIRouter(prefix="/health", tags=["Health"])
jobs_router = APIRouter(prefix="/jobs", tags=["Jobs"])
audit_router = APIRouter(prefix="/audit", tags=["Audit"])
admin_router = APIRouter(prefix="/admin", tags=["Administration"])
users_router = APIRouter(prefix="/users", tags=["Users"])


async def _verify_project_membership(
    db: AsyncSession, project_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    """Raise HTTP 403 if the user is not an active member of the given project."""
    result = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user_id,
            ProjectMembership.is_active == True,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you are not a member of this project.",
        )


@health_router.get("", response_model=HealthResponse)
async def health_check(db: Annotated[AsyncSession, Depends(get_db)] = None):
    # Check DB
    db_status = "ok"
    if settings.DATABASE_TYPE == "mongodb":
        from app.db.mongo import check_mongo_health
        mongo_health = await check_mongo_health()
        db_status = "ok" if mongo_health.get("connected") else "error"
    else:
        try:
            await db.execute(text("SELECT 1"))
        except Exception:
            db_status = "error"

    # Check storage
    storage_status = "ok"
    try:
        from app.services.storage import get_storage
        storage = get_storage()
    except Exception:
        storage_status = "error"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        version="1.0.0",
        database=db_status,
        storage=storage_status,
        ai_provider=settings.AI_PROVIDER,
        timestamp=datetime.now(timezone.utc),
    )


@health_router.get("/mongodb")
async def mongodb_health():
    """Verify connectivity to the configured MongoDB cluster / database."""
    from app.db.mongo import check_mongo_health
    health_result = await check_mongo_health()
    # Mask password for display
    clean_target = settings.MONGODB_URL.split("@")[-1] if "@" in settings.MONGODB_URL else settings.MONGODB_URL
    return {
        "database_type": settings.DATABASE_TYPE,
        "target": clean_target,
        "database_name": settings.MONGODB_DB_NAME,
        "connection": health_result,
    }


@jobs_router.get("/{job_id}", response_model=WorkflowJobResponse)
async def get_job(
    job_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    job = await db.get(WorkflowJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    # Enforce project isolation: non-admins can only see jobs for their projects
    if user.role != "administrator" and job.project_id is not None:
        await _verify_project_membership(db, job.project_id, user.id)
    return job


@jobs_router.get("", response_model=list[WorkflowJobResponse])
async def list_jobs(
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    project_id: uuid.UUID | None = None,
    job_status: str | None = Query(None, alias="status"),
    limit: int = Query(20, ge=1, le=100),
):
    # Non-admins MUST supply project_id to prevent cross-tenant leakage
    if user.role != "administrator" and project_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="project_id query parameter is required for non-administrator users.",
        )
    # Verify the caller is a member of the requested project
    if project_id is not None and user.role != "administrator":
        await _verify_project_membership(db, project_id, user.id)

    query = select(WorkflowJob).order_by(WorkflowJob.created_at.desc()).limit(limit)
    if project_id:
        query = query.where(WorkflowJob.project_id == project_id)
    if job_status:
        query = query.where(WorkflowJob.status == job_status)

    result = await db.execute(query)
    return result.scalars().all()


@audit_router.get("", response_model=list[AuditEventResponse])
@audit_router.get("/", response_model=list[AuditEventResponse], include_in_schema=False)
@audit_router.get("/events", response_model=list[AuditEventResponse], include_in_schema=False)
async def list_audit_events(
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    project_id: uuid.UUID | None = None,
    event_type: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    # Non-admins MUST supply project_id to prevent cross-tenant audit leakage
    if user.role != "administrator" and project_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="project_id query parameter is required for non-administrator users.",
        )
    # Verify the caller is a member of the requested project
    if project_id is not None and user.role != "administrator":
        await _verify_project_membership(db, project_id, user.id)

    query = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)
    if project_id:
        query = query.where(AuditEvent.project_id == project_id)
    if event_type:
        query = query.where(AuditEvent.event_type == event_type)

    result = await db.execute(query)
    return result.scalars().all()


@users_router.get("", response_model=list[UserResponse])
async def list_users(
    user=Depends(require_roles("administrator")),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    result = await db.execute(select(User).order_by(User.email))
    return result.scalars().all()


@users_router.post("", response_model=UserResponse, status_code=201)
async def create_user(
    body: UserCreate,
    requesting_user=Depends(require_roles("administrator")),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    # Check email uniqueness
    existing = await db.execute(select(User).where(User.email == body.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=body.email.lower(),
        full_name=body.full_name,
        hashed_password=hash_password(body.password),
        role=body.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@users_router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: uuid.UUID,
    requesting_user=Depends(require_roles("administrator")),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@users_router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdate,
    requesting_user=Depends(require_roles("administrator")),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user
