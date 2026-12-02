"""
Test Execution and Evidence endpoints — controlled test execution, step results, and SHA256 hashed evidence.
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.execution import Evidence, StepResult, TestExecution
from app.models.project import Project, ProjectMembership
from app.models.test_case import TestCase
from app.schemas import (
    EvidenceResponse,
    StepResultCreate,
    StepResultResponse,
    TestExecutionCreate,
    TestExecutionResponse,
)
from app.core.config import settings
from app.services.audit import record_event
from app.services.storage import get_storage

router = APIRouter(prefix="/projects/{project_id}/executions", tags=["Test Executions"])

EXECUTION_ROLES = {"administrator", "csv_engineer", "project_admin", "validation_engineer", "test_executor"}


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


async def _get_execution(project_id: uuid.UUID, execution_id: uuid.UUID, db: AsyncSession) -> TestExecution:
    result = await db.execute(
        select(TestExecution)
        .options(selectinload(TestExecution.step_results), selectinload(TestExecution.evidence))
        .join(TestCase, TestExecution.test_case_id == TestCase.id)
        .where(TestExecution.id == execution_id, TestCase.project_id == project_id)
    )
    exc = result.scalar_one_or_none()
    if not exc:
        raise HTTPException(status_code=404, detail="Test execution record not found")
    return exc


@router.get("", response_model=list[TestExecutionResponse])
async def list_executions(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    test_case_id: uuid.UUID | None = None,
):
    await _check_project_access(project_id, user, db)
    query = (
        select(TestExecution)
        .options(selectinload(TestExecution.step_results), selectinload(TestExecution.evidence))
        .join(TestCase, TestExecution.test_case_id == TestCase.id)
        .where(TestCase.project_id == project_id)
        .order_by(TestExecution.created_at.desc())
    )
    if test_case_id:
        query = query.where(TestExecution.test_case_id == test_case_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=TestExecutionResponse, status_code=status.HTTP_201_CREATED)
async def create_execution(
    project_id: uuid.UUID,
    body: TestExecutionCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in EXECUTION_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot execute test protocols.",
        )
    tc = await db.get(TestCase, body.test_case_id)
    if not tc or tc.project_id != project_id:
        raise HTTPException(status_code=404, detail="Test case not found in this project")

    # Only approved test cases can be executed in regulated CSV workflows
    if tc.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot execute test protocol {tc.test_id} with status '{tc.status}'. Only 'approved' protocols may be executed.",
        )

    execution = TestExecution(
        test_case_id=tc.id,
        executed_against_version=tc.current_version,
        protocol_snapshot={
            "test_id": tc.test_id,
            "title": tc.title,
            "version": tc.current_version,
            "steps": tc.steps,
        },
        tester_id=user.id,
        execution_environment=body.execution_environment,
        system_version_tested=body.system_version_tested,
        started_at=datetime.now(timezone.utc),
        status="in_progress",
        overall_notes=body.overall_notes,
    )
    db.add(execution)
    await db.flush()

    await record_event(
        db,
        event_type="execution.started",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="test_execution",
        artifact_id=str(execution.id),
        artifact_version=execution.executed_against_version,
        description=f"Test execution started for {tc.test_id} (v{tc.current_version}) by {user.email}",
    )
    await db.commit()
    return await _get_execution(project_id, execution.id, db)


@router.get("/{execution_id}", response_model=TestExecutionResponse)
async def get_execution(
    project_id: uuid.UUID,
    execution_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    return await _get_execution(project_id, execution_id, db)


@router.post("/{execution_id}/steps", response_model=StepResultResponse)
async def record_step_result(
    project_id: uuid.UUID,
    execution_id: uuid.UUID,
    body: StepResultCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in EXECUTION_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot record step results.",
        )
    exc = await _get_execution(project_id, execution_id, db)

    if exc.status in ("passed", "failed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot record step results on completed execution record (status: {exc.status}).",
        )

    step = StepResult(
        execution_id=exc.id,
        step_number=body.step_number,
        result=body.result,
        actual_result=body.actual_result,
        notes=body.notes,
        discrepancy_description=body.discrepancy_description,
    )
    db.add(step)
    await db.commit()
    await db.refresh(step)
    return step


class TestExecutionCompleteRequest(BaseModel):
    status: str | None = None
    final_status: str | None = None
    overall_notes: str | None = None


@router.post("/{execution_id}/complete", response_model=TestExecutionResponse)
async def complete_execution(
    project_id: uuid.UUID,
    execution_id: uuid.UUID,
    body: TestExecutionCompleteRequest | None = None,
    final_status: str | None = Query(None, regex="^(passed|failed|blocked)$"),
    overall_notes: str | None = None,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in EXECUTION_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot complete test executions.",
        )
    exc = await _get_execution(project_id, execution_id, db)

    # Resolve status from body or query param
    resolved_status = None
    if body:
        resolved_status = body.status or body.final_status
        if body.overall_notes and not overall_notes:
            overall_notes = body.overall_notes

    if not resolved_status:
        resolved_status = final_status or "passed"

    exc.status = resolved_status
    exc.completed_at = datetime.now(timezone.utc)
    if overall_notes:
        exc.overall_notes = overall_notes

    await record_event(
        db,
        event_type=f"execution.{resolved_status}",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="test_execution",
        artifact_id=str(exc.id),
        description=f"Execution {exc.id} completed with status '{resolved_status}' by {user.email}",
    )
    await db.commit()
    return await _get_execution(project_id, exc.id, db)


@router.post("/{execution_id}/evidence", response_model=EvidenceResponse)
async def upload_evidence(
    project_id: uuid.UUID,
    execution_id: uuid.UUID,
    file: UploadFile = File(...),
    step_number: int | None = Form(None),
    description: str | None = Form(None),
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in EXECUTION_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot upload test evidence.",
        )
    exc = await _get_execution(project_id, execution_id, db)

    if exc.status in ("passed", "failed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot attach evidence to completed test execution (status: {exc.status}).",
        )

    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed upload size of {settings.max_upload_bytes} bytes",
        )

    sha256 = hashlib.sha256(content).hexdigest()
    storage = get_storage()
    safe_filename = f"{uuid.uuid4()}_{file.filename}"
    key = f"evidence/{project_id}/{safe_filename}"
    await storage.upload(key, content, content_type=file.content_type or "application/octet-stream")

    ev = Evidence(
        execution_id=exc.id,
        step_number=step_number,
        original_filename=file.filename or "evidence.bin",
        storage_key=key,
        file_size_bytes=len(content),
        sha256_hash=sha256,
        content_type=file.content_type or "application/octet-stream",
        description=description,
        uploaded_by_id=user.id,
    )
    db.add(ev)
    await record_event(
        db,
        event_type="evidence.uploaded",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="evidence",
        artifact_id=str(ev.id),
        description=f"Evidence '{file.filename}' (SHA256: {sha256[:12]}...) uploaded for execution {exc.id}",
    )
    await db.commit()
    await db.refresh(ev)
    return ev
