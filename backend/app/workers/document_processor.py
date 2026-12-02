"""
Document processor worker — fetches, parses, and stores source anchors.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.logging import get_logger
from app.db.session import AsyncSessionLocal
from app.models.document import SourceAnchor, SourceDocument
from app.models.job import WorkflowJob
from app.services.document_parser import parse_document
from app.services.storage import get_storage

logger = get_logger(__name__)


async def process_document(document_id: str, job_id: str) -> None:
    import asyncio
    doc_uuid = uuid.UUID(document_id)
    job_uuid = uuid.UUID(job_id) if job_id else None

    async with AsyncSessionLocal() as db:
        # Fetch document record with retry to ensure any commit lag resolves
        doc = None
        for _ in range(5):
            doc = await db.get(SourceDocument, doc_uuid)
            if doc:
                break
            await asyncio.sleep(0.2)

        if not doc:
            logger.error("Document not found for processing", document_id=document_id)
            raise ValueError(f"Document {document_id} not found")

        # Update job status
        job = None
        if job_uuid:
            job = await db.get(WorkflowJob, job_uuid)
            if job:
                job.status = "running"
                job.started_at = datetime.now(timezone.utc)
                job.attempt_count = (job.attempt_count or 0) + 1
                await db.commit()

        try:
            doc.status = "parsing"
            await db.commit()

            # Download from storage
            storage = get_storage()
            data = await storage.download(doc.storage_key)

            # Parse document
            result = parse_document(data, doc.file_extension)

            # Store anchors
            for anchor_data in result["anchors"]:
                anchor = SourceAnchor(
                    document_id=doc.id,
                    **{k: v for k, v in anchor_data.items()
                       if k in ("page_number", "section_label", "paragraph_index",
                                "table_index", "row_index", "cell_index", "excerpt", "bbox")},
                )
                db.add(anchor)

            # Update document record
            doc.status = "parsed"
            doc.page_count = result["page_count"]
            doc.extracted_text_length = len(result["text"])
            doc.parse_error = None
            await db.commit()

            # Update job
            if job:
                job.status = "complete"
                job.completed_at = datetime.now(timezone.utc)
                job.result_payload = {
                    "page_count": result["page_count"],
                    "anchor_count": len(result["anchors"]),
                    "text_length": len(result["text"]),
                }
                await db.commit()

            logger.info(
                "Document parsed successfully",
                document_id=document_id,
                pages=result["page_count"],
                anchors=len(result["anchors"]),
            )

        except Exception as exc:
            doc.status = "parse_failed"
            doc.parse_error = str(exc)
            await db.commit()

            if job:
                job.status = "failed"
                job.error_message = str(exc)
                job.completed_at = datetime.now(timezone.utc)
                await db.commit()

            logger.error("Document parse failed", document_id=document_id, error=str(exc))
            raise
