# GENQUANTAA CSV Copilot — Organizational AI Policy Gap Analysis
## Report 4: Policy Control Mapping & Governance Compliance Assessment

- **Audit Date:** October 26, 2026
- **Auditor Roles:** AI Governance Specialist, GxP/CSV Validation Specialist, Principal Software Architect
- **Policy Reference:** `Genquantaa_Organizational_AI_Master_Policy.docx` (Version 0.9 Draft for Executive, Legal, Security, and Quality Review)
- **Document Availability Notice:** The physical `.docx` policy file is **not present** in the repository workspace. The assessment is conducted against the specific policy requirements, control areas, and lifecycle gates specified for Workstream E.
- **Regulatory Framework References:** EU AI Act (Regulation 2024/1689), ISO/IEC 42001:2023, ISO/IEC 27001:2022, NIST AI RMF 1.0, FDA 21 CFR Part 11, EU Annex 11, GAMP 5 Second Edition.

---

## 1. Governance Status & Scope Clarification

> [!IMPORTANT]
> **Draft Status Advisory (Policy Version 0.9)**:
> The Organizational AI Master Policy is an unapproved internal draft currently undergoing executive review. It cannot be cited as an established compliance baseline. 
> Furthermore, **the existence of policy requirements in documentation does not constitute evidence of compliance**. Regulated GxP and AI governance compliance requires verified software controls combined with approved standard operating procedures (SOPs), qualified training records, and validated operational evidence.

---

## 2. Policy Control Assessment Matrix (Workstream E1 – E10)

### Classification Categories:
1. **Implemented in Software**: Working automated control verified in source code and tests.
2. **Supported Partially by Software**: Relevant database fields, UI elements, or scaffolding exist, but automated enforcement or validation is incomplete.
3. **Dependent on Organizational Process**: Governance requirement that cannot be solved by code alone (requires executive appointments, SOPs, legal reviews, training records).
4. **Missing**: Required software or operational control is completely absent.
5. **Not Verifiable with Available Evidence**: Insufficient repository evidence to confirm implementation.

---

