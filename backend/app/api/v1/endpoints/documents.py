"""
Document upload, management, and download endpoints.
"""
from __future__ import annotations

import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.document import SourceDocument, SourceAnchor
from app.models.job import WorkflowJob
from app.models.project import Project, ProjectMembership
from app.schemas import DocumentResponse, DocumentUpdate, JobResponse, PaginatedResponse, WorkflowJobResponse
from app.services.audit import record_event
from app.services.storage import generate_storage_key, get_storage

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["Documents"])


CONTENT_TYPE_MAP = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "doc": "application/msword",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "xls": "application/vnd.ms-excel",
    "txt": "text/plain",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "tiff": "image/tiff",
}


@router.get("", response_model=PaginatedResponse[DocumentResponse])
@router.get("/", response_model=PaginatedResponse[DocumentResponse], include_in_schema=False)
async def list_documents(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    document_type: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
):
    await _check_project_access(project_id, user, db)

    base_query = select(SourceDocument).where(SourceDocument.project_id == project_id)
    if document_type:
        base_query = base_query.where(SourceDocument.document_type == document_type)
    if status_filter:
        base_query = base_query.where(SourceDocument.status == status_filter)

    count_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = count_result.scalar()

    result = await db.execute(
        base_query.offset((page - 1) * page_size).limit(page_size).order_by(SourceDocument.created_at.desc())
    )
    docs = result.scalars().all()

    return PaginatedResponse(
        items=docs, total=total, page=page, page_size=page_size,
        pages=(total + page_size - 1) // page_size if total else 0,
    )


