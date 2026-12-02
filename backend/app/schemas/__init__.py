"""
Pydantic schemas for all API requests and responses.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


# ─── Common ───────────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


class ErrorResponse(BaseModel):
    detail: str
    code: str | None = None


class JobResponse(BaseModel):
    job_id: str
    status: str
    message: str


# ─── Auth ────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8)
    role: str = "csv_engineer"


class UserUpdate(BaseModel):
    full_name: str | None = None
    role: str | None = None
    is_active: bool | None = None


# ─── Projects ────────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    organization: str = Field(min_length=2, max_length=255)
    description: str | None = None
    system_name: str | None = None
    system_type: str | None = None
    system_vendor: str | None = None
    system_version: str | None = None
    intended_use: str | None = None
    business_process: str | None = None
    system_owner_name: str | None = None
    validation_lead_name: str | None = None
    site_environment: str | None = None
    scope_description: str | None = None
    exclusions: str | None = None
    gxp_relevance: str = "under_assessment"
    gxp_rationale: str | None = None
    applicable_sops: str | None = None
    required_deliverables: str | None = None
    data_classification: str | None = None
    hosting_restrictions: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    organization: str | None = None
    description: str | None = None
    status: str | None = None
    system_name: str | None = None
    system_type: str | None = None
    system_vendor: str | None = None
    system_version: str | None = None
    intended_use: str | None = None
    business_process: str | None = None
    system_owner_name: str | None = None
    validation_lead_name: str | None = None
    site_environment: str | None = None
    scope_description: str | None = None
    exclusions: str | None = None
    gxp_relevance: str | None = None
    gxp_rationale: str | None = None
    applicable_sops: str | None = None
    required_deliverables: str | None = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    organization: str
    status: str
    description: str | None
    system_name: str | None
    system_type: str | None
    system_vendor: str | None
    system_version: str | None
    intended_use: str | None
    business_process: str | None
    system_owner_name: str | None
    validation_lead_name: str | None
    site_environment: str | None
    scope_description: str | None
    exclusions: str | None
    gxp_relevance: str
    gxp_rationale: str | None
    applicable_sops: str | None
    required_deliverables: str | None
    data_classification: str | None
    hosting_restrictions: str | None
    created_at: datetime
    updated_at: datetime


class ProjectSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    organization: str
    status: str
    gxp_relevance: str
    system_name: str | None
    created_at: datetime


class MembershipCreate(BaseModel):
    user_id: uuid.UUID
    project_role: str = "csv_engineer"


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    project_role: str
    is_active: bool
    created_at: datetime


# ─── Documents ───────────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    original_filename: str
    file_extension: str
    content_type: str
    file_size_bytes: int
    sha256_hash: str
    document_type: str
    document_title: str | None
    document_version_label: str | None
    status: str
    parse_error: str | None
    page_count: int | None
    extracted_text_length: int | None
    is_duplicate: bool
    created_at: datetime
    updated_at: datetime


class DocumentUpdate(BaseModel):
    document_type: str | None = None
    document_title: str | None = None
    document_version_label: str | None = None


# ─── Requirements ─────────────────────────────────────────────────────────────

class RequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    req_id: str
    current_version: int
    status: str
    category: str
    statement: str
    source_excerpt: str | None
    is_ai_generated: bool
    ambiguity_flag: bool
    duplication_flag: bool
    conflict_flag: bool
    testability_flag: bool
    ai_notes: str | None
    review_notes: str | None
    created_at: datetime
    updated_at: datetime


class RequirementUpdate(BaseModel):
    statement: str | None = None
    category: str | None = None
    status: str | None = None
    review_notes: str | None = None
    ambiguity_flag: bool | None = None
    testability_flag: bool | None = None
    change_reason: str | None = None


class RequirementCreate(BaseModel):
    statement: str = Field(min_length=10)
    category: str = "functional"
    source_excerpt: str | None = None
    source_document_id: uuid.UUID | None = None


# ─── Jobs ────────────────────────────────────────────────────────────────────

class WorkflowJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID | None
    job_type: str
    status: str
    celery_task_id: str | None
    error_message: str | None
    attempt_count: int
    started_at: datetime | None
    completed_at: datetime | None
    result_payload: dict | None
    created_at: datetime


# ─── Audit ───────────────────────────────────────────────────────────────────

class AuditEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    event_type: str
    artifact_type: str | None
    artifact_id: str | None
    artifact_version: int | None
    description: str | None
    ip_address: str | None
    created_at: datetime


# ─── Health ──────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    storage: str
    ai_provider: str
    timestamp: datetime


# ─── Risks (Multi-Methodology Pharmaceutical Risk Management) ──────────────────

class RiskCreate(BaseModel):
    failure_mode: str = Field(min_length=3)
    cause: str | None = None
    effect: str | None = None
    impact_description: str | None = None
    current_controls: str | None = None
    proposed_controls: str | None = None
    rationale: str | None = None
    methodology: str = "fmea"  # fmea, matrix_5x5, hazop, fta, haccp, bowtie, cybersecurity_nist, ai_risk_rmf
    methodology_data: dict | None = None
    normalized_risk_level: str | None = None
    category: str | None = None
    gamp_category: int | None = None
    source_finding_id: uuid.UUID | None = None
    pre_mitigation_scores: dict | None = None  # e.g. {"severity": 4, "occurrence": 3, "detectability": 2}
    post_mitigation_scores: dict | None = None
    calculated_pre_risk_level: str | None = None
    calculated_post_risk_level: str | None = None
    is_ai_generated: bool = False


class RiskUpdate(BaseModel):
    failure_mode: str | None = None
    cause: str | None = None
    effect: str | None = None
    impact_description: str | None = None
    current_controls: str | None = None
    proposed_controls: str | None = None
    rationale: str | None = None
    methodology: str | None = None
    methodology_data: dict | None = None
    normalized_risk_level: str | None = None
    status: str | None = None
    pre_mitigation_scores: dict | None = None
    post_mitigation_scores: dict | None = None
    calculated_pre_risk_level: str | None = None
    calculated_post_risk_level: str | None = None
    change_reason: str | None = None


class RiskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    risk_id: str
    current_version: int
    status: str
    methodology: str = "fmea"
    methodology_data: dict | None = None
    normalized_risk_level: str | None = None
    category: str | None = None
    source_finding_id: uuid.UUID | None = None
    failure_mode: str
    cause: str | None
    effect: str | None
    impact_description: str | None
    current_controls: str | None
    proposed_controls: str | None
    rationale: str | None
    pre_mitigation_scores: dict | None
    post_mitigation_scores: dict | None
    calculated_pre_risk_level: str | None
    calculated_post_risk_level: str | None
    is_ai_generated: bool
    reviewed_by_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


# ─── Test Cases & Protocols ──────────────────────────────────────────────────

class TestStepSchema(BaseModel):
    step_number: int
    action: str
    expected_result: str
    evidence_required: bool = True


class TestCaseCreate(BaseModel):
    title: str = Field(min_length=3)
    test_type: str = "functional"
    objective: str | None = None
    preconditions: str | None = None
    test_data: str | None = None
    steps: list[dict] | None = None
    evidence_requirements: str | None = None
    is_ai_generated: bool = False


class TestCaseUpdate(BaseModel):
    title: str | None = None
    test_type: str | None = None
    status: str | None = None
    objective: str | None = None
    preconditions: str | None = None
    test_data: str | None = None
    steps: list[dict] | None = None
    evidence_requirements: str | None = None
    change_reason: str | None = None


class TestCaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    test_id: str
    current_version: int
    status: str
    test_type: str
    title: str
    objective: str | None
    preconditions: str | None
    test_data: str | None
    steps: list[dict] | None
    evidence_requirements: str | None
    missing_acceptance_criteria: bool
    is_ai_generated: bool
    approved_by_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


# ─── Test Execution & Evidence ───────────────────────────────────────────────

class StepResultCreate(BaseModel):
    step_number: int
    result: str = "pass"  # pass | fail | blocked | not_applicable | pending
    actual_result: str | None = None
    notes: str | None = None
    discrepancy_description: str | None = None


class StepResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    execution_id: uuid.UUID
    step_number: int
    result: str
    actual_result: str | None
    notes: str | None
    discrepancy_description: str | None
    created_at: datetime


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    execution_id: uuid.UUID
    step_number: int | None
    original_filename: str
    storage_key: str
    file_size_bytes: int
    sha256_hash: str
    content_type: str
    description: str | None
    uploaded_by_id: uuid.UUID
    created_at: datetime


class TestExecutionCreate(BaseModel):
    test_case_id: uuid.UUID
    execution_environment: str | None = "Staging / Qualification"
    system_version_tested: str | None = "1.0.0"
    overall_notes: str | None = None


class TestExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    test_case_id: uuid.UUID
    executed_against_version: int
    tester_id: uuid.UUID
    execution_environment: str | None
    system_version_tested: str | None
    started_at: datetime | None
    completed_at: datetime | None
    status: str
    overall_notes: str | None
    created_at: datetime
    step_results: list[StepResultResponse] = []
    evidence: list[EvidenceResponse] = []


# ─── Traceability Matrix ─────────────────────────────────────────────────────

class TraceLinkCreate(BaseModel):
    link_type: str  # requirement_to_risk | requirement_to_test_case | risk_to_test_case | etc.
    source_type: str
    source_id: uuid.UUID
    target_type: str
    target_id: uuid.UUID
    rationale: str | None = None


class TraceLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    link_type: str
    status: str
    source_type: str
    source_id: uuid.UUID
    target_type: str
    target_id: uuid.UUID
    rationale: str | None
    is_ai_proposed: bool
    created_at: datetime


class RTMEntry(BaseModel):
    requirement_id: uuid.UUID
    req_id: str
    statement: str
    category: str
    requirement_status: str
    risks: list[dict] = []
    test_cases: list[dict] = []
    executions: list[dict] = []
    evidence: list[dict] = []
    deviations: list[dict] = []
    is_fully_covered: bool = False


class RTMResponse(BaseModel):
    project_id: uuid.UUID
    total_requirements: int
    covered_requirements: int
    coverage_percentage: float
    total_risks: int
    total_test_cases: int
    total_executions: int
    entries: list[RTMEntry]


# ─── Deviations & CAPA ───────────────────────────────────────────────────────

class CAPAActionCreate(BaseModel):
    action_type: str = "corrective"  # corrective | preventive
    description: str
    owner_id: uuid.UUID | None = None
    due_date: datetime | None = None


class CAPAActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    deviation_id: uuid.UUID
    action_type: str
    description: str
    status: str
    owner_id: uuid.UUID | None
    due_date: datetime | None
    closed_at: datetime | None
    closure_notes: str | None
    created_at: datetime


class DeviationCreate(BaseModel):
    title: str = Field(min_length=3)
    description: str | None = None
    impact_assessment: str | None = None
    root_cause: str | None = None
    test_execution_id: uuid.UUID | None = None


class DeviationUpdate(BaseModel):
    title: str | None = None
    status: str | None = None
    description: str | None = None
    impact_assessment: str | None = None
    root_cause: str | None = None


class DeviationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    deviation_id: str
    status: str
    title: str
    description: str | None
    impact_assessment: str | None
    root_cause: str | None
    test_execution_id: uuid.UUID | None
    reported_by_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    capa_actions: list[CAPAActionResponse] = []


# ─── Document Export ─────────────────────────────────────────────────────────

class ExportRequest(BaseModel):
    export_type: str  # requirements_register | risk_assessment | test_protocol | test_report | traceability_matrix | audit_trail | validation_summary | part11_matrix
    format: str = "docx"  # docx | xlsx | pdf | csv | json


class ExportRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    export_type: str
    format: str
    storage_key: str
    file_size_bytes: int | None
    status: str
    artifact_version_manifest: dict | None
    created_at: datetime


# ─── 21 CFR Part 11 Compliance ──────────────────────────────────────────────

class RegulatorySourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_id: str
    title: str
    url: str
    version: str
    source_type: str
    is_active: bool
    checksum: str | None
    retrieved_at: datetime


class Part11ControlResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    control_id: str
    source_id: str
    clause: str
    title: str
    description: str
    control_type: str
    default_severity: str


class Part11AssessmentCreate(BaseModel):
    system_name: str
    system_version: str = "1.0.0"
    intended_use: str
    regulated_process: str | None = None
    system_boundary: str | None = None
    record_types: list[str] | None = None
    applicable_predicate_rules: list[str] | None = None
    relies_on_electronic_records: bool = True
    replaces_handwritten_signatures: bool = True
    is_open_system: bool = False
    customer_sops: list[str] | None = None
    rationale: str | None = None


class Part11AssessmentUpdate(BaseModel):
    intended_use: str | None = None
    regulated_process: str | None = None
    system_boundary: str | None = None
    relies_on_electronic_records: bool | None = None
    replaces_handwritten_signatures: bool | None = None
    is_open_system: bool | None = None
    status: str | None = None
    rationale: str | None = None


class Part11FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    assessment_id: uuid.UUID | None
    finding_id: str
    control_id: str
    source_clause: str
    status: str
    finding_description: str
    expected_control: str
    observed_condition: str
    evidence_references: list | None
    evidence_hash: str | None
    source_excerpt: str | None
    severity: str
    rationale: str | None
    ai_rationale: str | None
    recommended_remediation: str | None
    reviewer_decision: str | None
    remediation_status: str
    created_at: datetime


class Part11DeliverableResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    assessment_id: uuid.UUID | None
    deliverable_code: str
    deliverable_title: str
    version: int
    status: str
    content_json: dict | None
    approved_by_id: uuid.UUID | None
    approved_at: datetime | None
    export_record_id: uuid.UUID | None
    created_at: datetime


class Part11AssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    system_name: str
    system_version: str
    intended_use: str
    regulated_process: str | None
    system_boundary: str | None
    record_types: list[str] | None
    applicable_predicate_rules: list[str] | None
    relies_on_electronic_records: bool
    replaces_handwritten_signatures: bool
    is_open_system: bool
    customer_sops: list[str] | None
    status: str
    assessment_version: int
    approved_by_id: uuid.UUID | None
    approved_at: datetime | None
    rationale: str | None
    created_at: datetime
    findings: list[Part11FindingResponse] = []
    deliverables: list[Part11DeliverableResponse] = []

