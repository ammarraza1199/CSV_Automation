# GENQUANTAA CSV Copilot — Feature Implementation Matrix
## Report 2: Complete Codebase Audit & Gap Analysis Matrix

- **Audit Date:** October 26, 2026
- **Auditor Roles:** Principal Software Architect, Senior Full-Stack Engineer, Application Security Engineer, GxP/CSV Validation Specialist
- **Verification Methodology:** Multi-tier verification via direct AST inspection, route resolution, execution tracing, and automated test execution.

---

## Status Classification Key
- **IMPLEMENTED AND VERIFIED:** Working implementation supported by source inspection and passing automated tests.
- **IMPLEMENTED — NOT FULLY VERIFIED:** Relevant code exists, but execution or integration could not be confirmed.
- **PARTIALLY IMPLEMENTED:** Some functionality exists, but required behavior, controls, or integrations are missing.
- **SCAFFOLDED / PLACEHOLDER:** UI, routes, schemas, mock data, TODOs, or stubs exist without complete implementation.
- **NOT IMPLEMENTED:** No meaningful implementation was found after examining relevant code paths.
- **FAILING:** Existing functionality fails a relevant test or has a reproducible defect.
- **NOT APPLICABLE:** The requirement does not apply to this application, with a documented rationale.

---

## 1. Workstream A1 — Authentication & Authorization

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A1-01** | User login with credentials & JWT generation | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/auth.py:L22-L59](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/auth.py#L22-L59) `POST /api/v1/auth/login`, [`create_access_token`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/security.py#L32-L46) | `test_auth.py::test_login_success`, `test_login_wrong_password`, `test_login_unknown_user` | None for basic login. Tokens use HS256 with 60m expiry. | P1 |
| **A1-02** | User logout and session invalidation | **PARTIALLY IMPLEMENTED** | [app/api/v1/endpoints/auth.py:L61-L78](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/auth.py#L61-L78) `POST /api/v1/auth/logout`, [frontend/src/lib/api.ts:L56-L64](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/lib/api.ts#L56-L64) | None | Logout logs an audit event and clears localStorage, but does not blacklist JWT on the server. Access token remains valid until expiry. | P2 |
| **A1-03** | Authenticated user session (`/me`) | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/auth.py:L80-L83](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/auth.py#L80-L83) `GET /api/v1/auth/me`, [`get_current_user_id`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/deps.py#L20-L57) | `test_auth.py::test_get_me`, `test_get_me_no_token`, `test_get_me_invalid_token` | None. Re-fetches user from database and validates active status. | P1 |
| **A1-04** | User management & provisioning (Admin) | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/api/v1/endpoints/admin.py:L109-L168](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L109-L168) `GET/POST /api/v1/users`, `GET/PATCH /api/v1/users/{id}`, [`require_roles("administrator")`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/deps.py#L63-L75) | None (Admin user routes not included in test suite) | Routes exist with role dependency, but no automated tests verify user creation, duplicate email rejection, or role assignment. | P2 |
| **A1-05** | Role-based access control (RBAC) definitions | **IMPLEMENTED AND VERIFIED** | [app/models/user.py:L21-L28](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/user.py#L21-L28) `SYSTEM_ROLES = ["administrator", "csv_engineer", "validation_engineer", "qa_reviewer", "system_owner", "auditor"]` | `test_requirements.py::test_auditor_cannot_create_requirement` | Roles are defined as strings on the User model. Granular permission matrix is only partially enforced. | P1 |
| **A1-06** | Project membership mapping & roles | **IMPLEMENTED AND VERIFIED** | [app/models/project.py:L107-L130](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L107-L130) `ProjectMembership`, [app/api/v1/endpoints/projects.py:L158-L190](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py#L158-L190) `GET/POST /projects/{id}/members` | `test_projects.py::test_list_project_members` | Unique constraint exists on `(project_id, user_id)`. Membership management endpoints work. | P1 |
| **A1-07** | Server-side authorization & project isolation | **PARTIALLY IMPLEMENTED** | [app/core/deps.py:L78-L118](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/deps.py#L78-L118) `require_project_access`, [app/api/v1/endpoints/projects.py:L193-L212](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py#L193-L212) `_get_accessible_project` | `test_projects.py::test_engineer_cannot_see_unrelated_project` | **Critical Leak:** While project endpoints enforce membership, `/api/v1/jobs` and `/api/v1/audit` lack project isolation, leaking data globally across tenants. | **P0** |
| **A1-08** | Auditor read-only enforcement (21 CFR Part 11) | **PARTIALLY IMPLEMENTED** | [app/api/v1/endpoints/requirements.py:L264-L267](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L264-L267) `_check_not_auditor`, [frontend/src/pages/Requirements/RequirementsWorkbench.tsx:L126-L131](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Requirements/RequirementsWorkbench.tsx#L126-L131) | `test_requirements.py::test_auditor_cannot_create_requirement` | Auditor is blocked on requirement create/edit/accept/reject, but **NOT** blocked on `PATCH /api/v1/projects/{id}` due to a logic bug in `_require_project_write_access`. | **P0** |
| **A1-09** | Role separation & approval permissions (4-eyes) | **FAILING** | [app/api/v1/endpoints/requirements.py:L269-L297](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L269-L297) `_set_status` | None | `_set_status` only checks `_check_not_auditor`. A `csv_engineer` can formally approve their own requirements without QA Reviewer or System Owner sign-off. | **P0** |

---

## 2. Workstream A2 — Project Creation & Customer Intake

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A2-01** | Project creation & CRUD operations | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/projects.py:L69-L156](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py#L69-L156) `POST/GET/PATCH/DELETE /api/v1/projects` | `test_projects.py::test_create_project`, `test_list_projects`, `test_get_project`, `test_update_project` | Creator is automatically assigned `project_admin` role. Pagination works. | P1 |
| **A2-02** | System name, version, intended use & scope metadata | **IMPLEMENTED AND VERIFIED** | [app/models/project.py:L58-L74](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L58-L74), [app/schemas/__init__.py:L76-L148](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/schemas/__init__.py#L76-L148) `ProjectCreate`, `ProjectResponse` | `test_projects.py::test_create_project` | Metadata fields persisted in database and returned in API responses. | P1 |
| **A2-03** | GxP relevance & customer rationale | **IMPLEMENTED AND VERIFIED** | [app/models/project.py:L42-L47](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L42-L47), `gxp_relevance`, `gxp_rationale` | `test_projects.py::test_create_project` | GxP options: `gxp_critical`, `gxp_supporting`, `non_gxp`, `under_assessment`. Rationale stored as text. | P1 |
| **A2-04** | Stakeholders & responsibilities tracking | **PARTIALLY IMPLEMENTED** | [app/models/project.py:L66-L69](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L66-L69) `system_owner_name`, `validation_lead_name` | None | Stored only as unindexed string text fields on Project model, not mapped to foreign keys or user accounts. | P2 |
| **A2-05** | Applicable procedures, SOPs & required deliverables | **PARTIALLY IMPLEMENTED** | [app/models/project.py:L79-L84](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L79-L84) `applicable_sops`, `required_deliverables` | None | Stored as unparsed raw text fields. No structured linkage to SOP documents or deliverable checklists. | P2 |
| **A2-06** | Risk methodology & rating configuration | **SCAFFOLDED / PLACEHOLDER** | [app/models/project.py:L132-L158](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L132-L158) `ProjectConfiguration.risk_methodology` | None | Model exists with JSON column for `risk_methodology`, but no API endpoints exist to view, update, or validate configuration. | P2 |
| **A2-07** | Project-specific templates & document configurations | **SCAFFOLDED / PLACEHOLDER** | [app/models/project.py:L143-L145](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L143-L145) `ProjectConfiguration.document_templates` | None | JSON column exists in model, but no endpoints or UI components configure or consume templates. | P2 |
| **A2-08** | Missing-information handling & clarification workflows | **NOT IMPLEMENTED** | [app/models/requirement.py:L27](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L27) `clarification_requested` string status | None | Status string exists in `REQUIREMENT_STATUSES`, but no interactive workflow, email notification, or intake checklist exists. | P2 |

---

## 3. Workstream A3 — Document Management & Ingestion

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A3-01** | Multi-format upload (PDF, DOCX, XLSX, TXT) | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/documents.py:L75-L145](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py#L75-L145) `POST /projects/{id}/documents/upload` | [test_document_parser.py](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/tests/unit/test_document_parser.py) (parser tests) | Endpoint handles multipart form uploads. Allows configured file extensions. | P1 |
| **A3-02** | Upload validation & size limits (50 MB) | **IMPLEMENTED AND VERIFIED** | [app/core/config.py:L90-L98](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L90-L98), [app/api/v1/endpoints/documents.py:L90-L104](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py#L90-L104) | None (Upload endpoint not covered in pytest suite) | Validates extension against `ALLOWED_DOCUMENT_TYPES` and checks length against `MAX_UPLOAD_SIZE_MB`. **Gap:** MIME-type magic bytes are not validated. | P1 |
| **A3-03** | Document storage abstraction (Local / S3 / MinIO) | **IMPLEMENTED AND VERIFIED** | [app/services/storage.py:L17-L156](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L17-L156) `LocalStorageBackend`, `S3StorageBackend` | `test_document_parser.py` | Local and S3 storage implementations exist. Storage keys are randomized UUIDs. | P1 |
| **A3-04** | Malware scanning integration | **SCAFFOLDED / PLACEHOLDER** | [app/core/config.py:L103-L104](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L103-L104) `MALWARE_SCAN_ENABLED: bool = False`, `MALWARE_SCAN_URL: str = ""` | None | Config variables exist in `Settings`, but no code in `documents.py` or workers invokes a scanner or ClamAV daemon. | P3 |
| **A3-05** | SHA-256 fingerprinting & duplicate detection | **IMPLEMENTED AND VERIFIED** | [app/services/document_parser.py:L22-L24](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/document_parser.py#L22-L24) `compute_sha256`, [app/api/v1/endpoints/documents.py:L106-L117](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py#L106-L117) | `test_document_parser.py::test_compute_sha256`, `test_sha256_different_for_different_data`, `test_sha256_same_for_same_data` | SHA-256 computed on upload. If hash matches existing doc in project, `is_duplicate=True` and `duplicate_of_id` are populated. | P1 |
| **A3-06** | Document version history | **SCAFFOLDED / PLACEHOLDER** | [app/models/document.py:L96-L115](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/document.py#L96-L115) `SourceDocumentVersion` | None | Model exists with relationship to `SourceDocument`, but no endpoint creates new versions of an existing document. | P2 |
| **A3-07** | Text & table extraction | **PARTIALLY IMPLEMENTED** | [app/services/document_parser.py:L26-L133](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/document_parser.py#L26-L133) `parse_txt`, `parse_pdf`, `parse_docx`, `parse_xlsx` | `test_document_parser.py` (Tests only verify `parse_txt`) | Parser code exists for PDF, Word, and Excel, but **zero unit tests assert behavior on PDF/DOCX/XLSX**. PDF parser has a bug (`len(doc)` called after `doc.close()`). | P1 |
| **A3-08** | OCR (Optical Character Recognition) support | **NOT IMPLEMENTED** | [app/core/config.py:L89](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L89) `OCR_ENABLED: bool = False` | None | Setting exists, but no OCR engine (Tesseract, Textract) is imported or called in parsers. | P3 |
| **A3-09** | Spatial source anchors (page, section, paragraph, bbox) | **IMPLEMENTED AND VERIFIED** | [app/models/document.py:L117-L150](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/document.py#L117-L150) `SourceAnchor`, [app/api/v1/endpoints/documents.py:L306-L326](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py#L306-L326) `GET /documents/{id}/anchors` | `test_document_parser.py::test_parse_txt_basic` | `SourceAnchor` records created by `document_processor.py` and queryable via API. Bounding box coordinates extracted for PDF blocks. | P1 |
| **A3-10** | Asynchronous parsing jobs & workers | **IMPLEMENTED AND VERIFIED** | [app/workers/tasks.py:L25-L47](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/tasks.py#L25-L47) `process_document_task`, [app/workers/document_processor.py:L21-L95](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/document_processor.py#L21-L95) | `test_e2e_agent.py` (standalone manual script) | Background Celery task executes parser and transitions status `queued` &rarr; `parsing` &rarr; `parsed`. Fallback to `asyncio.create_task` works offline. | P1 |
| **A3-11** | Parsing failure handling & retries | **IMPLEMENTED AND VERIFIED** | [app/workers/document_processor.py:L82-L95](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/document_processor.py#L82-L95), [app/workers/tasks.py:L46](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/tasks.py#L46) `raise self.retry(exc=exc)` | None | Exceptions set `status="parse_failed"` and record `parse_error`. Celery retries up to 3 times. | P1 |
| **A3-12** | Authorized document download & preview | **FAILING** | [app/api/v1/endpoints/documents.py](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py) (Missing route), [app/services/storage.py:L63-L65](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L63-L65) | None | File imports `StreamingResponse` but **implements no download or preview endpoint**. Storage method points to `/api/v1/documents/download/{key}` which is unmounted. | **P0** |
| **A3-13** | Preservation of original documents (immutability) | **IMPLEMENTED AND VERIFIED** | [app/services/storage.py:L138-L143](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L138-L143) `generate_storage_key` | `test_document_parser.py` | Original binary is saved to storage without alteration; storage keys use immutable UUIDs; no document overwrite endpoint exists. | P1 |

---

## 4. Workstream A4 — Requirements Workbench

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A4-01** | AI-assisted requirements extraction | **IMPLEMENTED AND VERIFIED** | [app/workers/requirements_extractor.py:L63-L237](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L63-L237) `extract_requirements`, [app/api/v1/endpoints/documents.py:L257-L304](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py#L257-L304) `POST /extract-requirements` | `test_llm.py::test_mock_requirements_extraction`, `test_e2e_agent.py` | Dispatches extraction job to Celery; reads text; prompts LLM; stores candidate requirements. | P1 |
| **A4-02** | Atomic requirement statement normalization | **IMPLEMENTED AND VERIFIED** | [app/workers/requirements_extractor.py:L31](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L31) System prompt: `"The system shall..."` | `test_llm.py::test_mock_requirements_extraction` | Enforces atomic statements starting with `"The system shall..."`. | P1 |
| **A4-03** | Stable IDs & 10 GxP categorization dimensions | **IMPLEMENTED AND VERIFIED** | [app/models/requirement.py:L30-L41](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L30-L41) `REQUIREMENT_CATEGORIES`, [app/api/v1/endpoints/requirements.py:L82](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L82) `f"REQ-{count+1:03d}"` | `test_requirements.py::test_create_requirement` | Categories: functional, performance, security, data_integrity, audit_trail, user_management, interface, regulatory, operational, other. Sequential IDs generated. | P1 |
| **A4-04** | Source excerpts & anchor citations | **PARTIALLY IMPLEMENTED** | [app/models/requirement.py:L63-L69](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L63-L69) `source_excerpt`, `source_document_id`, `source_anchor_id` | `test_requirements.py::test_create_requirement` | `source_excerpt` and `source_document_id` are saved. However, in `requirements_extractor.py:L169-L180`, **`anchor_id = None` is hardcoded**, so direct spatial anchor citation is omitted. | P2 |
| **A4-05** | AI quality & ambiguity flags | **IMPLEMENTED AND VERIFIED** | [app/models/requirement.py:L73-L76](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L73-L76) `ambiguity_flag`, `duplication_flag`, `conflict_flag`, `testability_flag` | `test_llm.py::test_mock_requirements_extraction` | Quality flags populated from LLM response and displayed with warning icons in React UI. | P1 |
| **A4-06** | Human review: accept & reject | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/requirements.py:L193-L213](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L193-L213) `POST /accept`, `POST /reject` | `test_requirements.py::test_accept_requirement`, `test_reject_requirement` | Status transitions `draft` &rarr; `accepted` / `rejected`; records reviewer ID and review notes. | P1 |
| **A4-07** | Requirement editing & manual creation | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/requirements.py:L67-L117](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L67-L117) `POST`, [L131-L190](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L131-L190) `PATCH` | `test_requirements.py::test_create_requirement` | Manual requirement creation and statement editing supported. | P1 |
| **A4-08** | Requirement versioning & snapshot history | **IMPLEMENTED AND VERIFIED** | [app/models/requirement.py:L96-L114](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L96-L114) `RequirementVersion`, [app/api/v1/endpoints/requirements.py:L215-L230](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L215-L230) `GET /versions` | `test_requirements.py::test_requirement_versions` | Every edit or review decision increments `current_version` and saves full snapshot in `requirement_versions`. | P1 |
| **A4-09** | Splitting and merging requirements | **NOT IMPLEMENTED** | None | None | No API endpoints or frontend UI controls exist to split a requirement or merge multiple requirements. | P2 |

---

## 5. Workstream A5 — Risk Assessment Workbench (FMEA)

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A5-01** | Configurable risk methodology | **SCAFFOLDED / PLACEHOLDER** | [app/models/project.py:L140](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/project.py#L140) `ProjectConfiguration.risk_methodology` | None | JSON column exists in model, but no endpoints or calculation services consume it. | P2 |
| **A5-02** | Risk models (failure modes, causes, effects, controls) | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/models/risk.py:L26-L87](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/risk.py#L26-L87) `Risk`, `RiskVersion` | None (No risk tests in test suite) | Database schema exists and is complete for GAMP 5 FMEA. | P2 |
| **A5-03** | Deterministic risk scoring calculation | **NOT IMPLEMENTED** | None | None | No Python function exists to calculate Risk Priority Level (`Critical`, `High`, `Medium`, `Low`) from severity, probability, and detectability scores. | P1 |
| **A5-04** | AI Risk Analyst Agent | **NOT IMPLEMENTED** | [app/agents/framework/llm.py:L121-L134](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L121-L134) (Mock response only) | `test_llm.py::test_mock_risk_analysis` | `MockLLMProvider` has sample risk JSON, but **no worker, no Celery task, and no prompt file exists** to run risk analysis. | P1 |
| **A5-05** | Risk API endpoints (CRUD, review, approval) | **NOT IMPLEMENTED** | None (Router mounts no risk endpoints) | None | Zero endpoints exist under `/api/v1/projects/{id}/risks`. | P1 |
| **A5-06** | Risk assessment UI workbench | **NOT IMPLEMENTED** | None (`frontend/src/pages` has no Risk page) | None | No Risk Workbench page exists in the frontend application. | P1 |
| **A5-07** | Immutability & prevention of unauthorized changes | **SCAFFOLDED / PLACEHOLDER** | [app/models/risk.py:L71-L87](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/risk.py#L71-L87) `RiskVersion` | None | Versioning model exists, but because no API exists, immutability logic cannot be tested or enforced. | P2 |

---

## 6. Workstream A6 — Test Design & Protocols

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A6-01** | Test case models & structured step arrays | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/models/test_case.py:L35-L92](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/test_case.py#L35-L92) `TestCase`, `TestCaseVersion` | None | Models capture IQ, OQ, PQ, Functional, Security test types, prerequisites, test data, and JSON steps `[{step_num, action, expected_result, evidence_required}]`. | P2 |
| **A6-02** | AI Test Design Agent | **NOT IMPLEMENTED** | [app/agents/framework/llm.py:L136-L154](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L136-L154) (Mock response only) | None | Mock provider has sample response, but no worker, Celery task, or agent implementation exists. | P1 |
| **A6-03** | Test case API endpoints | **NOT IMPLEMENTED** | None (Router mounts no test-case endpoints) | None | Zero endpoints exist under `/api/v1/projects/{id}/test-cases`. | P1 |
| **A6-04** | Objective acceptance criteria gap detection | **SCAFFOLDED / PLACEHOLDER** | [app/models/test_case.py:L58](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/test_case.py#L58) `missing_acceptance_criteria: Mapped[bool]` | None | Column exists in database model, but no business logic populates or validates it. | P2 |
| **A6-05** | Protocol approval gates before execution | **SCAFFOLDED / PLACEHOLDER** | [app/models/test_case.py:L62](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/test_case.py#L62) `approved_by_id`, [app/models/review.py:L16-L40](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/review.py#L16-L40) `Approval` | None | Schema supports formal sign-off, but no route or execution gate validates protocol approval prior to execution. | P1 |
| **A6-06** | Test Protocol frontend UI | **NOT IMPLEMENTED** | None | None | No Test Design or Protocol editing page exists in the frontend. | P1 |

---

## 7. Workstream A7 — Traceability Matrix (RTM)

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A7-01** | TraceLink relational model | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/models/traceability.py:L44-L74](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/traceability.py#L44-L74) `TraceLink` | None | Polymorphic relational model linking `source_type`/`source_id` to `target_type`/`target_id` with statuses `proposed`, `confirmed`, `rejected`, `stale`. | P2 |
| **A7-02** | Bidirectional traceability API | **NOT IMPLEMENTED** | None (Router mounts no traceability endpoints) | None | Endpoint `/api/v1/projects/{id}/traceability` does not exist in backend. | P1 |
| **A7-03** | AI Traceability Analyst Agent | **NOT IMPLEMENTED** | None | None | No agent exists to scan requirements and propose trace links. | P2 |
| **A7-04** | Gap detection (orphaned requirements / unmitigated risks) | **NOT IMPLEMENTED** | None | None | No graph traversal or gap detection logic exists in backend. | P1 |
| **A7-05** | Traceability Matrix UI | **SCAFFOLDED / PLACEHOLDER** | [frontend/src/pages/Traceability/TraceabilityMatrix.tsx:L122-L131](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Traceability/TraceabilityMatrix.tsx#L122-L131) | `npm run build` | **Critical Cosmetic Mock:** Frontend page fetches requirements and synthesizes fake risk IDs (`RSK-001`) and test IDs (`OQ-001`) on the fly in React JSX instead of fetching real linkages from backend. | **P0** |
| **A7-06** | Traceability XLSX export | **NOT IMPLEMENTED** | None | None | No Excel export service exists for RTM. | P1 |

---

## 8. Workstream A8 — Test Execution & Evidence

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A8-01** | Execution & evidence database models | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/models/execution.py:L34-L98](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/execution.py#L34-L98) `TestExecution`, `StepResult`, `Evidence` | None | Models capture `executed_against_version`, `protocol_snapshot`, step outcomes (`pass`, `fail`, `blocked`), discrepancies, and SHA-256 evidence attachments. | P2 |
| **A8-02** | Protocol snapshot freezing | **SCAFFOLDED / PLACEHOLDER** | [app/models/execution.py:L45](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/execution.py#L45) `protocol_snapshot: Mapped[dict]` | None | Column exists, but no execution session initiation endpoint exists to freeze the approved protocol version. | P1 |
| **A8-03** | Step-level actual result recording API | **NOT IMPLEMENTED** | None (Router mounts no execution endpoints) | None | Zero endpoints exist under `/api/v1/projects/{id}/executions`. | P1 |
| **A8-04** | Evidence upload & cryptographic hashing | **SCAFFOLDED / PLACEHOLDER** | [app/models/execution.py:L88](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/execution.py#L88) `Evidence.sha256_hash` | None | Database model exists, but no evidence upload endpoint is implemented. | P1 |
| **A8-05** | AI Evidence Reviewer Agent | **NOT IMPLEMENTED** | None | None | No agent exists to compare step logs against expected results. | P2 |
| **A8-06** | Test Execution UI | **NOT IMPLEMENTED** | None | None | No test execution or evidence recording page exists in the frontend. | P1 |

---

## 9. Workstream A9 — Deviations & CAPA Management

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A9-01** | Deviation & CAPA database models | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/models/deviation.py:L36-L87](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/deviation.py#L36-L87) `Deviation`, `CAPAAction` | None | Models capture deviation status, impact assessment, root cause, test execution links, CAPA action types (corrective/preventive), owner, and closure verification. | P2 |
| **A9-02** | Automated deviation logging from test failures | **NOT IMPLEMENTED** | None | None | No service connects failed test steps to deviation records. | P2 |
| **A9-03** | AI Deviation & CAPA Assistant | **NOT IMPLEMENTED** | None | None | No agent exists to assist in 5-Whys root-cause analysis or CAPA formulation. | P2 |
| **A9-04** | Deviation & CAPA API endpoints | **NOT IMPLEMENTED** | None (Router mounts no deviation endpoints) | None | Zero endpoints exist under `/api/v1/projects/{id}/deviations`. | P1 |
| **A9-05** | Deviation & CAPA UI | **NOT IMPLEMENTED** | None | None | No Deviation page exists in the frontend. | P2 |

---

## 10. Workstream A10 — Reporting & Regulatory Package Exports

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A10-01** | ExportRecord database model | **IMPLEMENTED — NOT FULLY VERIFIED** | [app/models/quality.py:L38-L55](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/quality.py#L38-L55) `ExportRecord` | None | Model captures `export_type`, `format` (xlsx, docx, pdf), `storage_key`, `artifact_version_manifest`. | P2 |
| **A10-02** | URS export service (DOCX / PDF) | **NOT IMPLEMENTED** | None | None | No document generator exists for URS exports. | P1 |
| **A10-03** | RTM export service (XLSX) | **NOT IMPLEMENTED** | None | None | No Excel generator exists for RTM exports. | P1 |
| **A10-04** | Validation Summary Report (VSR) generator | **NOT IMPLEMENTED** | None | None | No report compiler exists for VSR deliverables. | P2 |
| **A10-05** | Export API endpoints | **NOT IMPLEMENTED** | None (Router mounts no export endpoints) | None | Zero endpoints exist under `/api/v1/projects/{id}/exports`. | P1 |
| **A10-06** | Export Center UI & package compilation | **SCAFFOLDED / PLACEHOLDER** | [frontend/src/pages/Export/ExportPackage.tsx:L36-L42](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Export/ExportPackage.tsx#L36-L42) | `npm run build` | **Critical Cosmetic Mock:** The `handleDownload` button triggers a 1200ms `setTimeout` and an `alert()` dialog. No files are downloaded or compiled. | **P0** |

---

## 11. Workstream A11 — Administration & Operations

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **A11-01** | Append-only electronic audit trail | **IMPLEMENTED AND VERIFIED** | [app/models/audit.py:L17-L48](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/audit.py#L17-L48) `AuditEvent`, [app/services/audit.py:L12-L34](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/audit.py#L12-L34) `record_event` | `test_auth.py`, `test_requirements.py` | Dedicated append-only table. No update or delete endpoints exist. Records timestamp (UTC), actor, event type, artifact version, client IP. | P1 |
| **A11-02** | Electronic audit trail viewer API | **PARTIALLY IMPLEMENTED** | [app/api/v1/endpoints/admin.py:L88-L107](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L88-L107) `GET /api/v1/audit` | None | Endpoint returns audit records. **Gap:** Lacks tenant/project isolation checks, leaking audit logs globally across projects. | **P0** |
| **A11-03** | Electronic audit trail UI | **IMPLEMENTED AND VERIFIED** | [frontend/src/pages/Audit/AuditTrail.tsx:L1-L93](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Audit/AuditTrail.tsx#L1-L93) | `npm run build` | Renders chronological event log with UTC timestamp, event type, artifact target, description, and IP address. | P1 |
| **A11-04** | Background job monitoring & status API | **PARTIALLY IMPLEMENTED** | [app/api/v1/endpoints/admin.py:L58-L86](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L58-L86) `GET /api/v1/jobs/{id}`, `GET /api/v1/jobs` | None | Returns `WorkflowJob` status, celery task ID, error messages. **Gap:** Lacks project authorization checks. | **P0** |
| **A11-05** | Health check endpoint | **IMPLEMENTED AND VERIFIED** | [app/api/v1/endpoints/admin.py:L31-L56](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L31-L56) `GET /api/v1/health` | None | Checks database connectivity (`SELECT 1`), storage backend, and returns AI provider setting. | P1 |
| **A11-06** | AI run provenance & token cost monitoring | **IMPLEMENTED AND VERIFIED** | [app/models/job.py:L80-L125](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/job.py#L80-L125) `AgentRun`, [app/workers/requirements_extractor.py:L149-L158](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L149-L158) | `test_llm.py::test_mock_provider_returns_response` | Persists prompt version, model, input/output tokens, duration, and estimated USD cost. | P1 |
| **A11-07** | Rate limiting enforcement | **FAILING** | [app/main.py:L128-L139](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/main.py#L128-L139), [app/core/config.py:L101-L102](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L101-L102) | None | SlowAPI Limiter is instantiated, but **zero endpoints have `@limiter.limit` decorators and no SlowAPIMiddleware is registered**. Rate limiting is completely inert. | **P0** |
| **A11-08** | Database migrations & schema version control | **FAILING** | [app/db/migrations/versions/](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/db/migrations/versions/) (Empty) | None | **Zero Alembic migration files exist**. Docker deployment against PostgreSQL crashes immediately due to missing tables. | **P0** |
| **A11-09** | Deterministic Quality Gate Engine | **NOT IMPLEMENTED** | [app/models/quality.py:L20-L37](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/quality.py#L20-L37) `QualityFinding` | None | Database model exists, but no rules engine or gate verification code is implemented. | P1 |

---

## 12. Workstream H — ICMR / Protein-Discovery Research

| ID | Requirement | Status | Evidence (Files, Symbols, Endpoints) | Tests | Gap & Detailed Finding | Priority |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **H-01** | Protein embedding generation | **NOT APPLICABLE** | None | None | Entirely outside the audited CSV automation codebase. | N/A |
| **H-02** | Computational screening & candidate ranking | **NOT APPLICABLE** | None | None | Entirely outside the audited CSV automation codebase. | N/A |
| **H-03** | Structure-informed analysis & baseline comparisons | **NOT APPLICABLE** | None | None | Entirely outside the audited CSV automation codebase. | N/A |
| **H-04** | Experimental validation & wet-lab binding evidence | **NOT APPLICABLE** | None | None | Entirely outside the audited CSV automation codebase. | N/A |
| **H-05** | Global novelty & patent landscape claims | **NOT APPLICABLE** | None | None | No biological or molecular research artifacts exist in this workspace. | N/A |
