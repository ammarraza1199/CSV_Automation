"""
Requirement and RequirementVersion models.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User
    from app.models.document import SourceAnchor

REQUIREMENT_STATUSES = [
    "draft",          # AI-generated candidate
    "under_review",   # Submitted for human review
    "accepted",       # Human accepted
    "rejected",       # Human rejected
    "superseded",     # Replaced by a newer version
    "clarification_requested",
]

REQUIREMENT_CATEGORIES = [
    "functional",
    "performance",
    "security",
    "data_integrity",
    "audit_trail",
    "user_management",
    "interface",
    "regulatory",
    "operational",
    "other",
]


class Requirement(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "requirements"
    __table_args__ = (
        Index("ix_req_project_status", "project_id", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    # Unique requirement ID within project (e.g. "REQ-001")
    req_id: Mapped[str] = mapped_column(String(64), nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="draft")
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="functional")

    # Normalized statement
    statement: Mapped[str] = mapped_column(Text, nullable=False)

    # Original source
    source_document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_documents.id"), nullable=True
    )
    source_anchor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_anchors.id"), nullable=True
    )
    source_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)

    # AI analysis flags
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ambiguity_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplication_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    conflict_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    testability_flag: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ai_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Author / Creator
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    # Human review
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship(back_populates="requirements")
    created_by: Mapped["User | None"] = relationship(foreign_keys=[created_by_id])
    reviewed_by: Mapped["User | None"] = relationship(foreign_keys=[reviewed_by_id])
    versions: Mapped[list["RequirementVersion"]] = relationship(
        back_populates="requirement", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Requirement {self.req_id}>"


class RequirementVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "requirement_versions"

    requirement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("requirements.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    statement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    requirement: Mapped["Requirement"] = relationship(back_populates="versions")
    changed_by: Mapped["User"] = relationship(foreign_keys=[changed_by_id])
