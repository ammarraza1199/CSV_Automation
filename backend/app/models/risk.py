"""
Risk, RiskVersion, RiskMitigation, RiskReview, and RiskMethodologyRecommendation models.
Supports 8 Multi-Methodology Pharmaceutical Risk Intelligence formats:
1. FMEA (Failure Mode and Effects Analysis)
2. 5x5 Risk Matrix
3. HAZOP (Hazard and Operability Study)
4. Fault Tree Analysis (FTA)
5. HACCP (Hazard Analysis Critical Control Point)
6. Bowtie Analysis
7. Cybersecurity Risk Assessment (NIST CSF 2.0)
8. AI Risk Assessment (NIST AI RMF 1.0)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User

RISK_STATUSES = [
    "draft",
    "under_review",
    "accepted",
    "rejected",
    "superseded",
    "mitigated",
    "residual_accepted",
]

RISK_METHODOLOGIES = [
    "fmea",
    "matrix_5x5",
    "hazop",
    "fta",
    "haccp",
    "bowtie",
    "cybersecurity_nist",
    "ai_risk_rmf",
]


class Risk(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "risks"
    __table_args__ = (
        Index("ix_risk_project_status", "project_id", "status"),
        Index("ix_risk_project_methodology", "project_id", "methodology"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    risk_id: Mapped[str] = mapped_column(String(64), nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="draft")

    # Multi-Methodology Extension (defaults to 'fmea' for complete backward compatibility)
    methodology: Mapped[str] = mapped_column(String(64), nullable=False, default="fmea")
    
    # Methodology-specific structured payload (JSON):
    # - matrix_5x5: { severity: 1-5, likelihood: 1-5, matrix_category: str }
    # - hazop: { node: str, parameter: str, guide_word: str, deviation: str, safeguards: str }
    # - fta: { top_event: str, logic_gate: str, basic_events: list, cut_sets: list }
    # - haccp: { process_step: str, hazard_type: str, is_ccp: bool, critical_limit: str, monitoring: str }
    # - bowtie: { central_hazard: str, threats: list, preventive_barriers: list, consequences: list, recovery_barriers: list }
    # - cybersecurity_nist: { nist_function: str, asset: str, threat: str, vulnerability: str }
    # - ai_risk_rmf: { rmf_function: str, ai_risk_category: str, human_oversight: str, data_drift_risk: str }
    methodology_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Normalized risk classification for unified pharmaceutical risk register (Low, Medium, High, Critical)
    normalized_risk_level: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # GAMP & Lifecycle Context
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    gamp_category: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lifecycle_phase: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Finding-to-Risk integration link (if converted from Document Compliance finding)
    source_finding_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Core Risk details
    failure_mode: Mapped[str] = mapped_column(Text, nullable=False)
    cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    effect: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_controls: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_controls: Mapped[str | None] = mapped_column(Text, nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Configurable risk scores — raw dimension values stored as JSON
    # The actual risk level is calculated deterministically
    pre_mitigation_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    post_mitigation_scores: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    calculated_pre_risk_level: Mapped[str | None] = mapped_column(String(64), nullable=True)
    calculated_post_risk_level: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Missing-input flag
    missing_inputs: Mapped[list | None] = mapped_column(JSON, nullable=True)

    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    project: Mapped["Project"] = relationship("Project", back_populates="risks", foreign_keys=[project_id])
    reviewed_by: Mapped["User | None"] = relationship("User", foreign_keys=[reviewed_by_id])
    versions: Mapped[list["RiskVersion"]] = relationship(back_populates="risk", cascade="all, delete-orphan")
    mitigations: Mapped[list["RiskMitigation"]] = relationship(
        back_populates="risk", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["RiskReview"]] = relationship(
        back_populates="risk", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Risk {self.risk_id} [{self.methodology}]>"


class RiskVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "risk_versions"

    risk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    risk: Mapped["Risk"] = relationship(back_populates="versions")
    changed_by: Mapped["User"] = relationship("User", foreign_keys=[changed_by_id])


class RiskMitigation(Base, UUIDMixin, TimestampMixin):
    """
    Actionable risk mitigation tracking conforming to ICH Q9(R1) Risk Control lifecycle.
    """
    __tablename__ = "risk_mitigations"

    risk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False
    )
    action_title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    mitigation_type: Mapped[str] = mapped_column(
        String(32), default="PREVENTIVE", nullable=False
    )  # PREVENTIVE, DETECTIVE, CORRECTIVE
    status: Mapped[str] = mapped_column(
        String(32), default="OPEN", nullable=False
    )  # OPEN, IN_PROGRESS, COMPLETED, VERIFIED_EFFECTIVE

    assigned_to_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    target_completion_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_completion_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    risk: Mapped["Risk"] = relationship(back_populates="mitigations")
    assigned_to: Mapped["User | None"] = relationship("User", foreign_keys=[assigned_to_id])
    verified_by: Mapped["User | None"] = relationship("User", foreign_keys=[verified_by_id])

    def __repr__(self) -> str:
        return f"<RiskMitigation {self.action_title} ({self.status})>"


class RiskReview(Base, UUIDMixin, TimestampMixin):
    """
    ICH Q9(R1) Risk Review & QA Formal Sign-off record with electronic signatures.
    """
    __tablename__ = "risk_reviews"

    risk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("risks.id", ondelete="CASCADE"), nullable=False
    )
    review_type: Mapped[str] = mapped_column(
        String(64), default="PERIODIC_REVIEW", nullable=False
    )  # INITIAL_APPROVAL, PERIODIC_REVIEW, POST_MITIGATION_VERIFICATION, CHANGE_TRIGGERED
    review_status: Mapped[str] = mapped_column(
        String(32), default="APPROVED", nullable=False
    )  # APPROVED, REJECTED, REVISION_REQUESTED
    reviewer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    electronic_signature_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    risk: Mapped["Risk"] = relationship(back_populates="reviews")
    reviewer: Mapped["User"] = relationship("User", foreign_keys=[reviewer_id])


class RiskMethodologyRecommendation(Base, UUIDMixin, TimestampMixin):
    """
    Audit log of AI Risk Methodology Recommendations with explainable rationale.
    """
    __tablename__ = "risk_methodology_recommendations"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    system_name: Mapped[str] = mapped_column(String(256), nullable=False)
    system_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    gamp_category: Mapped[int | None] = mapped_column(Integer, nullable=True)
    intended_use: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_methodology: Mapped[str] = mapped_column(String(64), nullable=False)
    secondary_methodologies: Mapped[list | None] = mapped_column(JSON, nullable=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    risk_factors: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    def __repr__(self) -> str:
        return f"<RiskMethodologyRecommendation {self.recommended_methodology}>"
