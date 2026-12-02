"""
Test Case and Verification Protocol endpoints — authoring, review, and approval workflows.
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.project import Project, ProjectMembership
from app.models.test_case import TestCase, TestCaseVersion
from app.schemas import PaginatedResponse, TestCaseCreate, TestCaseResponse, TestCaseUpdate
from app.services.audit import record_event

router = APIRouter(prefix="/projects/{project_id}/test-cases", tags=["Test Cases"])

WRITE_ROLES = {"administrator", "csv_engineer", "validation_engineer"}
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


async def _get_test_case(project_id: uuid.UUID, test_case_id: uuid.UUID, db: AsyncSession) -> TestCase:
    result = await db.execute(
        select(TestCase).where(TestCase.id == test_case_id, TestCase.project_id == project_id)
    )
    tc = result.scalar_one_or_none()
    if not tc:
        raise HTTPException(status_code=404, detail="Test case not found")
    return tc


@router.get("", response_model=PaginatedResponse[TestCaseResponse])
@router.get("/", response_model=PaginatedResponse[TestCaseResponse], include_in_schema=False)
async def list_test_cases(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    status_filter: str | None = Query(None, alias="status"),
    test_type: str | None = None,
):
    await _check_project_access(project_id, user, db)
    base = select(TestCase).where(TestCase.project_id == project_id)
    if status_filter:
        base = base.where(TestCase.status == status_filter)
    if test_type:
        base = base.where(TestCase.test_type == test_type)

    count_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = count_result.scalar() or 0

    query = (
        base.order_by(TestCase.created_at.asc())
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


@router.post("", response_model=TestCaseResponse, status_code=status.HTTP_201_CREATED)
async def create_test_case(
    project_id: uuid.UUID,
    body: TestCaseCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot create test protocols.",
        )

    result = await db.execute(
        select(func.count(TestCase.id)).where(TestCase.project_id == project_id)
    )
    count = result.scalar() or 0
    prefix = "OQ" if body.test_type == "operational_qualification" else "TC"
    test_id = f"{prefix}-{count + 1:03d}"

    tc = TestCase(
        project_id=project_id,
        test_id=test_id,
        current_version=1,
        status="draft",
        test_type=body.test_type,
        title=body.title,
        objective=body.objective,
        preconditions=body.preconditions,
        test_data=body.test_data,
        steps=body.steps or [],
        evidence_requirements=body.evidence_requirements,
        missing_acceptance_criteria=False if body.steps else True,
        is_ai_generated=body.is_ai_generated,
    )
    db.add(tc)
    await db.flush()

    version = TestCaseVersion(
        test_case_id=tc.id,
        version_number=1,
        status="draft",
        snapshot={
            "title": tc.title,
            "steps": tc.steps,
            "test_type": tc.test_type,
        },
        change_reason="Initial test protocol authoring",
        changed_by_id=user.id,
    )
    db.add(version)

    await record_event(
        db,
        event_type="test_case.created",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="test_case",
        artifact_id=str(tc.id),
        artifact_version=1,
        description=f"Test case {test_id} created: {tc.title}",
    )
    await db.commit()
    await db.refresh(tc)
    return tc


@router.get("/{test_case_id}", response_model=TestCaseResponse)
async def get_test_case(
    project_id: uuid.UUID,
    test_case_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    return await _get_test_case(project_id, test_case_id, db)


@router.patch("/{test_case_id}", response_model=TestCaseResponse)
async def update_test_case(
    project_id: uuid.UUID,
    test_case_id: uuid.UUID,
    body: TestCaseUpdate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot modify test protocols.",
        )
    tc = await _get_test_case(project_id, test_case_id, db)

    update_data = body.model_dump(exclude_unset=True)
    change_reason = update_data.pop("change_reason", "Test protocol update")

    for field, value in update_data.items():
        setattr(tc, field, value)

    # Controlled re-approval: if previously approved, revert to draft upon protocol modification
    if tc.status == "approved" and "status" not in update_data:
        tc.status = "draft"

    tc.current_version += 1
    version = TestCaseVersion(
        test_case_id=tc.id,
        version_number=tc.current_version,
        status=tc.status,
        snapshot={
            "title": tc.title,
            "steps": tc.steps,
            "status": tc.status,
        },
        change_reason=change_reason,
        changed_by_id=user.id,
    )
    db.add(version)

    await record_event(
        db,
        event_type="test_case.updated",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="test_case",
        artifact_id=str(tc.id),
        artifact_version=tc.current_version,
        description=f"Test protocol {tc.test_id} updated: {change_reason}",
    )
    await db.commit()
    await db.refresh(tc)
    return tc


@router.post("/{test_case_id}/approve", response_model=TestCaseResponse)
async def approve_test_case(
    request: Request,
    project_id: uuid.UUID,
    test_case_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in APPROVAL_ROLES:
        await record_event(
            db,
            event_type="test_case.unauthorized_approval_attempt",
            actor_id=user.id,
            project_id=project_id,
            artifact_type="test_case",
            artifact_id=str(test_case_id),
            description=f"Unauthorized test protocol approval attempt by {user.email}",
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only QA reviewer, system owner, or administrator roles may approve test protocols.",
        )

    tc = await _get_test_case(project_id, test_case_id, db)

    # Check that author is not approving own test protocol if created_by is known in version 1
    first_version_res = await db.execute(
        select(TestCaseVersion).where(
            TestCaseVersion.test_case_id == tc.id,
            TestCaseVersion.version_number == 1,
        )
    )
    first_version = first_version_res.scalar_one_or_none()
    if first_version and first_version.changed_by_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Segregation-of-duties violation: the author cannot approve their own test protocol.",
        )

    tc.status = "approved"
    tc.approved_by_id = user.id
    tc.current_version += 1

    version = TestCaseVersion(
        test_case_id=tc.id,
        version_number=tc.current_version,
        status="approved",
        snapshot={"status": "approved", "approved_by": str(user.id), "steps": tc.steps},
        change_reason=f"Protocol approved by {user.email} ({user.role})",
        changed_by_id=user.id,
    )
    db.add(version)

    await record_event(
        db,
        event_type="test_case.approved",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="test_case",
        artifact_id=str(tc.id),
        artifact_version=tc.current_version,
        description=f"Test protocol {tc.test_id} approved by {user.email}",
    )
    await db.commit()
    await db.refresh(tc)
    return tc
