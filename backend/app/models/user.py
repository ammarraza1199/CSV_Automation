"""
User model.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.project import ProjectMembership
    from app.models.audit import AuditEvent

# System-level roles (application-wide)
SYSTEM_ROLES = [
    "administrator",
    "csv_engineer",
    "validation_engineer",
    "qa_reviewer",
    "system_owner",
    "auditor",
]


class User(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False, default="csv_engineer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project_memberships: Mapped[list["ProjectMembership"]] = relationship(
        "ProjectMembership",
        foreign_keys="ProjectMembership.user_id",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    audit_events: Mapped[list["AuditEvent"]] = relationship(back_populates="actor")

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"
