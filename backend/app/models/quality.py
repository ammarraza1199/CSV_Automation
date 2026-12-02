"""
QualityFinding model — output from the Quality Gate Engine.
"""
from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column


from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

FINDING_SEVERITIES = ["block", "warning", "info"]
FINDING_STATUSES = ["open", "acknowledged", "resolved", "waived"]


class QualityFinding(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "quality_findings"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workflow_jobs.id"), nullable=True
    )
    gate_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    artifact_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    remediation_hint: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExportRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "export_records"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    export_type: Mapped[str] = mapped_column(String(64), nullable=False)
    # e.g. requirements_register | risk_assessment | traceability_matrix | validation_report
    format: Mapped[str] = mapped_column(String(16), nullable=False)  # xlsx | docx | pdf
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    generated_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    artifact_version_manifest: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="generating")
