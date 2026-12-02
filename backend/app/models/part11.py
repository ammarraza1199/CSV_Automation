"""
SQLAlchemy models for 21 CFR Part 11 Compliance Agent:
- RegulatorySource
- Part11Control
- Part11Assessment
- Part11Finding
- Part11Deliverable
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User
    from app.models.quality import ExportRecord


class RegulatorySource(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "regulatory_sources"

    source_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)  # regulation | guidance | customer_sop | standard
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Part11Control(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "part11_controls"

    control_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    clause: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. "§ 11.10(a)"
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    control_type: Mapped[str] = mapped_column(String(64), nullable=False)  # technical | procedural | hybrid
    default_severity: Mapped[str] = mapped_column(String(32), nullable=False, default="high")  # critical | high | medium


class Part11Assessment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "part11_assessments"
    __table_args__ = (
        Index("ix_p11_assess_project", "project_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    system_name: Mapped[str] = mapped_column(String(256), nullable=False)
    system_version: Mapped[str] = mapped_column(String(64), nullable=False)
    intended_use: Mapped[str] = mapped_column(Text, nullable=False)
    regulated_process: Mapped[str | None] = mapped_column(Text, nullable=True)
    system_boundary: Mapped[str | None] = mapped_column(Text, nullable=True)
    record_types: Mapped[list | None] = mapped_column(JSON, nullable=True)
    applicable_predicate_rules: Mapped[list | None] = mapped_column(JSON, nullable=True)
    relies_on_electronic_records: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    replaces_handwritten_signatures: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_open_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    customer_sops: Mapped[list | None] = mapped_column(JSON, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")  # draft | under_review | approved | rejected
    assessment_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    assessed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project", foreign_keys=[project_id])
    assessed_by: Mapped["User | None"] = relationship("User", foreign_keys=[assessed_by_id])
    approved_by: Mapped["User | None"] = relationship("User", foreign_keys=[approved_by_id])
    findings: Mapped[list["Part11Finding"]] = relationship(back_populates="assessment", cascade="all, delete-orphan")
    deliverables: Mapped[list["Part11Deliverable"]] = relationship(back_populates="assessment", cascade="all, delete-orphan")


class Part11Finding(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "part11_findings"
    __table_args__ = (
        Index("ix_p11_finding_project_status", "project_id", "status"),
        Index("ix_p11_finding_control", "control_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("part11_assessments.id", ondelete="CASCADE"), nullable=True
    )
    finding_id: Mapped[str] = mapped_column(String(64), nullable=False)
    control_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_clause: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(64), nullable=False, default="Not assessed"
    )  # Pass — Evidence verified | Fail | Partial | Not verified | Not assessed | Not applicable | Pending human review

    finding_description: Mapped[str] = mapped_column(Text, nullable=False)
    expected_control: Mapped[str] = mapped_column(Text, nullable=False)
    observed_condition: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_references: Mapped[list | None] = mapped_column(JSON, nullable=True)
    evidence_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="medium")
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_remediation: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    remediation_status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")  # open | remediated | waived
    recheck_history: Mapped[list | None] = mapped_column(JSON, nullable=True)

    assessment: Mapped["Part11Assessment | None"] = relationship(back_populates="findings", foreign_keys=[assessment_id])


class Part11Deliverable(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "part11_deliverables"
    __table_args__ = (
        Index("ix_p11_deliv_proj_code", "project_id", "deliverable_code"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    assessment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("part11_assessments.id", ondelete="SET NULL"), nullable=True
    )
    deliverable_code: Mapped[str] = mapped_column(String(32), nullable=False)  # P11-D01 .. P11-D12
    deliverable_title: Mapped[str] = mapped_column(String(256), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")  # draft | under_review | approved | rejected
    content_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    export_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("export_records.id", ondelete="SET NULL"), nullable=True
    )

    assessment: Mapped["Part11Assessment | None"] = relationship(back_populates="deliverables", foreign_keys=[assessment_id])
    approved_by: Mapped["User | None"] = relationship("User", foreign_keys=[approved_by_id])
    export_record: Mapped["ExportRecord | None"] = relationship("ExportRecord", foreign_keys=[export_record_id])
