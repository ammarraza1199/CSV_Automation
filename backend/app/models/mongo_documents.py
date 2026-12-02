"""
Beanie MongoDB Document Models for GENQUANTAA CSV Copilot (Option A - MongoDB).
Maps validation lifecycle artifacts into asynchronous MongoDB collections with Pydantic v2 schemas.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import Field
from beanie import Document, Indexed


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class MongoBaseDocument(Document):
    """Base document with UUID string id and UTC timestamps."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=now_utc)
    updated_at: datetime = Field(default_factory=now_utc)

    class Settings:
        use_state_management = True


class UserDocument(MongoBaseDocument):
    email: Indexed(str, unique=True)
    full_name: str
    hashed_password: str
    role: str = "csv_engineer"  # administrator, csv_engineer, qa_reviewer, system_owner, auditor
    is_active: bool = True
    is_email_verified: bool = True
    notes: Optional[str] = None

    class Settings:
        name = "users"


class ProjectDocument(MongoBaseDocument):
    name: Indexed(str)
    organization: str
    status: str = "draft"  # draft, active, on_hold, complete, archived
    description: Optional[str] = None
    system_name: Optional[str] = None
    system_type: Optional[str] = None
    system_vendor: Optional[str] = None
    system_version: Optional[str] = None
    intended_use: Optional[str] = None
    business_process: Optional[str] = None
    system_owner_name: Optional[str] = None
    validation_lead_name: Optional[str] = None
    gxp_relevance: str = "under_assessment"  # gxp_critical, gxp_supporting, non_gxp, under_assessment
    gxp_rationale: Optional[str] = None
    data_classification: Optional[str] = "internal"
    ai_governance_tier: str = "high_risk_annex_iii"  # EU AI Act classification
    created_by_id: Optional[str] = None

    class Settings:
        name = "projects"


class RequirementDocument(MongoBaseDocument):
    project_id: Indexed(str)
    req_id: Indexed(str)
    current_version: int = 1
    status: Indexed(str) = "draft"  # draft, accepted, rejected, deprecated
    category: str = "functional"  # functional, regulatory, security, data_integrity, performance
    statement: str
    source_document_id: Optional[str] = None
    source_excerpt: Optional[str] = None
    is_ai_generated: bool = False
    ambiguity_flag: bool = False
    duplication_flag: bool = False
    conflict_flag: bool = False
    testability_flag: bool = True
    ai_notes: Optional[str] = None
    created_by_id: Optional[str] = None
    reviewed_by_id: Optional[str] = None
    review_notes: Optional[str] = None

    class Settings:
        name = "requirements"


class RiskDocument(MongoBaseDocument):
    project_id: Indexed(str)
    risk_id: Indexed(str)
    current_version: int = 1
    status: Indexed(str) = "draft"  # draft, accepted, rejected, mitigated, residual_accepted
    methodology: Indexed(str) = "fmea"  # fmea, matrix_5x5, hazop, fta, haccp, bowtie, cybersecurity_nist, ai_risk_rmf
    methodology_data: Optional[Dict[str, Any]] = None
    normalized_risk_level: Optional[str] = "Medium"  # Low, Medium, High, Critical
    category: Optional[str] = None
    gamp_category: Optional[int] = None
    lifecycle_phase: Optional[str] = None
    source_finding_id: Optional[str] = None
    failure_mode: str
    cause: Optional[str] = None
    effect: Optional[str] = None
    pre_mitigation_scores: Dict[str, Any] = Field(default_factory=lambda: {"severity": 3, "occurrence": 3, "detectability": 3})
    calculated_pre_risk_level: str = "Medium"
    post_mitigation_scores: Optional[Dict[str, Any]] = None
    calculated_post_risk_level: Optional[str] = None
    mitigations: List[Dict[str, Any]] = Field(default_factory=list)
    created_by_id: Optional[str] = None
    reviewed_by_id: Optional[str] = None

    class Settings:
        name = "risks"


class TestCaseDocument(MongoBaseDocument):
    project_id: Indexed(str)
    test_id: Indexed(str)
    current_version: int = 1
    status: Indexed(str) = "draft"  # draft, approved, deprecated
    test_type: str = "oq"  # iq, oq, pq, uat
    title: str
    objective: Optional[str] = None
    preconditions: Optional[str] = None
    test_data: Optional[str] = None
    steps: List[Dict[str, Any]] = Field(default_factory=list)
    created_by_id: Optional[str] = None
    approved_by_id: Optional[str] = None

    class Settings:
        name = "test_cases"


class TestExecutionDocument(MongoBaseDocument):
    project_id: Indexed(str)
    test_case_id: Indexed(str)
    execution_number: int = 1
    status: Indexed(str) = "in_progress"  # in_progress, passed, failed, blocked, cancelled
    execution_environment: Optional[str] = "Validation Staging"
    tester_id: str
    summary_notes: Optional[str] = None
    step_results: List[Dict[str, Any]] = Field(default_factory=list)
    evidence_files: List[Dict[str, Any]] = Field(default_factory=list)
    completed_at: Optional[datetime] = None

    class Settings:
        name = "test_executions"


class DeviationDocument(MongoBaseDocument):
    project_id: Indexed(str)
    deviation_id: Indexed(str)
    status: Indexed(str) = "open"  # open, under_investigation, capa_pending, closed
    title: str
    description: Optional[str] = None
    impact_assessment: Optional[str] = None
    root_cause: Optional[str] = None
    test_execution_id: Optional[str] = None
    reported_by_id: str
    root_cause_accepted_by_id: Optional[str] = None
    closed_at: Optional[datetime] = None

    class Settings:
        name = "deviations"


