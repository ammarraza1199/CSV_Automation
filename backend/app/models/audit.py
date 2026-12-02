"""
AuditEvent and ChangeRecord models.
Audit records are append-only. No update/delete endpoints exist for these tables.
"""
from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin


class AuditEvent(Base, UUIDMixin, TimestampMixin):
    """
    Append-only log of significant user actions, artifact changes,
    review decisions, approvals, exports, and agent runs.
    """
    __tablename__ = "audit_events"

    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    event_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    # e.g. "requirement.accepted", "document.uploaded", "export.generated"

    artifact_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    artifact_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    artifact_version: Mapped[int | None] = mapped_column(Integer, nullable=True)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, nullable=True)

    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)

    actor: Mapped["User | None"] = relationship("User", back_populates="audit_events", foreign_keys=[actor_id])

    def __repr__(self) -> str:
        return f"<AuditEvent {self.event_type} by {self.actor_id}>"


class ChangeRecord(Base, UUIDMixin, TimestampMixin):
    """
    Records diffs between artifact versions.
    """
    __tablename__ = "change_records"

    artifact_type: Mapped[str] = mapped_column(String(64), nullable=False)
    artifact_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    from_version: Mapped[int] = mapped_column(Integer, nullable=False)
    to_version: Mapped[int] = mapped_column(Integer, nullable=False)
    changed_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    diff_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    changed_by: Mapped["User"] = relationship("User", foreign_keys=[changed_by_id])

