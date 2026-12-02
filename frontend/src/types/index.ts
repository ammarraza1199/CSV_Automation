export type UserRole =
  | 'administrator'
  | 'csv_engineer'
  | 'validation_engineer'
  | 'qa_reviewer'
  | 'system_owner'
  | 'auditor';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export type GxPRelevance = 'gxp_critical' | 'non_gxp' | 'under_assessment';
export type ProjectStatus = 'draft' | 'active' | 'in_review' | 'approved' | 'archived';

export interface Project {
  id: string;
  name: string;
  organization: string;
  status: ProjectStatus;
  description?: string | null;
  system_name?: string | null;
  system_type?: string | null;
  system_vendor?: string | null;
  system_version?: string | null;
  intended_use?: string | null;
  business_process?: string | null;
  system_owner_name?: string | null;
  validation_lead_name?: string | null;
  site_environment?: string | null;
  scope_description?: string | null;
  exclusions?: string | null;
  gxp_relevance: GxPRelevance;
  gxp_rationale?: string | null;
  applicable_sops?: string | null;
  required_deliverables?: string | null;
  data_classification?: string | null;
  hosting_restrictions?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectMembership {
  id: string;
  project_id: string;
  user_id: string;
  project_role: string;
  is_active: boolean;
  created_at: string;
}

export interface SourceDocument {
  id: string;
  project_id: string;
  original_filename: string;
  file_extension: string;
  content_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  document_type: string;
  document_title?: string | null;
  document_version_label?: string | null;
  status: 'pending' | 'processing' | 'processed' | 'failed';
  parse_error?: string | null;
  page_count?: number | null;
  extracted_text_length?: number | null;
  is_duplicate: boolean;
  created_at: string;
  updated_at: string;
}

export interface SourceAnchor {
  id: string;
  document_id: string;
  page_number?: number | null;
  section_heading?: string | null;
  paragraph_index?: number | null;
  excerpt: string;
  bounding_box?: any;
}

export type RequirementCategory = 'functional' | 'regulatory' | 'data_integrity' | 'security' | 'operational';
export type RequirementStatus = 'draft' | 'under_review' | 'accepted' | 'rejected' | 'superseded';

export interface Requirement {
  id: string;
  project_id: string;
  req_id: string;
  current_version: number;
  status: RequirementStatus;
  category: RequirementCategory;
  statement: string;
  source_excerpt?: string | null;
  is_ai_generated: boolean;
  ambiguity_flag: boolean;
  duplication_flag: boolean;
  conflict_flag: boolean;
  testability_flag: boolean;
  ai_notes?: string | null;
  review_notes?: string | null;
  created_at: string;
  updated_at: string;
}

export type RiskMethodology =
  | 'fmea'
  | 'matrix_5x5'
  | 'hazop'
  | 'fta'
  | 'haccp'
  | 'bowtie'
  | 'cybersecurity_nist'
  | 'ai_risk_rmf';

export interface Risk {
  id: string;
  project_id: string;
  risk_id: string;
  current_version: number;
  status: string;
  methodology?: RiskMethodology;
  methodology_data?: Record<string, any> | null;
  normalized_risk_level?: 'Low' | 'Medium' | 'High' | 'Critical' | string | null;
  category?: string | null;
  source_finding_id?: string | null;
  failure_mode: string;
  cause?: string | null;
  effect?: string | null;
  impact_description?: string | null;
  current_controls?: string | null;
  proposed_controls?: string | null;
  rationale?: string | null;
  pre_mitigation_scores?: Record<string, any> | null;
  post_mitigation_scores?: Record<string, any> | null;
  calculated_pre_risk_level?: string | null;
  calculated_post_risk_level?: string | null;
  is_ai_generated: boolean;
  mitigations_count?: number;
  created_at: string;
}

export interface TestCase {
  id: string;
  project_id: string;
  test_id: string;
  current_version: number;
  status: string;
  test_type: string;
  title: string;
  objective?: string | null;
  preconditions?: string | null;
  steps?: Array<{
    step_num: number;
    action: string;
    expected_result: string;
    evidence_required?: string;
  }> | null;
  is_ai_generated: boolean;
  created_at: string;
}

export interface TraceLink {
  id: string;
  project_id: string;
  link_type: string;
  status: 'proposed' | 'confirmed' | 'rejected' | 'stale';
  source_type: string;
  source_id: string;
  target_type: string;
  target_id: string;
  rationale?: string | null;
  is_ai_proposed: boolean;
  created_at: string;
}

export interface AuditEvent {
  id: string;
  project_id?: string | null;
  actor_id?: string | null;
  event_type: string;
  artifact_type?: string | null;
  artifact_id?: string | null;
  artifact_version?: number | null;
  description?: string | null;
  ip_address?: string | null;
  created_at: string;
}

export interface WorkflowJob {
  id: string;
  project_id?: string | null;
  job_type: string;
  status: 'queued' | 'running' | 'waiting_for_human' | 'complete' | 'failed' | 'cancelled';
  error_message?: string | null;
  attempt_count: number;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface StepResult {
  id: string;
  execution_id: string;
  step_number: number;
  result: 'pass' | 'fail' | 'blocked' | 'not_applicable' | 'pending';
  actual_result?: string | null;
  notes?: string | null;
  created_at: string;
}

export interface Evidence {
  id: string;
  execution_id: string;
  step_number?: number | null;
  original_filename: string;
  storage_key: string;
  file_size_bytes: number;
  sha256_hash: string;
  content_type: string;
  description?: string | null;
  created_at: string;
}

export interface TestExecution {
  id: string;
  test_case_id: string;
  executed_against_version: number;
  tester_id: string;
  execution_environment?: string | null;
  system_version_tested?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  status: 'in_progress' | 'passed' | 'failed' | 'blocked';
  overall_notes?: string | null;
  created_at: string;
  step_results?: StepResult[];
  evidence?: Evidence[];
}

export interface RTMEntry {
  requirement_id: string;
  req_id: string;
  statement: string;
  category: string;
  requirement_status: string;
  risks: Array<{ id: string; risk_id: string; status: string; failure_mode: string }>;
  test_cases: Array<{ id: string; test_id: string; title: string; status: string }>;
  executions: Array<{ id: string; test_id: string; status: string; started_at?: string }>;
  evidence: Array<{ id: string; filename: string; sha256: string }>;
  deviations: Array<{ id: string; deviation_id: string; status: string; title: string }>;
  is_fully_covered: boolean;
}

export interface RTMResponse {
  project_id: string;
  total_requirements: number;
  covered_requirements: number;
  coverage_percentage: number;
  total_risks: number;
  total_test_cases: number;
  total_executions: number;
  entries: RTMEntry[];
}

export interface CAPAAction {
  id: string;
  deviation_id: string;
  action_type: string;
  description: string;
  status: string;
  owner_id?: string | null;
  due_date?: string | null;
  closed_at?: string | null;
  closure_notes?: string | null;
  created_at: string;
}

export interface Deviation {
  id: string;
  project_id: string;
  deviation_id: string;
  status: string;
  title: string;
  description?: string | null;
  impact_assessment?: string | null;
  root_cause?: string | null;
  test_execution_id?: string | null;
  reported_by_id: string;
  created_at: string;
  updated_at: string;
  capa_actions?: CAPAAction[];
}

export interface ExportRecord {
  id: string;
  project_id: string;
  export_type: string;
  format: string;
  storage_key: string;
  file_size_bytes?: number | null;
  status: string;
  created_at: string;
}

export interface Part11Control {
  id: string;
  control_id: string;
  source_id: string;
  clause: string;
  title: string;
  description: string;
  control_type: string;
  default_severity: string;
}

export interface Part11Finding {
  id: string;
  project_id: string;
  assessment_id?: string | null;
  finding_id: string;
  control_id: string;
  source_clause: string;
  status: string;
  finding_description: string;
  expected_control: string;
  observed_condition: string;
  severity: string;
  rationale?: string | null;
  recommended_remediation?: string | null;
  reviewer_decision?: string | null;
  remediation_status: string;
  created_at: string;
}

export interface Part11Deliverable {
  id: string;
  project_id: string;
  deliverable_code: string;
  deliverable_title: string;
  version: number;
  status: string;
  content_json?: any;
  created_at: string;
}

export interface Part11Assessment {
  id: string;
  project_id: string;
  system_name: string;
  system_version: string;
  intended_use: string;
  regulated_process?: string | null;
  system_boundary?: string | null;
  record_types?: string[] | null;
  applicable_predicate_rules?: string[] | null;
  relies_on_electronic_records: boolean;
  replaces_handwritten_signatures: boolean;
  is_open_system: boolean;
  status: string;
  assessment_version: number;
  rationale?: string | null;
  created_at: string;
  findings?: Part11Finding[];
  deliverables?: Part11Deliverable[];
}

// ─── Document Intelligence & Regulatory Types ────────────────────────────────

export interface RegulatoryStandardItem {
  id: string;
  code: string;
  name: string;
  issuing_body: string;
  category: string;
  description?: string | null;
  jurisdiction: string;
  is_binding: boolean;
  status: string;
  current_version: string;
  clause_count: number;
}

export interface RegulatoryClauseItem {
  id: string;
  clause_number: string;
  title: string;
  official_text: string;
  guidance_notes?: string | null;
  is_mandatory: boolean;
  criticality: 'CRITICAL' | 'MAJOR' | 'MINOR' | 'INFO';
  weight: number;
  applicability_criteria?: Record<string, any> | null;
}

export interface DocumentClassificationInfo {
  id: string;
  detected_category: string;
  detected_doc_type: string;
  confirmed_doc_type: string;
  confidence_score: number;
  extracted_metadata: {
    doc_id?: string | null;
    version?: string | null;
    department?: string | null;
    organization?: string | null;
    process_name?: string | null;
    intended_purpose?: string | null;
    main_sections?: string[] | null;
    referenced_standards?: string[] | null;
    key_topics?: string[] | null;
  };
  classification_rationale?: string | null;
}

export interface ComplianceEvidenceItem {
  id: string;
  page_number?: number | null;
  section_number?: string | null;
  paragraph_number?: number | null;
  cell_reference?: string | null;
  quoted_text: string;
}

export type ComplianceFindingStatus =
  | 'FULLY_ADDRESSED'
  | 'PARTIALLY_ADDRESSED'
  | 'NOT_ADDRESSED'
  | 'NOT_APPLICABLE'
  | 'UNABLE_TO_VERIFY'
  | 'PENDING_REVIEW';

export interface ComplianceFindingItem {
  id: string;
  clause_id: string;
  clause_number: string;
  clause_title: string;
  official_text: string;
  status: ComplianceFindingStatus;
  original_status: string;
  confidence: number;
  evaluation_notes: string;
  gap_description?: string | null;
  remediation_recommendation?: string | null;
  severity: 'CRITICAL' | 'MAJOR' | 'MINOR' | 'INFO';
  is_accepted: boolean;
  converted_to_risk_id?: string | null;
  converted_to_deviation_id?: string | null;
  evidence: ComplianceEvidenceItem[];
}

export interface ComplianceAssessmentData {
  id: string;
  status: string;
  completeness_score: number;
  applied_standards: string[];
  coverage_summary: {
    total_clauses: number;
    total_applicable: number;
    fully_addressed: number;
    partially_addressed: number;
    not_addressed: number;
    not_applicable: number;
    unable_to_verify: number;
    pending_review: number;
    critical_gaps: number;
    major_gaps: number;
    completeness_score: number;
  };
  executive_summary?: string | null;
  gap_summary?: string | null;
  recommendations?: string[] | null;
  assessed_at?: string | null;
  findings: ComplianceFindingItem[];
}

export interface RiskMitigationItem {
  id: string;
  action_title: string;
  description: string;
  mitigation_type: 'PREVENTIVE' | 'DETECTIVE' | 'CORRECTIVE';
  status: 'OPEN' | 'IN_PROGRESS' | 'COMPLETED' | 'VERIFIED_EFFECTIVE';
  verification_notes?: string | null;
  verified_at?: string | null;
}

export interface RiskMethodologyRecommendationResult {
  recommended_methodology: RiskMethodology;
  secondary_methodologies: RiskMethodology[];
  rationale: string;
  risk_factors?: Record<string, string>;
}
