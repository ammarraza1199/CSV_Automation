"""
Deviation and CAPAAction models.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

DEVIATION_STATUSES = [
    "draft",
    "open",
    "under_investigation",
    "root_cause_identified",
    "capa_planned",
    "closed",
    "rejected",
]

CAPA_STATUSES = [
    "proposed",
    "approved",
    "in_progress",
    "complete",
    "verified",
    "rejected",
]


class Deviation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "deviations"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    deviation_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="draft")

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact_assessment: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    root_cause_accepted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    # Links
    test_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("test_executions.id"), nullable=True
    )
    reported_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    capa_actions: Mapped[list["CAPAAction"]] = relationship(back_populates="deviation", cascade="all, delete-orphan")
    reported_by: Mapped["User"] = relationship("User", foreign_keys=[reported_by_id])

    def __repr__(self) -> str:
        return f"<Deviation {self.deviation_id}>"


class CAPAAction(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "capa_actions"

    deviation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("deviations.id", ondelete="CASCADE"), nullable=False
    )
    action_type: Mapped[str] = mapped_column(String(32), nullable=False)  # corrective | preventive
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="proposed")
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closure_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    deviation: Mapped["Deviation"] = relationship(back_populates="capa_actions")
    owner: Mapped["User | None"] = relationship("User", foreign_keys=[owner_id])

