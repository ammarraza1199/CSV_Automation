"""
SQLAlchemy models for the Central Regulatory Knowledge Base.
Supports version-controlled international standards:
ICH Q9(R1), ICH Q10, GAMP 5, FDA CSA, EU GMP Annex 11, EU GMP Annex 15,
21 CFR Part 11, ALCOA+, NIST CSF 2.0, ISO 27001, NIST AI RMF, ISO 42001, EU AI Act.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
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
    from app.models.user import User
    from app.models.compliance import ComplianceFinding


class RegulatoryStandard(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "regulatory_standards"

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    issuing_body: Mapped[str] = mapped_column(String(128), nullable=False)  # ICH, ISPE, US FDA, EMA, NIST, ISO, etc.
    category: Mapped[str] = mapped_column(String(64), nullable=False)  # PHARMA_QUALITY_RISK, COMPUTERIZED_SYSTEMS, DATA_INTEGRITY, CYBERSECURITY, AI_GOVERNANCE
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    jurisdiction: Mapped[str] = mapped_column(String(64), nullable=False, default="GLOBAL")  # US, EU, GLOBAL, INTERNATIONAL
    is_binding: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # True = Binding Regulation, False = Guidance/Standard
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", nullable=False)  # ACTIVE, SUPERSEDED, DRAFT
    scope: Mapped[str | None] = mapped_column(Text, nullable=True)

    versions: Mapped[list["RegulatoryVersion"]] = relationship(
        "RegulatoryVersion", back_populates="standard", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<RegulatoryStandard {self.code}: {self.name}>"


class RegulatoryVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "regulatory_versions"

    standard_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regulatory_standards.id", ondelete="CASCADE"), nullable=False
    )
    version_label: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g., "Revision 1", "Second Edition", "2024 Final"
    publication_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    effective_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    official_source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    document_checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)  # SHA-256 of official publication
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    standard: Mapped["RegulatoryStandard"] = relationship("RegulatoryStandard", back_populates="versions")
    approved_by: Mapped["User | None"] = relationship("User", foreign_keys=[approved_by_id])
    clauses: Mapped[list["RegulatoryClause"]] = relationship(
        "RegulatoryClause", back_populates="version", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<RegulatoryVersion {self.version_label}>"


class RegulatoryClause(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "regulatory_clauses"
    __table_args__ = (
        Index("ix_reg_clause_ver_num", "version_id", "clause_number"),
    )

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regulatory_versions.id", ondelete="CASCADE"), nullable=False
    )
    clause_number: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. "5.1", "§ 11.10(a)", "Annex 11.4", "GOVERN 1.1"
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    official_text: Mapped[str] = mapped_column(Text, nullable=False)
    guidance_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="OFFICIAL_VERIFIED", nullable=False
    )  # OFFICIAL_VERIFIED, PENDING_VERIFICATION
    criticality: Mapped[str] = mapped_column(
        String(32), default="MAJOR", nullable=False
    )  # CRITICAL, MAJOR, MINOR, INFO
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    applicability_criteria: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )  # e.g., {"doc_types": ["URS", "FRS", "CSV_PLAN"], "gamp_categories": [3, 4, 5]}

    version: Mapped["RegulatoryVersion"] = relationship("RegulatoryVersion", back_populates="clauses")
    findings: Mapped[list["ComplianceFinding"]] = relationship(
        "ComplianceFinding", back_populates="clause"
    )

    def __repr__(self) -> str:
        return f"<RegulatoryClause {self.clause_number}: {self.title}>"

