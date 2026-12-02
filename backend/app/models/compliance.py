"""
SQLAlchemy models for Document Compliance Intelligence:
- DocumentClassification: AI-detected category, document type, confidence, metadata.
- ComplianceAssessment: Master assessment record with deterministic completeness score.
- ComplianceFinding: Requirement-level finding with 6 status classifications.
- ComplianceEvidence: Exact source citations (page, paragraph, section, cell, quotes).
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
    from app.models.project import Project
    from app.models.document import SourceDocument
    from app.models.user import User
    from app.models.regulatory import RegulatoryClause
    from app.models.risk import Risk
    from app.models.deviation import Deviation


class DocumentClassification(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "document_classifications"
    __table_args__ = (
        Index("ix_doc_class_doc_proj", "document_id", "project_id"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_documents.id", ondelete="CASCADE"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )

    detected_category: Mapped[str] = mapped_column(
        String(64), nullable=False
    )  # CSV_VALIDATION, PHARMA_QUALITY, SECURITY_AI, OTHER
    detected_doc_type: Mapped[str] = mapped_column(String(64), nullable=False)  # 35+ types
    confirmed_doc_type: Mapped[str] = mapped_column(String(64), nullable=False)  # User confirmed/corrected
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)  # 0.0 to 1.0

    # Structured metadata extracted by AI
    extracted_doc_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    extracted_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    department: Mapped[str | None] = mapped_column(String(128), nullable=True)
    organization: Mapped[str | None] = mapped_column(String(128), nullable=True)
    process_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    intended_purpose: Mapped[str | None] = mapped_column(Text, nullable=True)
    jurisdiction: Mapped[str | None] = mapped_column(String(64), nullable=True)

    main_sections: Mapped[list | None] = mapped_column(JSON, nullable=True)
    referenced_standards: Mapped[list | None] = mapped_column(JSON, nullable=True)
    key_topics: Mapped[list | None] = mapped_column(JSON, nullable=True)
    classification_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    document: Mapped["SourceDocument"] = relationship("SourceDocument")
    project: Mapped["Project"] = relationship("Project")

    def __repr__(self) -> str:
        return f"<DocumentClassification {self.confirmed_doc_type} ({self.confidence_score:.2f})>"


class ComplianceAssessment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "compliance_assessments"
    __table_args__ = (
        Index("ix_comp_assess_proj_doc", "project_id", "document_id"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_documents.id", ondelete="CASCADE"), nullable=False
    )

    assessment_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="QUEUED"
    )  # QUEUED, PROCESSING, COMPLETED, FAILED, UNDER_REVIEW, APPROVED

    # Selected standard versions applied (list of UUID strings or standard codes)
    applied_standards: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # Deterministic Completeness Score (0.0 to 100.0) calculated by backend logic
    completeness_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Coverage breakdown summary counts:
    # {"fully_addressed": X, "partially_addressed": Y, "not_addressed": Z, "not_applicable": W, "unable_to_verify": V, "total_applicable": T}
    coverage_summary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    executive_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    gap_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    overall_recommendations: Mapped[list | None] = mapped_column(JSON, nullable=True)

    assessed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    document: Mapped["SourceDocument"] = relationship("SourceDocument")
    project: Mapped["Project"] = relationship("Project")
    assessed_by: Mapped["User | None"] = relationship("User", foreign_keys=[assessed_by_id])
    reviewed_by: Mapped["User | None"] = relationship("User", foreign_keys=[reviewed_by_id])
    approved_by: Mapped["User | None"] = relationship("User", foreign_keys=[approved_by_id])

    findings: Mapped[list["ComplianceFinding"]] = relationship(
        "ComplianceFinding", back_populates="assessment", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ComplianceAssessment {self.id} (Score: {self.completeness_score:.1f}%)>"


class ComplianceFinding(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "compliance_findings"
    __table_args__ = (
        Index("ix_comp_finding_assess_clause", "assessment_id", "clause_id"),
        Index("ix_comp_finding_status", "status"),
    )

    assessment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("compliance_assessments.id", ondelete="CASCADE"), nullable=False
    )
    clause_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regulatory_clauses.id", ondelete="CASCADE"), nullable=False
    )

    # 6 Standard Regulatory Status Classifications
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PENDING_REVIEW"
    )  # FULLY_ADDRESSED, PARTIALLY_ADDRESSED, NOT_ADDRESSED, NOT_APPLICABLE, UNABLE_TO_VERIFY, PENDING_REVIEW

    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    evaluation_notes: Mapped[str] = mapped_column(Text, nullable=False)
    gap_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    remediation_recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(
        String(32), nullable=False, default="MAJOR"
    )  # CRITICAL, MAJOR, MINOR, INFO

    is_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_override_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    user_comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Traceability bridges
    converted_to_risk_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    converted_to_deviation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )

    assessment: Mapped["ComplianceAssessment"] = relationship("ComplianceAssessment", back_populates="findings")
    clause: Mapped["RegulatoryClause"] = relationship("RegulatoryClause", back_populates="findings")
    evidence_items: Mapped[list["ComplianceEvidence"]] = relationship(
        "ComplianceEvidence", back_populates="finding", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ComplianceFinding {self.status} on Clause {self.clause_id}>"


class ComplianceEvidence(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "compliance_evidence"

    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("compliance_findings.id", ondelete="CASCADE"), nullable=False
    )

    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    paragraph_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cell_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)  # For spreadsheets
    quoted_text: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_coordinates: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # Bounding box or text offset

    finding: Mapped["ComplianceFinding"] = relationship("ComplianceFinding", back_populates="evidence_items")

    def __repr__(self) -> str:
        return f"<ComplianceEvidence p.{self.page_number} sec.{self.section_number}>"

