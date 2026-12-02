"""
Export endpoints — generate and download authentic DOCX, XLSX, and CSV validation packages.
"""
from __future__ import annotations

import io
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.deviation import Deviation
from app.models.execution import TestExecution
from app.models.part11 import Part11Assessment, Part11Finding
from app.models.project import Project, ProjectMembership
from app.models.quality import ExportRecord
from app.models.requirement import Requirement
from app.models.risk import Risk
from app.models.test_case import TestCase
from app.schemas import ExportRecordResponse, ExportRequest
from app.services.audit import record_event
from app.services.export_engine import ExportEngine
from app.services.storage import get_storage

router = APIRouter(prefix="/projects/{project_id}/exports", tags=["Exports"])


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


@router.get("", response_model=list[ExportRecordResponse])
async def list_exports(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    result = await db.execute(
        select(ExportRecord)
        .where(ExportRecord.project_id == project_id)
        .order_by(ExportRecord.created_at.desc())
    )
    return result.scalars().all()


@router.post("", response_model=ExportRecordResponse, status_code=status.HTTP_201_CREATED)
async def generate_export(
    project_id: uuid.UUID,
    body: ExportRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    project = await _check_project_access(project_id, user, db)

    # Gather data based on export_type
    data = {}
    if body.export_type in ("requirements_register", "urs"):
        res = await db.execute(select(Requirement).where(Requirement.project_id == project_id).order_by(Requirement.req_id))
        data["requirements"] = res.scalars().all()

    elif body.export_type in ("risk_assessment", "fmea"):
        res = await db.execute(select(Risk).where(Risk.project_id == project_id).order_by(Risk.risk_id))
        data["risks"] = res.scalars().all()

    elif body.export_type in ("traceability_matrix", "rtm"):
        # Import and invoke RTM compiler logic
        from app.api.v1.endpoints.traceability import get_project_rtm
        rtm_resp = await get_project_rtm(project_id, user, db)
        data["rtm_entries"] = [entry.model_dump() for entry in rtm_resp.entries]

    elif body.export_type in ("test_protocol", "test_report"):
        tc_res = await db.execute(select(TestCase).where(TestCase.project_id == project_id).order_by(TestCase.test_id))
        ex_res = await db.execute(
            select(TestExecution).join(TestCase, TestExecution.test_case_id == TestCase.id).where(TestCase.project_id == project_id)
        )
        data["test_cases"] = tc_res.scalars().all()
        data["executions"] = ex_res.scalars().all()

    elif body.export_type in ("part11_matrix", "part11_compliance"):
        assess_res = await db.execute(
            select(Part11Assessment).where(Part11Assessment.project_id == project_id).order_by(Part11Assessment.assessment_version.desc())
        )
        data["assessment"] = assess_res.scalars().first()
        findings_res = await db.execute(
            select(Part11Finding).where(Part11Finding.project_id == project_id).order_by(Part11Finding.control_id)
        )
        data["findings"] = findings_res.scalars().all()

    elif body.export_type == "audit_trail":
        res = await db.execute(select(AuditEvent).where(AuditEvent.project_id == project_id).order_by(AuditEvent.created_at.desc()))
        data["audit_events"] = res.scalars().all()

    else:
        req_res = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
        risk_res = await db.execute(select(Risk).where(Risk.project_id == project_id))
        test_res = await db.execute(select(TestCase).where(TestCase.project_id == project_id))
        dev_res = await db.execute(select(Deviation).where(Deviation.project_id == project_id))
        data = {
            "requirements": req_res.scalars().all(),
            "risks": risk_res.scalars().all(),
            "test_cases": test_res.scalars().all(),
            "deviations": dev_res.scalars().all(),
        }

    # Generate real binary artifact
    content, filename, content_type = await ExportEngine.generate_export(
        project=project,
        export_type=body.export_type,
        export_format=body.format,
        data=data,
    )

    storage = get_storage()
    safe_key = f"exports/{project_id}/{uuid.uuid4()}_{filename}"
    await storage.upload(safe_key, content, content_type=content_type)

    record = ExportRecord(
        project_id=project_id,
        export_type=body.export_type,
        format=body.format,
        storage_key=safe_key,
        file_size_bytes=len(content),
        generated_by_id=user.id,
        status="completed",
        artifact_version_manifest={
            "filename": filename,
            "size_bytes": len(content),
            "content_type": content_type,
        },
    )
    db.add(record)
    await record_event(
        db,
        event_type="export.generated",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="export_record",
        artifact_id=str(record.id),
        description=f"Export package '{filename}' ({len(content)} bytes) compiled by {user.email}",
    )
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/{export_id}/download")
async def download_export(
    project_id: uuid.UUID,
    export_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    record = await db.get(ExportRecord, export_id)
    if not record or record.project_id != project_id:
        raise HTTPException(status_code=404, detail="Export record not found")

    storage = get_storage()
    content = await storage.download(record.storage_key)
    manifest = record.artifact_version_manifest or {}
    filename = manifest.get("filename", f"export_{export_id}.{record.format}")
    content_type = manifest.get("content_type", "application/octet-stream")

    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(content)),
        },
    )
