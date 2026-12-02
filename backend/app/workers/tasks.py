"""
Celery task definitions for document processing and AI agent jobs.
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.worker import celery_app

logger = get_logger(__name__)


def run_async(coro):
    """Run an async coroutine from a synchronous Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    bind=True,
    name="tasks.process_document",
    max_retries=3,
    default_retry_delay=30,
    acks_late=True,
)
def process_document_task(self, document_id: str, job_id: str):
    """
    Parse an uploaded document and create source anchors.
    """
    from app.workers.document_processor import process_document
    try:
        run_async(process_document(document_id=document_id, job_id=job_id))
    except Exception as exc:
        logger.error(
            "Document processing failed",
            document_id=document_id,
            error=str(exc),
            attempt=self.request.retries + 1,
        )
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    name="tasks.extract_requirements",
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
)
def extract_requirements_task(self, document_id: str, project_id: str, job_id: str):
    """
    Run AI-based requirements extraction on a parsed document.
    """
    from app.workers.requirements_extractor import extract_requirements
    try:
        run_async(extract_requirements(
            document_id=document_id,
            project_id=project_id,
            job_id=job_id,
        ))
    except Exception as exc:
        logger.error(
            "Requirements extraction failed",
            document_id=document_id,
            error=str(exc),
            attempt=self.request.retries + 1,
        )
        raise self.retry(exc=exc)
