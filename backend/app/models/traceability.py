"""
TraceLink model — bidirectional traceability relationships.
"""
from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

# What types of artifacts can be linked
LINK_SOURCE_TYPES = [
    "requirement",
    "risk",
    "control",
    "test_case",
    "execution",
    "evidence",
    "deviation",
]

LINK_TYPES = [
    "requirement_to_risk",
    "requirement_to_test_case",
    "risk_to_test_case",
    "test_case_to_execution",
    "execution_to_evidence",
    "requirement_to_deviation",
    "test_case_to_deviation",
]

LINK_STATUSES = [
    "proposed",    # AI-suggested
    "confirmed",   # Human-confirmed
    "rejected",    # Human-rejected
    "stale",       # Source or target changed
]


class TraceLink(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "trace_links"
    __table_args__ = (
        Index("ix_tracelink_source", "source_type", "source_id"),
        Index("ix_tracelink_target", "target_type", "target_id"),
        Index("ix_tracelink_project", "project_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    link_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")

    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_ai_proposed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confirmed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    confirmed_by: Mapped["User | None"] = relationship("User", foreign_keys=[confirmed_by_id])

    def __repr__(self) -> str:
        return f"<TraceLink {self.source_type}:{self.source_id} -> {self.target_type}:{self.target_id}>"

