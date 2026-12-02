"""
WorkflowJob and AgentRun models.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, JSON, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from typing import TYPE_CHECKING

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User





JOB_STATUSES = [
    "queued",
    "running",
    "waiting_for_human",
    "complete",
    "failed",
    "cancelled",
    "timed_out",
]

AGENT_NAMES = [
    "document_intelligence",
    "requirements_analyst",
    "risk_analyst",
    "test_design",
    "traceability_analyst",
    "evidence_reviewer",
    "deviation_capa",
    "report_generator",
    "quality_gate",
    "workflow_orchestrator",
]


class WorkflowJob(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "workflow_jobs"

    project_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    job_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued", index=True)
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    input_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    requested_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    agent_runs: Mapped[list["AgentRun"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    requested_by: Mapped["User | None"] = relationship("User", foreign_keys=[requested_by_id])

    def __repr__(self) -> str:
        return f"<WorkflowJob {self.job_type} {self.status}>"


class AgentRun(Base, UUIDMixin, TimestampMixin):
    """
    Records a single AI agent invocation with full provenance.
    """
    __tablename__ = "agent_runs"

    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workflow_jobs.id", ondelete="CASCADE"), nullable=False
    )
    agent_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    # Prompt versioning
    prompt_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    prompt_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Model info
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(128), nullable=False)

    # Input/output
    input_manifest: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    raw_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    structured_output: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    schema_validation_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    validation_errors: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Cost tracking
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    job: Mapped["WorkflowJob"] = relationship(back_populates="agent_runs")

    def __repr__(self) -> str:
        return f"<AgentRun {self.agent_name} {self.status}>"
