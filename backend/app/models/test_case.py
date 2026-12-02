"""
TestCase, TestCaseVersion models.
"""
from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

TEST_STATUSES = [
    "draft",
    "under_review",
    "approved",
    "deprecated",
    "superseded",
]

TEST_TYPES = [
    "installation_qualification",
    "operational_qualification",
    "performance_qualification",
    "functional",
    "regression",
    "security",
    "user_acceptance",
    "other",
]


class TestCase(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "test_cases"
    __table_args__ = (
        Index("ix_test_project_status", "project_id", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    test_id: Mapped[str] = mapped_column(String(64), nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="draft")
    test_type: Mapped[str] = mapped_column(String(64), nullable=False, default="functional")

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    preconditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    test_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Steps stored as JSON array: [{step_num, action, expected_result, evidence_required}]
    steps: Mapped[list | None] = mapped_column(JSON, nullable=True)

    evidence_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    missing_acceptance_criteria: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    project: Mapped["Project"] = relationship("Project", back_populates="test_cases", foreign_keys=[project_id])
    approved_by: Mapped["User | None"] = relationship("User", foreign_keys=[approved_by_id])
    versions: Mapped[list["TestCaseVersion"]] = relationship(back_populates="test_case", cascade="all, delete-orphan")
    executions: Mapped[list["TestExecution"]] = relationship("TestExecution", back_populates="test_case")

    def __repr__(self) -> str:
        return f"<TestCase {self.test_id}>"


class TestCaseVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "test_case_versions"

    test_case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    test_case: Mapped["TestCase"] = relationship(back_populates="versions")
    changed_by: Mapped["User"] = relationship("User", foreign_keys=[changed_by_id])