class TraceLinkDocument(MongoBaseDocument):
    project_id: Indexed(str)
    from_artifact_type: str  # requirement, risk, test_case, deviation
    from_artifact_id: str
    to_artifact_type: str
    to_artifact_id: str
    relationship_type: str = "verifies"  # verifies, mitigates, relates_to, caused_by
    created_by_id: Optional[str] = None

    class Settings:
        name = "trace_links"


class AuditEventDocument(MongoBaseDocument):
    project_id: Optional[str] = None
    actor_id: Optional[str] = None
    event_type: Indexed(str)  # auth.login, requirement.create, approval.sign, etc.
    artifact_type: Optional[str] = None
    artifact_id: Optional[str] = None
    artifact_version: Optional[int] = None
    description: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    class Settings:
        name = "audit_events"


class Part11AssessmentDocument(MongoBaseDocument):
    project_id: Indexed(str, unique=True)
    system_name: str
    system_version: str
    intended_use: str
    regulated_process: Optional[str] = None
    relies_on_electronic_records: bool = True
    replaces_handwritten_signatures: bool = True
    is_open_system: bool = False
    applicable_predicate_rules: List[str] = Field(default_factory=list)
    assessed_by_id: Optional[str] = None
    status: str = "draft"  # draft, approved

    class Settings:
        name = "part11_assessments"


class Part11FindingDocument(MongoBaseDocument):
    project_id: Indexed(str)
    finding_id: Indexed(str)
    control_id: str
    source_clause: str
    status: str  # Compliant, Gap, Remediation Required, Not applicable
    finding_description: str
    expected_control: Optional[str] = None
    observed_condition: Optional[str] = None
    severity: str = "medium"
    recommended_remediation: Optional[str] = None

    class Settings:
        name = "part11_findings"


class Part11DeliverableDocument(MongoBaseDocument):
    project_id: Indexed(str)
    deliverable_code: Indexed(str)  # P11-D01 to P11-D12
    title: str
    content_json: Dict[str, Any] = Field(default_factory=dict)
    format: str = "json"
    status: str = "compiled"
    version: int = 1

    class Settings:
        name = "part11_deliverables"


class RegulatoryStandardDocument(MongoBaseDocument):
    code: Indexed(str, unique=True)
    name: str
    issuing_body: str
    category: str
    description: Optional[str] = None
    jurisdiction: str = "GLOBAL"
    is_binding: bool = False
    status: str = "ACTIVE"
    scope: Optional[str] = None

    class Settings:
        name = "regulatory_standards"


class RegulatoryClauseDocument(MongoBaseDocument):
    standard_code: Indexed(str)
    version_label: str = "Current"
    clause_number: Indexed(str)
    title: str
    official_text: str
    guidance_notes: Optional[str] = None
    is_mandatory: bool = True
    verification_status: str = "OFFICIAL_VERIFIED"
    criticality: str = "MAJOR"
    weight: float = 1.0
    applicability_criteria: Dict[str, Any] = Field(default_factory=dict)

    class Settings:
        name = "regulatory_clauses"


class DocumentClassificationDocument(MongoBaseDocument):
    document_id: Indexed(str)
    project_id: Indexed(str)
    detected_category: str
    detected_doc_type: str
    confirmed_doc_type: str
    confidence_score: float = 0.0
    extracted_doc_id: Optional[str] = None
    extracted_version: Optional[str] = None
    department: Optional[str] = None
    organization: Optional[str] = None
    process_name: Optional[str] = None
    intended_purpose: Optional[str] = None
    main_sections: List[str] = Field(default_factory=list)
    referenced_standards: List[str] = Field(default_factory=list)
    key_topics: List[str] = Field(default_factory=list)
    classification_rationale: Optional[str] = None

    class Settings:
        name = "document_classifications"


class ComplianceAssessmentDocument(MongoBaseDocument):
    project_id: Indexed(str)
    document_id: Indexed(str)
    assessment_version: int = 1
    status: Indexed(str) = "QUEUED"  # QUEUED, PROCESSING, COMPLETED, FAILED, APPROVED
    applied_standards: List[str] = Field(default_factory=list)
    completeness_score: float = 0.0
    coverage_summary: Dict[str, Any] = Field(default_factory=dict)
    executive_summary: Optional[str] = None
    gap_summary: Optional[str] = None
    overall_recommendations: List[str] = Field(default_factory=list)
    assessed_by_id: Optional[str] = None
    approved_by_id: Optional[str] = None
    approved_at: Optional[datetime] = None

    class Settings:
        name = "compliance_assessments"


class ComplianceFindingDocument(MongoBaseDocument):
    assessment_id: Indexed(str)
    clause_id: Optional[str] = None
    standard_code: str
    clause_number: str
    clause_title: str
    status: Indexed(str) = "PENDING_REVIEW"
    confidence: float = 1.0
    evaluation_notes: str
    gap_description: Optional[str] = None
    remediation_recommendation: Optional[str] = None
    severity: str = "MAJOR"
    evidence_items: List[Dict[str, Any]] = Field(default_factory=list)
    is_accepted: bool = False
    converted_to_risk_id: Optional[str] = None
    converted_to_deviation_id: Optional[str] = None

    class Settings:
        name = "compliance_findings"


# List of all Beanie document models for initialization
ALL_MONGO_DOCUMENTS = [
    UserDocument,
    ProjectDocument,
    RequirementDocument,
    RiskDocument,
    TestCaseDocument,
    TestExecutionDocument,
    DeviationDocument,
    TraceLinkDocument,
    AuditEventDocument,
    Part11AssessmentDocument,
    Part11FindingDocument,
    Part11DeliverableDocument,
    RegulatoryStandardDocument,
    RegulatoryClauseDocument,
    DocumentClassificationDocument,
    ComplianceAssessmentDocument,
    ComplianceFindingDocument,
]

