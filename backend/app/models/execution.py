"""
TestExecution, StepResult, Evidence models.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

EXECUTION_STATUSES = [
    "in_progress",
    "passed",
    "failed",
    "blocked",
    "not_executed",
    "under_review",
]

STEP_RESULT_VALUES = [
    "pass",
    "fail",
    "blocked",
    "not_applicable",
    "pending",
]


class TestExecution(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "test_executions"
    __table_args__ = (
        Index("ix_exec_test_status", "test_case_id", "status"),
    )

    test_case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False
    )
    # Snapshot of the approved test case version used for this execution
    executed_against_version: Mapped[int] = mapped_column(Integer, nullable=False)
    protocol_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    tester_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    execution_environment: Mapped[str | None] = mapped_column(String(512), nullable=True)
    system_version_tested: Mapped[str | None] = mapped_column(String(128), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="in_progress")
    overall_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    test_case: Mapped["TestCase"] = relationship("TestCase", back_populates="executions", foreign_keys=[test_case_id])
    tester: Mapped["User"] = relationship("User", foreign_keys=[tester_id])
    step_results: Mapped[list["StepResult"]] = relationship(back_populates="execution", cascade="all, delete-orphan")
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="execution")


class StepResult(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "step_results"

    execution_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("test_executions.id", ondelete="CASCADE"), nullable=False
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    result: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    actual_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    discrepancy_description: Mapped[str | None] = mapped_column(Text, nullable=True)

    execution: Mapped["TestExecution"] = relationship(back_populates="step_results")


class Evidence(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "evidence"

    execution_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("test_executions.id", ondelete="CASCADE"), nullable=False
    )
    step_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    execution: Mapped["TestExecution"] = relationship(back_populates="evidence")
    uploaded_by: Mapped["User"] = relationship("User", foreign_keys=[uploaded_by_id])