### E1. Governance and Accountability

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Named System & Model Owners** | Process + Software | **Supported Partially by Software** | [app/models/project.py:L67](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L67) `system_owner_name`, `created_by_id` | Field is an unindexed string. No model owner table, AI governance committee charter, or formal owner sign-off exists. | Executive Management / System Owner | Bind `system_owner` to authenticated user account with formal role responsibilities in Project model. |
| **Intended-Use Statements** | Process + Software | **Supported Partially by Software** | [app/models/project.py:L63-L64](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L63-L64) `intended_use`, `business_process` | Captured as free-form text on project intake. No boundary enforcement, automated scope validation, or restricted-use checks. | System Owner / Validation Lead | Implement structured intended-use questionnaire with mandatory approval sign-off. |
| **AI System & Model Inventory** | Process + Software | **Missing** | None | No system inventory table, model catalog, or AI registry exists across projects. | Chief AI Officer / Head of Quality | Create dedicated `ai_systems` inventory model tracking version, provider, risk tier, and intended use. |
| **Internal Risk Tiering** | Process + Software | **Supported Partially by Software** | [app/models/project.py:L42-L47](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L42-L47) `gxp_relevance` options | Classifies GxP criticality (`gxp_critical`, etc.), but does **not classify AI model risk** (e.g. EU AI Act High-Risk vs Minimal Risk, NIST AI RMF tiers). | Quality Assurance / Legal | Extend configuration to record formal AI risk classification (EU AI Act Annex III / Article 6). |
| **Residual-Risk Ownership** | Process | **Dependent on Organizational Process** | [app/models/project.py:L77](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L77) `gxp_rationale` | No formal executive acceptance record or residual risk approval workflow exists in code. | Executive Management / Quality Head | Establish SOP for residual risk acceptance with electronic signature gate. |
| **Independent Challenge & Review** | Process | **Dependent on Organizational Process** | [app/models/user.py:L27](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/user.py#L27) `auditor` role | Auditor role exists, but no organizational review board procedures or independent challenge records exist in repo. | Head of Quality / Internal Audit | Define independent validation review SOP prior to commercial deployment. |

---

### E2. Lifecycle Control Gates (G0 – G6)

The draft policy defines seven sequential control gates. The table below evaluates software support versus organizational process dependencies:

| Gate | Gate Name & Scope | Verified Status | Software Support Evidence | Missing Operational Evidence | Remediation Action |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **G0** | **Intake & Feasibility Gate** | **Supported Partially by Software** | `ProjectCreate` schema collects system name, intended use, and GxP rationale. | No business case review, preliminary risk assessment approval, or intake sign-off record. | Implement G0 formal review gate with QA and Legal approval flags. |
| **G1** | **Design & Architecture Gate** | **Supported Partially by Software** | `ProjectConfiguration` schema contains placeholder for methodology and model overrides. | No architectural review board (ARB) approval, model selection rationale, or threat model sign-off recorded. | Document formal ARB review and sign-off on threat model. |
| **G2** | **Build & Configuration Gate** | **Supported Partially by Software** | `AgentRun` captures prompt version (`requirements_analyst_v1`, `1.0.0`) and model identifier. | No static code analysis gates, secret scanning records, or container build verification in CI. | Integrate SonarQube/Bandit and secret scanning into build pipeline. |
| **G3** | **Verify & Validate Gate** | **Supported Partially by Software** | 40 unit/API tests passing in pytest (66.00% backend coverage). | Zero tests for workers; zero model evaluation datasets; zero boundary/adversarial AI testing. | Create curated GxP test fixtures and evaluate AI factuality metrics. |
| **G4** | **Release & Authorization Gate** | **Missing** | `QualityFinding` model exists in `quality.py`. | **No release blocker engine exists**; no formal QA release sign-off or electronic signature ceremony. | Implement deterministic release gate verifying zero open critical deviations. |
| **G5** | **Operate & Monitor Gate** | **Supported Partially by Software** | `WorkflowJob` and `AgentRun` log token usage and latency. | No model drift monitoring, user override tracking, or periodic review alerts. | Build automated model drift dashboard and override tracking. |
| **G6** | **Retire & Decommission Gate** | **Supported Partially by Software** | `Project.status = "archived"`. | No data retention enforcement, model decommissioning procedure, or cryptographic key revocation. | Establish formal system retirement SOP under 21 CFR § 11.10(c). |

---

### E3. Data Governance, Privacy, and Intellectual Property

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Data Classification** | Process + Software | **Supported Partially by Software** | [app/models/project.py:L82](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L82) `data_classification: Mapped[str]` | String field exists on project. No automated handling rules or DLP checks based on classification. | Data Protection Officer (DPO) | Implement field-level validation and restrict cloud LLM transmission for confidential data. |
| **Data Minimization & Token Guards** | Software | **IMPLEMENTED AND VERIFIED** | [app/workers/requirements_extractor.py:L84](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L84) `document_text[:40000]` | Hard token guard truncates text to 40,000 characters before sending to LLM. | AI Engineer | Implement intelligent chunking rather than hard truncation to avoid losing critical requirements. |
| **Retention and Deletion** | Process + Software | **Missing** | None | No retention schedules, automated archiving, or secure disposal routines exist in code. | Legal / System Owner | Implement retention policy automation based on regulatory schedules. |
| **Provider Training-Use Opt-Out** | Contract + Software | **Dependent on Organizational Process** | [app/agents/framework/llm.py:L164-L173](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L164-L173) | Code uses standard commercial OpenAI API endpoint (which does not train on API data by policy), but **no enterprise Zero Data Retention (ZDR) agreement is recorded in repo**. | Legal / Chief Information Security Officer (CISO) | Execute and archive formal enterprise BAA / Zero Data Retention agreements with LLM vendors. |
| **Prompt & Retrieval Index Protection** | Software | **PARTIALLY IMPLEMENTED** | [app/services/storage.py:L138-L143](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L138-L143) UUID storage keys | Storage keys are unguessable UUIDs. However, **prompts and full document text are logged in plaintext** in `agent_runs` and database tables without encryption. | Security Engineer | Implement column-level encryption for prompt manifests and sensitive document text. |

---

### E4. Model Engineering and Evaluation

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Predefined Acceptance Criteria** | Process + Software | **Missing** | None | No quantitative benchmarks (precision, recall, hallucination rate thresholds) exist in repo. | AI Lead / CSV Specialist | Define formal acceptance thresholds (e.g., >=95% extraction recall, 0% hallucinated citations). |
| **Representative & Boundary Testing** | Software + Process | **Missing** | None | Unit tests only test deterministic mock strings (`"The system shall authenticate users"`). No real 500-page URS documents tested. | AI Test Engineer | Assemble a standardized benchmark suite of 20 representative life sciences validation documents. |
| **Groundedness & Factuality Checks** | Software | **PARTIALLY IMPLEMENTED** | [app/workers/requirements_extractor.py:L56-L60](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L56-L60) Prompt instructions | System prompt strictly forbids hallucination. However, **no post-generation verification checks whether extracted text exists in source**. | AI Engineer | Implement deterministic citation verification checking that `source_excerpt` exists verbatim in document. |
| **Prompt & Model Versioning** | Software | **IMPLEMENTED AND VERIFIED** | [app/workers/requirements_extractor.py:L22-L23](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L22-L23), [app/models/job.py:L92-L97](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/job.py#L92-L97) | `EXTRACTION_PROMPT_ID = "requirements_analyst_v1"`, `EXTRACTION_PROMPT_VERSION = "1.0.0"`. Logged in `AgentRun`. | AI Engineer | Maintain formal prompt changelog and regression test suite across prompt version upgrades. |

---

### E5. Security and Resilience

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Authentication & Least Privilege** | Software | **PARTIALLY IMPLEMENTED** | JWT tokens, bcrypt, `require_roles`, `require_project_access` | Project update bypass (`_require_project_write_access`), global leakage on `/api/v1/jobs` and `/api/v1/audit`. | Security Engineer | Patch authorization helpers to enforce strict project boundaries across all endpoints. |
| **Secrets Management** | Software + Process | **FAILING** | [app/core/config.py:L24](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L24) Default secret keys | Hardcoded dev secrets present in code and `.env`. No KMS, HashiCorp Vault, or AWS Secrets Manager integration. | DevOps / Security Engineer | Enforce runtime startup failure if `APP_SECRET_KEY` matches default dev value in non-dev environments. |
| **Prompt Injection Defense** | Software | **PARTIALLY IMPLEMENTED** | [app/workers/requirements_extractor.py:L107-L109](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L107-L109) Clear delimiters | Document text is clearly demarcated with `--- DOCUMENT TEXT ---`. However, no adversarial input filtering or jailbreak detection is implemented. | AI Security Engineer | Implement input sanitization and delimiter escaping on document text before prompt interpolation. |
| **Offline Fallback Resilience** | Software | **IMPLEMENTED AND VERIFIED** | [app/agents/framework/llm.py:L56-L162](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L56-L162) `MockLLMProvider` | Application starts and executes extraction offline without cloud credentials or internet connectivity. | Lead Architect | Maintain offline deterministic engine for air-gapped GxP environments. |

---

### E6. Human Oversight and Regulated Control

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Human Review of AI Decisions** | Software + Process | **IMPLEMENTED AND VERIFIED** | [app/models/requirement.py:L79-L84](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L79-L84) `status='draft'`, `reviewed_by_id`, `review_notes` | AI outputs are strictly candidate drafts. Status cannot transition to `accepted` without explicit human action. | CSV Validation Lead | Maintain strict policy prohibiting automated acceptance of AI-generated drafts. |
| **Reviewer Authority to Reject / Stop** | Software | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/requirements.py:L204-L213](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L204-L213) `POST /reject` | Reject button transitions requirement to `rejected` and records mandatory justification in audit log. | CSV Validation Lead | Enforce mandatory justification field on reject requests at the schema level. |
| **Separation of Author & Approver** | Software + Process | **FAILING** | [app/api/v1/endpoints/requirements.py:L269-L297](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L269-L297) `_set_status` | **No author-approver check exists.** A `csv_engineer` can create a requirement and immediately accept it themselves. | Head of Quality / Security Lead | Modify `_set_status` to require `qa_reviewer` role and forbid user from approving items they created. |
| **21 CFR Part 11 Electronic Signatures** | Software | **FAILING** | None (Simple REST POST endpoint) | No password re-prompt ceremony, no cryptographic manifestation of signer name, timestamp, and meaning. | GxP Compliance Specialist | Implement formal e-signature modal requiring password re-entry and meaning selection. |

---

### E7. AI-Assisted Software Engineering Controls

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Human Peer Review of Code** | Process | **Supported Partially by Software** | Untracked Git workspace (`master`, `No commits yet`) | No pull request history, branch protection rules, or signed commits exist in the repository. | Lead Software Architect | Enforce Git branch protection, mandatory PR peer review, and signed commits. |
| **Automated Testing & Static Analysis** | Software | **PARTIALLY IMPLEMENTED** | Pytest test suite (40 tests passing, 66.00% coverage); frontend Vite/tsc clean build. | Flake8, Ruff, Bandit, and SonarQube are not configured or installed in the virtual environment. | QA Automation Lead | Add automated linting (`ruff`), static security analysis (`bandit`), and type checking to CI. |
| **Dependency Vulnerability Scanning** | Software + Process | **Supported Partially by Software** | `npm audit` executed (found 3 moderate vulnerabilities in `postcss-selector-parser`). | No automated GitHub Dependabot, Snyk, or `pip-audit` workflow configured in repository. | DevOps Engineer | Integrate `pip-audit` and `npm audit` into automated commit/PR pipelines. |

---

### E8. GxP and CSV Assurance Controls

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Append-Only Audit Trail (21 CFR § 11.10(e))** | Software | **IMPLEMENTED AND VERIFIED** | [app/models/audit.py:L17-L48](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/audit.py#L17-L48) `AuditEvent` | Table has no update or delete endpoints. Automatically logs timestamp (UTC), actor, event type, diff, IP. | System Administrator | Implement database-level `REVOKE UPDATE, DELETE` permissions on `audit_events` table in PostgreSQL. |
| **Artifact Immutability & Version Snapshots** | Software | **IMPLEMENTED AND VERIFIED** | [app/models/requirement.py:L96-L114](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L96-L114) `RequirementVersion` | Every edit or review status change increments `current_version` and saves immutable snapshot. | CSV Specialist | Extend version snapshot pattern to Risk, TestCase, and Protocol Execution models. |
| **Original Evidence & Record Integrity** | Software | **IMPLEMENTED AND VERIFIED** | [app/models/document.py:L59](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/document.py#L59) `sha256_hash`, [app/services/storage.py:L138-L143](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L138-L143) | Original documents preserved with SHA-256 digests; storage keys are immutable UUID paths. | Validation Lead | Maintain cryptographic integrity verification upon document download. |
| **Requirements Traceability Matrix (RTM)** | Software | **SCAFFOLDED / PLACEHOLDER** | [frontend/src/pages/Traceability/TraceabilityMatrix.tsx:L122-L131](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Traceability/TraceabilityMatrix.tsx#L122-L131) | TraceLink model exists, but **UI renders hardcoded synthetic IDs** (`RSK-001`, `OQ-001`) without backend API data. | CSV Validation Lead | Connect UI to real `TraceLink` backend endpoints and eliminate synthetic placeholder strings. |

---

### E9. Monitoring, Incidents, and Changes

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Cost & Token Expenditure Tracking** | Software | **IMPLEMENTED AND VERIFIED** | [app/models/job.py:L108-L110](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/job.py#L108-L110) `input_tokens`, `output_tokens`, `estimated_cost_usd` | Accurately recorded per AI execution in `agent_runs`. | Financial Controller / CISO | Implement project-level token expenditure budget caps and alerting. |
| **Model Drift & Output Quality Monitoring** | Software + Process | **Missing** | None | No tracking of user rejection rates, prompt drift, or extraction accuracy over time. | AI Quality Lead | Build automated quality metrics tracking ratio of accepted vs rejected requirements per model. |
| **AI Incident & Hallucination Logging** | Process + Software | **Supported Partially by Software** | [app/models/audit.py:L31](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/audit.py#L31) `event_type` | System can record custom events, but no specific `incident.ai_hallucination` schema or CAPA routing exists. | Quality Assurance | Define formal AI Incident Reporting procedure linked to Deviation/CAPA workflow. |

---

### E10. Audit, Training, and Enforcement

| Policy Requirement | Control Category | Verified Status | Existing Implementation Evidence | Missing Evidence & Gaps | Responsible Role | Recommended Remediation |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Inspection-Ready Audit Trail Export** | Software | **SCAFFOLDED / PLACEHOLDER** | [frontend/src/pages/Export/ExportPackage.tsx:L36-L42](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Export/ExportPackage.tsx#L36-L42) | UI contains "Electronic Audit Trail Export", but clicking download triggers a `setTimeout` alert popup. | Validation Lead | Implement real CSV and JSON export endpoints for `audit_events` with SHA-256 package manifest. |
| **Personnel Training Records (21 CFR § 11.10(i))** | Process | **Dependent on Organizational Process** | None | Regulated GxP requires verified user training records prior to granting system access. | HR / Quality Training Lead | Maintain LMS training matrices confirming user qualification on CSV Copilot SOPs. |
| **Periodic Policy & System Review** | Process | **Dependent on Organizational Process** | None | Annual periodic review of validation status and AI risk assessments required under GAMP 5. | System Owner / Head of Quality | Establish calendarized periodic review schedule for AI system models and prompts. |
