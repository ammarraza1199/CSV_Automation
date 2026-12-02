"""
Project, ProjectMembership, and ProjectConfiguration models.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, ForeignKey, Index, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.document import SourceDocument
    from app.models.requirement import Requirement
    from app.models.risk import Risk
    from app.models.test_case import TestCase

# Project-level roles (within a project)
PROJECT_ROLES = [
    "project_admin",
    "csv_engineer",
    "validation_engineer",
    "qa_reviewer",
    "system_owner",
    "auditor",
]

PROJECT_STATUSES = [
    "draft",
    "active",
    "on_hold",
    "complete",
    "archived",
]

GXP_RELEVANCE_OPTIONS = [
    "gxp_critical",
    "gxp_supporting",
    "non_gxp",
    "under_assessment",
]


class Project(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    organization: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="draft")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # System details
    system_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    system_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    system_vendor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    system_version: Mapped[str | None] = mapped_column(String(128), nullable=True)
    intended_use: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_process: Mapped[str | None] = mapped_column(Text, nullable=True)

    # People
    system_owner_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    validation_lead_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Scope
    site_environment: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scope_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    exclusions: Mapped[str | None] = mapped_column(Text, nullable=True)

    # GxP
    gxp_relevance: Mapped[str] = mapped_column(String(64), nullable=False, default="under_assessment")
    gxp_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Regulatory
    applicable_sops: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_deliverables: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_classification: Mapped[str | None] = mapped_column(String(64), nullable=True)
    hosting_restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Creator
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    # Relationships
    created_by: Mapped["User | None"] = relationship(foreign_keys=[created_by_id])
    memberships: Mapped[list["ProjectMembership"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    configuration: Mapped["ProjectConfiguration | None"] = relationship(
        back_populates="project", uselist=False, cascade="all, delete-orphan"
    )
    documents: Mapped[list["SourceDocument"]] = relationship(back_populates="project")
    requirements: Mapped[list["Requirement"]] = relationship(back_populates="project")
    risks: Mapped[list["Risk"]] = relationship(back_populates="project")
    test_cases: Mapped[list["TestCase"]] = relationship(back_populates="project")

    def __repr__(self) -> str:
        return f"<Project {self.name}>"


class ProjectMembership(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_memberships"
    __table_args__ = (
        Index("ix_membership_project_user", "project_id", "user_id", unique=True),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    project_role: Mapped[str] = mapped_column(String(64), nullable=False, default="csv_engineer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    invited_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    project: Mapped["Project"] = relationship(back_populates="memberships")
    user: Mapped["User"] = relationship(foreign_keys=[user_id], back_populates="project_memberships")

    def __repr__(self) -> str:
        return f"<Membership project={self.project_id} user={self.user_id}>"


class ProjectConfiguration(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "project_configurations"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    # Risk methodology config (stored as JSON for flexibility)
    risk_methodology: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # e.g. {"dimensions": ["probability", "severity"], "scales": {...}, "thresholds": {...}}

    # Document templates
    document_templates: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Approval workflow roles per artifact type
    approval_workflow: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # AI model overrides for this project
    ai_model_overrides: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Misc config
    extra_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="configuration")

    def __repr__(self) -> str:
        return f"<ProjectConfiguration project={self.project_id}>"