@router.post("", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
@router.post("/upload", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED, include_in_schema=False)
async def upload_document(
    request: Request,
    project_id: uuid.UUID,
    file: UploadFile = File(...),
    document_type: str = Form("other"),
    document_title: str | None = Form(None),
    document_version_label: str | None = Form(None),
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)

    # Validate file type
    filename = file.filename or "upload"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in settings.ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.ALLOWED_DOCUMENT_TYPES}",
        )

    # Read and validate size
    data = await file.read()
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB",
        )

    # Compute hash for duplicate detection
    sha256 = hashlib.sha256(data).hexdigest()

    # Check for duplicate within this project
    dup_result = await db.execute(
        select(SourceDocument).where(
            SourceDocument.project_id == project_id,
            SourceDocument.sha256_hash == sha256,
        )
    )
    existing = dup_result.scalar_one_or_none()

    content_type = CONTENT_TYPE_MAP.get(ext, "application/octet-stream")
    storage_key = generate_storage_key(str(project_id), filename)

    # Upload to storage
    storage = get_storage()
    await storage.upload(storage_key, data, content_type)

    # Create document record
    doc = SourceDocument(
        project_id=project_id,
        uploaded_by_id=user.id,
        original_filename=filename,
        file_extension=ext,
        content_type=content_type,
        file_size_bytes=len(data),
        sha256_hash=sha256,
        storage_key=storage_key,
        storage_backend=settings.STORAGE_BACKEND,
        document_type=document_type,
        document_title=document_title,
        document_version_label=document_version_label,
        status="uploaded",
        is_duplicate=existing is not None,
        duplicate_of_id=existing.id if existing else None,
    )
    db.add(doc)
    await db.flush()

    # Create workflow job for parsing
    job = WorkflowJob(
        project_id=project_id,
        job_type="process_document",
        status="running",
        requested_by_id=user.id,
        input_payload={"document_id": str(doc.id), "project_id": str(project_id)},
    )
    doc.status = "parsing"
    db.add(job)
    await db.flush()

    await record_event(
        db,
        event_type="document.uploaded",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="document",
        artifact_id=str(doc.id),
        description=f"Document '{filename}' uploaded",
        metadata={"sha256": sha256, "size": len(data), "duplicate": existing is not None},
        ip_address=request.client.host if request.client else None,
    )

    await db.commit()

    # Dispatch task asynchronously in-process (Celery / Redis commented out for local development)
    # try:
    #     from app.workers.tasks import process_document_task
    #     task = process_document_task.delay(str(doc.id), str(job.id))
    #     job.celery_task_id = task.id
    # except Exception as e:
    import asyncio
    from app.workers.document_processor import process_document
    asyncio.create_task(process_document(document_id=str(doc.id), job_id=str(job.id)))

    return JobResponse(
        job_id=str(job.id),
        status="queued",
        message=f"Document '{filename}' uploaded. Processing queued as job {job.id}.",
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    doc = await _get_document(project_id, document_id, db)
    return doc


@router.patch("/{document_id}", response_model=DocumentResponse)
async def update_document(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    body: DocumentUpdate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    doc = await _get_document(project_id, document_id, db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(doc, field, value)
    await db.commit()
    await db.refresh(doc)
    return doc


@router.post("/{document_id}/reprocess", response_model=JobResponse)
async def reprocess_document(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    doc = await _get_document(project_id, document_id, db)

    job = WorkflowJob(
        project_id=project_id,
        job_type="process_document",
        status="running",
        requested_by_id=user.id,
        input_payload={"document_id": str(doc.id)},
    )
    doc.status = "parsing"
    db.add(job)
    await db.commit()

    # Dispatch task asynchronously in-process (Celery / Redis commented out for local development)
    # try:
    #     from app.workers.tasks import process_document_task
    #     task = process_document_task.delay(str(doc.id), str(job.id))
    #     job.celery_task_id = task.id
    # except Exception as e:
    import asyncio
    from app.workers.document_processor import process_document
    asyncio.create_task(process_document(document_id=str(doc.id), job_id=str(job.id)))

    return JobResponse(job_id=str(job.id), status="queued", message="Reprocessing queued")


@router.post("/{document_id}/extract-requirements", response_model=JobResponse)
async def extract_requirements(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    doc = await _get_document(project_id, document_id, db)

    if doc.status not in ("parsed", "processed"):
        raise HTTPException(
            status_code=400,
            detail=f"Document must be in 'parsed' status (current: {doc.status}). Run reprocess first.",
        )

    job = WorkflowJob(
        project_id=project_id,
        job_type="extract_requirements",
        status="running",
        requested_by_id=user.id,
        input_payload={"document_id": str(doc.id), "project_id": str(project_id)},
    )
    db.add(job)
    await db.flush()

    await record_event(
        db,
        event_type="requirements.extraction_requested",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="document",
        artifact_id=str(doc.id),
        description=f"Requirements extraction requested for '{doc.original_filename}'",
    )
    await db.commit()

    # Dispatch task asynchronously in-process (Celery / Redis commented out for local development)
    # try:
    #     from app.workers.tasks import extract_requirements_task
    #     task = extract_requirements_task.delay(str(doc.id), str(project_id), str(job.id))
    #     job.celery_task_id = task.id
    # except Exception as e:
    import asyncio
    from app.workers.requirements_extractor import extract_requirements as run_extraction
    asyncio.create_task(run_extraction(document_id=str(doc.id), project_id=str(project_id), job_id=str(job.id)))

    return JobResponse(job_id=str(job.id), status="queued", message="Requirements extraction queued")


@router.get("/{document_id}/anchors")
async def list_anchors(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    await _check_project_access(project_id, user, db)
    await _get_document(project_id, document_id, db)

    result = await db.execute(
        select(SourceAnchor)
        .where(SourceAnchor.document_id == document_id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    anchors = result.scalars().all()
    return {"items": anchors, "page": page}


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


async def _get_document(project_id: uuid.UUID, document_id: uuid.UUID, db: AsyncSession) -> SourceDocument:
    result = await db.execute(
        select(SourceDocument).where(
            SourceDocument.id == document_id,
            SourceDocument.project_id == project_id,
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
