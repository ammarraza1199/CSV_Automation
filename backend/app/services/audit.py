"""
Audit service — creates append-only AuditEvent records.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.audit import AuditEvent

logger = get_logger(__name__)


async def record_event(
    db: AsyncSession,
    *,
    event_type: str,
    actor_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
    artifact_type: str | None = None,
    artifact_id: str | None = None,
    artifact_version: int | None = None,
    description: str | None = None,
    metadata: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditEvent:
    """
    Append an audit event to the audit_events table.
    This should be called after a successful database commit.
    """
    event = AuditEvent(
        event_type=event_type,
        actor_id=actor_id,
        project_id=project_id,
        artifact_type=artifact_type,
        artifact_id=str(artifact_id) if artifact_id else None,
        artifact_version=artifact_version,
        description=description,
        metadata_=metadata,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(event)
    # Note: caller is responsible for commit
    logger.info(
        "Audit event queued",
        event_type=event_type,
        actor=str(actor_id) if actor_id else "system",
        artifact=f"{artifact_type}:{artifact_id}" if artifact_type else None,
    )
    return event
