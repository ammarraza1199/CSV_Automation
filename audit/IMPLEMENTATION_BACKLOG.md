# GENQUANTAA CSV COPILOT — IMPLEMENTATION BACKLOG

**Document ID:** AUDIT-BACKLOG-2026-10-26  
**Version:** 1.0.0  
**Status:** Audit Deliverable  
**Date:** October 26, 2026  
**Auditors:** Principal Software Architect, Senior Full-Stack Engineer, Application Security Engineer, GxP/CSV Validation Specialist  

---

## 1. Overview and Prioritization Framework

This backlog provides an ordered, evidence-based engineering roadmap to remediate the architectural defects, security vulnerabilities, regulatory compliance gaps, and unbuilt subsystems identified during the codebase audit of **GENQUANTAA CSV Copilot**.

Tasks are prioritized into four distinct tiers:
- **P0 — Critical Blockers:** Security vulnerabilities, data-isolation leaks, startup-crash defects, and fundamental GxP data-integrity violations that block any deployment or internal pilot.
- **P1 — First Working Vertical Slice:** Core CSV workflows required to take an uploaded document through requirements, risk assessment, test case generation, traceability, and verified export.
- **P2 — Remaining MVP Features:** Deviation handling, robust error recovery, parser defect fixes, automated worker test suites, and spatial provenance anchoring.
- **P3 — Hardening, Governance Maturity, and Production Readiness:** CI/CD pipelines, formal 21 CFR Part 11 electronic signatures, automated vulnerability scanning, model drift monitoring, and organizational compliance controls.

### Complexity Legend
- **S (Small):** 1–2 days engineering effort; localized changes to a single endpoint or utility function.
- **M (Medium):** 3–5 days engineering effort; cross-layer changes (schema, backend endpoint, service logic, unit tests).
- **L (Large):** 1–2 weeks engineering effort; full vertical subsystem (models, migrations, workers, endpoints, frontend UI, integration tests).
- **XL (Extra Large):** 2–4 weeks engineering effort; multi-service architectural integration or complex regulatory framework implementation.

---

## 2. P0: Critical Security, Data Integrity, and Startup Blockers

These tasks must be resolved before running the application in any shared or multi-user environment.

---

### TASK-P0-01: Generate Initial Alembic Migrations and Fix PostgreSQL Startup Crash

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P0-01` |
| **Priority** | **P0 (Critical Blocker)** |
| **Complexity** | **S** |
| **Status** | Unimplemented (0 migration scripts present) |
| **Category** | Database / Startup Infrastructure |
| **Target Files** | [`backend/app/db/migrations/versions/`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/db/migrations/versions), [`backend/app/main.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/main.py#L42-L55), [`backend/alembic.ini`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/alembic.ini), [`docker-compose.yml`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docker-compose.yml) |
| **Dependencies** | Working PostgreSQL container or local DB instance |

#### Problem Description
`backend/app/db/migrations/versions/` is empty. In `backend/app/main.py:L43`, SQLAlchemy `Base.metadata.create_all(bind=engine)` is executed **only if** `settings.DATABASE_URL.startswith("sqlite")`. When running in Docker Compose with PostgreSQL 16, no tables are created upon startup. The application crashes immediately on the first database query with `relation "users" does not exist`.

#### Acceptance Criteria
1. Initial Alembic revision script `0001_initial_schema.py` is generated containing all 14 models (`User`, `Project`, `ProjectMember`, `Document`, `DocumentChunk`, `DocumentSpatialAnchor`, `Requirement`, `RequirementSpatialAnchor`, `FMEARisk`, `TestCase`, `TestStep`, `TestExecution`, `TestStepExecution`, `EvidenceAttachment`, `TraceLink`, `Deviation`, `CAPAAction`, `ArtifactApproval`, `ReviewComment`, `WorkflowJob`, `AgentRun`, `QualityFinding`, `AuditEvent`, `ReportExport`).
2. `docker-compose.yml` startup sequence executes `alembic upgrade head` in an entrypoint script before Uvicorn starts.
3. Cold boot of `docker-compose up` cleanly provisions all tables, indexes, and constraints in PostgreSQL without manual intervention.
4. Downward migration `alembic downgrade base` cleanly removes all tables.

#### Required Tests
- Execute `alembic check` to ensure model metadata matches migrations.
- Cold boot integration test in Docker: spin up PostgreSQL container, run migrations, seed database with `seed_comprehensive_demo.py`, and assert 0 database errors.

---

### TASK-P0-02: Enforce Project Isolation on Job Status and Audit Trail Endpoints

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P0-02` |
| **Priority** | **P0 (Critical Blocker)** |
| **Complexity** | **S** |
| **Status** | Insecure (Cross-Tenant Data Exposure) |
| **Category** | Security / Authorization |
| **Target Files** | [`backend/app/api/v1/endpoints/admin.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L18-L45), [`backend/app/models/job.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/job.py), [`backend/app/models/audit.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/audit.py) |
| **Dependencies** | None |

#### Problem Description
`GET /api/v1/jobs` and `GET /api/v1/audit` in `admin.py` accept an optional `project_id: Optional[str] = None` query parameter. If omitted, the query filters by nothing (`db.query(WorkflowJob).all()`), returning background job metadata, internal file paths, error traces, and complete audit trail history for **all projects across the entire system** to any authenticated user.

#### Acceptance Criteria
1. `project_id: str` is converted to a **mandatory** query parameter on both endpoints.
2. Endpoints invoke `_get_project_member_role(db, project_id, current_user.id)` to verify the calling user is an authorized member of that specific project.
3. System-wide queries (`project_id=None`) are restricted strictly to users with role `system_admin`. Non-admin requests with `project_id=None` return HTTP `400 Bad Request` or `403 Forbidden`.
4. Audit log entries are filtered by project authorization before serializing to the frontend.

#### Required Tests
- Pytest API test: User A in Project 1 requests `GET /api/v1/audit?project_id=project-2` $\rightarrow$ Assert HTTP `403 Forbidden`.
- Pytest API test: User A requests `GET /api/v1/audit` without `project_id` $\rightarrow$ Assert HTTP `400 Bad Request`.
- Pytest API test: `system_admin` requests `GET /api/v1/audit` without `project_id` $\rightarrow$ Assert HTTP `200 OK` with global scope.

---

### TASK-P0-03: Fix Authorization Bypass in Project Mutation Endpoint

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P0-03` |
| **Priority** | **P0 (Critical Blocker)** |
| **Complexity** | **S** |
| **Status** | Broken Logic (Pass-through authorization check) |
| **Category** | Security / Authorization |
| **Target Files** | [`backend/app/api/v1/endpoints/projects.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py#L214-L218) |
| **Dependencies** | None |

#### Problem Description
In `backend/app/api/v1/endpoints/projects.py`, the helper function `_require_project_write_access` is implemented as:
```python
def _require_project_write_access(db: Session, project_id: str, user_id: str):
    role = _get_project_member_role(db, project_id, user_id)
    if role not in ["system_owner", "csv_lead", "system_admin", "developer"]:
        pass  # <--- CRITICAL FLAW: DOES NOT RAISE EXCEPTION
```
Because of `pass`, non-privileged users such as `auditor` or `business_analyst` bypass write access checks and can mutate project settings via `PATCH /api/v1/projects/{project_id}`.

#### Acceptance Criteria
1. Replace `pass` with `raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient project permissions. Requires write access.")`.
2. Ensure `_require_project_write_access` correctly returns the verified role string upon success.
3. Review all other role check helper functions across `projects.py`, `documents.py`, and `requirements.py` to ensure no other `pass` statements exist in authorization branches.

#### Required Tests
- Pytest API test: User with project role `auditor` attempts `PATCH /api/v1/projects/{id}` $\rightarrow$ Assert HTTP `403 Forbidden`.
- Pytest API test: User with project role `csv_lead` attempts `PATCH /api/v1/projects/{id}` $\rightarrow$ Assert HTTP `200 OK`.

---

### TASK-P0-04: Enforce GxP Four-Eyes Principle and Prevent Requirement Self-Approval

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P0-04` |
| **Priority** | **P0 (Critical Blocker)** |
| **Complexity** | **M** |
| **Status** | GxP Violation (Self-approval allowed; weak role enforcement) |
| **Category** | GxP / 21 CFR Part 11 / Regulatory Compliance |
| **Target Files** | [`backend/app/api/v1/endpoints/requirements.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L182-L212), [`backend/app/models/requirement.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py), [`backend/app/models/review.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/review.py) |
| **Dependencies** | None |

#### Problem Description
`POST /api/v1/requirements/{requirement_id}/accept` allows any user whose role is not `auditor` to approve a requirement. This violates FDA 21 CFR Part 11 and EU Annex 11 requirements for independent verification (Four-Eyes Principle):
1. A CSV Engineer who authored or modified a requirement can approve their own requirement.
2. The user role is not restricted to `qa_reviewer` or `system_owner`.
3. No password or re-authentication challenge is presented.
4. No manifestation of signatory meaning is captured.

#### Acceptance Criteria
1. Restrict `/accept` and `/reject` authority strictly to users with project roles `qa_reviewer`, `system_owner`, or `system_admin`.
2. Reject self-approval: if `requirement.created_by == current_user.id` or the last modifier matches `current_user.id`, return HTTP `400 Bad Request` with message: *"Segregation of duties violation: Author cannot approve their own requirement (Four-Eyes Principle)."*
3. Require an explicit `signature_intent` payload (`"Approved as to accuracy and GxP intended use"`) and record an immutable entry in `ArtifactApproval`.

#### Required Tests
- Pytest API test: User A authors requirement, then calls `POST /requirements/{id}/accept` as User A $\rightarrow$ Assert HTTP `400 Bad Request`.
- Pytest API test: User B (role `csv_lead`) attempts `/accept` $\rightarrow$ Assert HTTP `403 Forbidden` (only QA/Owner).
- Pytest API test: User C (role `qa_reviewer`) approves requirement authored by User A $\rightarrow$ Assert HTTP `200 OK` and verify `ArtifactApproval` record created.

---

### TASK-P0-05: Enforce Secure Secret Management and Terminate Startup on Default Key

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P0-05` |
| **Priority** | **P0 (Critical Blocker)** |
| **Complexity** | **S** |
| **Status** | Insecure Default (`insecure-dev-secret-key-change-in-production`) |
| **Category** | Security / Configuration |
| **Target Files** | [`backend/app/core/config.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L19-L33), [`backend/.env.example`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/.env.example) |
| **Dependencies** | None |

#### Problem Description
`backend/app/core/config.py` provides a hardcoded fallback:
`APP_SECRET_KEY: str = "insecure-dev-secret-key-change-in-production"`.
If the `.env` file is missing or lacks this variable in staging/production, the application silently boots using the known static secret. An attacker can forge JWT tokens with role `system_admin` and compromise the entire system.

#### Acceptance Criteria
1. In `config.py`, add a Pydantic `@validator("APP_SECRET_KEY")` or post-initialization check:
   - If `ENVIRONMENT in ["production", "staging"]` and `APP_SECRET_KEY == "insecure-dev-secret-key-change-in-production"` or `len(APP_SECRET_KEY) < 32`, raise `RuntimeError("FATAL: Insecure APP_SECRET_KEY detected in non-development environment.")`.
2. Generate a random 64-character hex string in setup documentation.
3. Ensure `.env.example` contains clear instructions and no real secrets.

#### Required Tests
- Unit test: Instantiate `Settings(ENVIRONMENT="production", APP_SECRET_KEY="insecure-dev-secret-key-change-in-production")` $\rightarrow$ Assert `RuntimeError` is raised.
- Unit test: Instantiate `Settings(ENVIRONMENT="production", APP_SECRET_KEY="a"*32)` $\rightarrow$ Assert successful instantiation.

---

### TASK-P0-06: Remediate Path Traversal Vulnerability in Local Storage Service

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P0-06` |
| **Priority** | **P0 (Critical Blocker)** |
| **Complexity** | **S** |
| **Status** | Vulnerable to Directory Traversal |
| **Category** | Security / Storage |
| **Target Files** | [`backend/app/services/storage.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L35-L42) |
| **Dependencies** | None |

#### Problem Description
In `backend/app/services/storage.py`, `LocalStorageBackend._full_path(key)` resolves paths using `os.path.join(self.base_path, key)`. It does not verify that the resolved canonical path remains within `self.base_path`. A malicious file key (e.g., `../../etc/passwd` or `..\..\Windows\System32`) can read or overwrite files outside the intended storage root.

#### Acceptance Criteria
1. Use `pathlib.Path`:
   ```python
   def _full_path(self, key: str) -> Path:
       base = Path(self.base_path).resolve()
       target = (base / key).resolve()
       if not target.is_relative_to(base):
           raise ValueError(f"Security Violation: Path traversal detected for key '{key}'.")
       return target
   ```
2. Sanitize all incoming filenames during upload using `secure_filename()` or UUID-based naming.

#### Required Tests
- Unit test: Call `storage.get("../../sensitive.txt")` $\rightarrow$ Assert `ValueError` is raised.
- Unit test: Call `storage.save("../../sensitive.txt", b"data")` $\rightarrow$ Assert `ValueError` is raised.

---

## 3. P1: Essential Functionality for First Working Vertical Slice

These tasks build out the missing backend endpoints, workers, and frontend bindings required to make the core CSV validation workflow end-to-end functional.

---

### TASK-P1-01: Implement Document Download and Preview Endpoints

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P1-01` |
| **Priority** | **P1 (High)** |
| **Complexity** | **S** |
| **Status** | Missing Endpoints (`GET /documents/{id}/download`, `GET /documents/{id}/preview`) |
| **Category** | Backend API / Document Management |
| **Target Files** | [`backend/app/api/v1/endpoints/documents.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py), [`frontend/src/pages/Documents/DocumentLibrary.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Documents/DocumentLibrary.tsx) |
| **Dependencies** | `TASK-P0-06` (Secure storage backend) |

#### Problem Description
Frontend buttons in `DocumentLibrary.tsx` for "Download" and "Preview" currently fail or are disabled because no corresponding endpoints exist in `documents.py`. Users cannot view or download original source documents once uploaded.

#### Acceptance Criteria
1. Implement `GET /api/v1/documents/{document_id}/download`:
   - Verifies user project membership.
   - Fetches file from `StorageService`.
   - Returns streaming `FileResponse` with appropriate `Content-Type` and `Content-Disposition: attachment; filename="..."`.
   - Records an `AuditEvent` (`action="DOCUMENT_DOWNLOADED"`).
2. Implement `GET /api/v1/documents/{document_id}/preview`:
   - Returns the first 50 extracted text chunks or parsed pages as JSON for in-browser modal inspection.
3. Wire both endpoints into `DocumentLibrary.tsx`.

#### Required Tests
- Pytest API test: Download uploaded PDF $\rightarrow$ Assert HTTP `200 OK` and SHA-256 match.
- Pytest API test: User outside project attempts download $\rightarrow$ Assert HTTP `403 Forbidden`.

---

### TASK-P1-02: Implement FMEA Risk Assessment API and Deterministic Scoring Engine

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P1-02` |
| **Priority** | **P1 (High)** |
| **Complexity** | **L** |
| **Status** | Unimplemented (Models exist, 0 endpoints, 0 workers, 0 UI integration) |
| **Category** | Backend API / Risk Management / CSV Core |
| **Target Files** | Create `backend/app/api/v1/endpoints/risks.py`, Create `backend/app/schemas/risk.py`, Create `backend/app/services/risk_engine.py`, Mount in [`backend/app/api/v1/router.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/router.py), Update [`frontend/src/pages/Dashboard.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Dashboard.tsx) |
| **Dependencies** | `TASK-P0-01` (Alembic schema) |

#### Problem Description
The `FMEARisk` model exists in `backend/app/models/risk.py`, but has no API routes, no calculation engine, and no frontend page. Workstream A5 (Risk Assessment Workbench) is completely unmounted.

#### Acceptance Criteria
1. Create `backend/app/services/risk_engine.py`:
   - Calculates Risk Priority Number deterministically: $RPN = Severity \times Likelihood \times Detectability$.
   - Evaluates GAMP 5 Class matrix (High / Medium / Low).
   - Validates that ratings are within configured project scales (1–5 or 1–10).
2. Implement REST endpoints in `backend/app/api/v1/endpoints/risks.py`:
   - `GET /api/v1/projects/{project_id}/risks` (List risks with pagination, status, and RPN filters).
   - `POST /api/v1/projects/{project_id}/risks` (Create risk linked to `requirement_id`).
   - `PATCH /api/v1/risks/{risk_id}` (Update mitigation controls, re-evaluate RPN).
   - `POST /api/v1/risks/{risk_id}/accept` (Formal QA risk acceptance gate).
3. Create Pydantic schemas in `schemas/risk.py` for request validation and response serialization.
4. Mount `risks.router` in `api/v1/router.py`.

#### Required Tests
- Unit test for `risk_engine.py`: Assert $RPN(4, 3, 2) == 24$ and Class == "High".
- API integration test: Create risk, calculate RPN, accept risk with QA role, attempt modification after acceptance $\rightarrow$ Assert modification blocked.

---

### TASK-P1-03: Implement Test Case Protocol Generation and Step Execution Engine

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P1-03` |
| **Priority** | **P1 (High)** |
| **Complexity** | **L** |
| **Status** | Unimplemented (Models exist, 0 endpoints, 0 workers, 0 UI integration) |
| **Category** | Backend API / Test Design / CSV Core |
| **Target Files** | Create `backend/app/api/v1/endpoints/test_cases.py`, Create `backend/app/api/v1/endpoints/executions.py`, Create `backend/app/schemas/test_case.py`, Mount in [`backend/app/api/v1/router.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/router.py) |
| **Dependencies** | `TASK-P1-02` (Risk models for test link mapping) |

#### Problem Description
Models `TestCase`, `TestStep`, `TestExecution`, and `TestStepExecution` exist in `backend/app/models/test_case.py` and `execution.py`. However, no API routes exist to manage test protocols, record step execution results, or upload execution evidence screenshots. Workstreams A6 (Test Design) and A8 (Test Execution) are unmounted.

#### Acceptance Criteria
1. Implement `test_cases.py` router:
   - `GET /api/v1/projects/{project_id}/test-cases`
   - `POST /api/v1/projects/{project_id}/test-cases` (Define protocol with precondition, steps, expected results).
   - `POST /api/v1/test-cases/{id}/approve` (QA protocol approval gate before execution can begin).
2. Implement `executions.py` router:
   - `POST /api/v1/test-cases/{id}/execute` (Start run; freeze snapshot of approved test protocol).
   - `POST /api/v1/executions/{execution_id}/steps/{step_number}` (Record actual result: PASS, FAIL, BLOCKED, with tester notes).
   - `POST /api/v1/executions/{execution_id}/evidence` (Upload raw execution screenshot/log; store SHA-256 and metadata).
3. Prevent AI generation of execution results: reject any execution attempt originating from automated agent tokens.

#### Required Tests
- Pytest API test: Attempt execution on unapproved test protocol $\rightarrow$ Assert HTTP `400 Bad Request` ("Test protocol must be QA-approved prior to execution").
- Pytest API test: Record PASS on Step 1 with attachment $\rightarrow$ Assert execution status updated and evidence hash stored.

---

### TASK-P1-04: Implement TraceLink API and Connect Traceability Matrix to Dynamic Data

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P1-04` |
| **Priority** | **P1 (High)** |
| **Complexity** | **M** |
| **Status** | Mocked in Frontend / Missing Backend Router |
| **Category** | Traceability / Frontend & Backend Integration |
| **Target Files** | Create `backend/app/api/v1/endpoints/traceability.py`, Mount in [`backend/app/api/v1/router.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/router.py), Refactor [`frontend/src/pages/Traceability/TraceabilityMatrix.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Traceability/TraceabilityMatrix.tsx#L55-L105) |
| **Dependencies** | `TASK-P1-02`, `TASK-P1-03` |

#### Problem Description
`frontend/src/pages/Traceability/TraceabilityMatrix.tsx` renders fake synthetic IDs:
```tsx
const mockRisks = ['RSK-001', 'RSK-002', 'RSK-003', 'RSK-004'];
const mockTests = ['OQ-001', 'OQ-002', 'PQ-001', 'PQ-002'];
// Renders `RSK-00${(index % 4) + 1}` dynamically
```
The backend model `TraceLink` exists, but there is no API endpoint. Traceability is entirely simulated in the browser.

#### Acceptance Criteria
1. Implement `backend/app/api/v1/endpoints/traceability.py`:
   - `GET /api/v1/projects/{project_id}/traceability-matrix`: Returns joined matrix of `Requirement` $\leftrightarrow$ `FMEARisk` $\leftrightarrow$ `TestCase` $\leftrightarrow$ `TestExecution` $\leftrightarrow$ `Deviation`.
   - `POST /api/v1/projects/{project_id}/traceability/link`: Creates verified link with reason and status (`active`, `suspect`, `broken`).
   - `GET /api/v1/projects/{project_id}/traceability/coverage`: Calculates real coverage metrics (% requirements with risk, % requirements with test, % tests executed).
2. Refactor `TraceabilityMatrix.tsx`:
   - Remove `mockRisks` and `mockTests` loops.
   - Fetch real data from `GET /api/v1/projects/{project_id}/traceability-matrix`.
   - Render real database identifiers and link statuses.

#### Required Tests
- Backend API test: Create requirement, risk, test case, link them, and query matrix $\rightarrow$ Assert all links returned.
- Frontend test: Verify table renders real IDs and displays "No test linked" badge for orphaned requirements.

---

### TASK-P1-05: Implement Regulatory Export Engine and Replace UI Alert Placeholder

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P1-05` |
| **Priority** | **P1 (High)** |
| **Complexity** | **M** |
| **Status** | Stubbed (`handleDownload` executes `setTimeout` and `alert()`) |
| **Category** | Backend Services / Export / Reporting |
| **Target Files** | Create `backend/app/services/report_generator.py`, Create `backend/app/api/v1/endpoints/exports.py`, Mount in [`backend/app/api/v1/router.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/router.py), Refactor [`frontend/src/pages/Export/ExportPackage.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Export/ExportPackage.tsx#L58-L68) |
| **Dependencies** | `TASK-P1-04` (Traceability data) |

#### Problem Description
In `frontend/src/pages/Export/ExportPackage.tsx`, clicking "Download Complete Regulatory Package" triggers:
```tsx
const handleDownload = (format: string) => {
  setIsExporting(true);
  setTimeout(() => {
    setIsExporting(false);
    alert(`Generating ${format.toUpperCase()} package... In production, this compiles the complete validation package...`);
  }, 1200);
};
```
No package is compiled, no document is generated, and no export job is dispatched.

#### Acceptance Criteria
1. Implement `report_generator.py`:
   - Generates Excel workbook (`.xlsx`) via `openpyxl` with tabs: *1. System Metadata, 2. Requirements Register, 3. FMEA Risk Assessment, 4. Test Protocols, 5. Traceability Matrix, 6. Audit Log*.
   - Generates structured CSV files for each artifact table.
2. Implement `exports.py`:
   - `POST /api/v1/projects/{project_id}/exports` (Dispatches background generation job).
   - `GET /api/v1/exports/{export_id}/download` (Serves generated file with SHA-256 checksum in header).
3. Update `ExportPackage.tsx`:
   - Replaces `setTimeout` and `alert()` with real API calls to trigger export, poll progress, and initiate browser download.

#### Required Tests
- Unit test: `report_generator.py` compiles multi-sheet XLSX $\rightarrow$ Assert all sheets present, headers match, cell formulas compute.
- API test: Trigger export, await completion, download file $\rightarrow$ Assert valid ZIP/XLSX binary stream.

---

### TASK-P1-06: Wire SlowAPI Rate Limiting to Authentication and Ingestion Endpoints

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P1-06` |
| **Priority** | **P1 (High)** |
| **Complexity** | **S** |
| **Status** | Inert Configuration (Limiter instantiated, 0 routes decorated) |
| **Category** | Security / Resilience |
| **Target Files** | [`backend/app/main.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/main.py#L38-L41), [`backend/app/api/v1/endpoints/auth.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/auth.py), [`backend/app/api/v1/endpoints/documents.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py) |
| **Dependencies** | None |

#### Problem Description
SlowAPI is imported and attached to `app.state.limiter` in `main.py`, but `SlowAPIMiddleware` is not added to FastAPI, and zero endpoints have `@limiter.limit` decorators. The application has no rate limiting against credential brute-forcing or DoS via massive document uploads.

#### Acceptance Criteria
1. Add `SlowAPIMiddleware` to FastAPI in `main.py`.
2. Apply `@limiter.limit("5/minute")` to `POST /api/v1/auth/login`.
3. Apply `@limiter.limit("10/minute")` to `POST /api/v1/documents/upload`.
4. Ensure custom 429 response is returned: `{"detail": "Too many requests. Please retry in 60 seconds."}`.

#### Required Tests
- Pytest API test: Send 6 consecutive requests to `/auth/login` within 5 seconds $\rightarrow$ Assert 6th request returns HTTP `429 Too Many Requests`.

---

## 4. P2: Remaining MVP Features and Structural Hardening

These tasks resolve technical debt, implement secondary workflows (Deviations, CAPA), and ensure high extraction reliability and test coverage.

---

### TASK-P2-01: Implement Deviation and CAPA Management API

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P2-01` |
| **Priority** | **P2 (Medium)** |
| **Complexity** | **L** |
| **Status** | Unimplemented (Models exist, 0 endpoints, 0 workers) |
| **Category** | Quality / Deviations / CAPA |
| **Target Files** | Create `backend/app/api/v1/endpoints/deviations.py`, Create `backend/app/schemas/deviation.py`, Mount in [`backend/app/api/v1/router.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/router.py) |
| **Dependencies** | `TASK-P1-03` (Test execution models) |

#### Problem Description
`Deviation` and `CAPAAction` models exist in `backend/app/models/deviation.py`, but have no API endpoints. When a test step fails during execution, there is no mechanism to log a discrepancy, assign severity (Critical, Major, Minor), formulate root-cause hypotheses, or assign corrective actions.

#### Acceptance Criteria
1. Implement `deviations.py` router:
   - `POST /api/v1/executions/{execution_id}/deviations`: Log deviation from failed test step.
   - `GET /api/v1/projects/{project_id}/deviations`: List deviations with status filters (`open`, `under_investigation`, `capa_assigned`, `closed`).
   - `POST /api/v1/deviations/{id}/capa`: Assign corrective/preventive action with owner and due date.
   - `POST /api/v1/deviations/{id}/close`: Formal QA closure requiring sign-off and justification.

#### Required Tests
- API test: Log deviation on failed test execution $\rightarrow$ Assert deviation linked to execution and test case.
- API test: Attempt closure by non-QA user $\rightarrow$ Assert HTTP `403 Forbidden`.

---

### TASK-P2-02: Enforce Pydantic Runtime Schema Validation in Requirements Extractor

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P2-02` |
| **Priority** | **P2 (Medium)** |
| **Complexity** | **M** |
| **Status** | Brittle JSON Parsing (Regex strip + `json.loads` without schema validation) |
| **Category** | AI Provenance / Worker Reliability |
| **Target Files** | [`backend/app/workers/requirements_extractor.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L95-L135) |
| **Dependencies** | None |

#### Problem Description
In `requirements_extractor.py:L105-L125`, the LLM response is cleaned with regex and passed to `json.loads()`. It does not validate the output against a Pydantic schema before inserting into the database. If an LLM hallucinates extra fields, omits mandatory keys (`category`, `criticality`), or produces malformed JSON, the worker either crashes with an unhandled exception or persists corrupt requirement records.

#### Acceptance Criteria
1. Define strict Pydantic models `ExtractedRequirementItem` and `ExtractedRequirementsPayload`:
   ```python
   class ExtractedRequirementItem(BaseModel):
       req_id: str = Field(regex=r"^[A-Z0-9_-]+$")
       category: Literal["functional", "compliance", "security", "data_integrity", "performance", "interface"]
       text: str = Field(min_length=10)
       criticality: Literal["high", "medium", "low"]
       source_excerpt: str
       page_number: Optional[int] = None
   ```
2. Validate LLM JSON with `ExtractedRequirementsPayload.parse_raw(cleaned_json)`.
3. If parsing fails, trigger one automated retry with a structured repair prompt before marking the job `FAILED`.

#### Required Tests
- Unit test: Pass malformed JSON to extractor $\rightarrow$ Assert validation caught and repair prompt triggered.
- Unit test: Pass valid JSON $\rightarrow$ Assert all requirements parsed into validated Pydantic models.

---

### TASK-P2-03: Fix PDF Parser Closed-Document Defect and Expand Test Suite

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P2-03` |
| **Priority** | **P2 (Medium)** |
| **Complexity** | **S** |
| **Status** | Defect Present / Incomplete Test Suite |
| **Category** | Ingestion / Document Parser |
| **Target Files** | [`backend/app/services/document_parser.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/document_parser.py#L70-L80), [`backend/tests/unit/test_document_parser.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/tests/unit/test_document_parser.py) |
| **Dependencies** | None |

#### Problem Description
In `document_parser.py:L74`, `parse_pdf` executes:
```python
doc = fitz.open(stream=content, filetype="pdf")
# ... loops over pages ...
doc.close()
total_pages = len(doc)  # <--- DEFECT: Calling len() on closed PyMuPDF document
```
Calling `len(doc)` on a closed `fitz.Document` raises `RuntimeError: cannot do this on closed document` in certain PyMuPDF versions. Additionally, `test_document_parser.py` only tests `.txt` files; PDF, DOCX, and XLSX parsing have 0 unit test assertions.

#### Acceptance Criteria
1. Move `total_pages = len(doc)` to **before** `doc.close()`.
2. Add real binary fixtures (`sample.pdf`, `sample.docx`, `sample.xlsx`) in `backend/tests/fixtures/`.
3. Add unit test assertions in `test_document_parser.py` verifying:
   - PDF page count and text extraction.
   - DOCX paragraph and table extraction.
   - XLSX sheet name, row, and column parsing.

#### Required Tests
- Pytest unit tests: Execute parsing on `sample.pdf`, `sample.docx`, `sample.xlsx` $\rightarrow$ Assert 100% pass without exceptions.

---

### TASK-P2-04: Implement Spatial Bounding Box Provenance Extraction for PDFs

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P2-04` |
| **Priority** | **P2 (Medium)** |
| **Complexity** | **M** |
| **Status** | Models exist (`DocumentSpatialAnchor`, `RequirementSpatialAnchor`), extraction logic unbuilt |
| **Category** | AI Grounding / Provenance |
| **Target Files** | [`backend/app/services/document_parser.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/document_parser.py), [`backend/app/workers/requirements_extractor.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py) |
| **Dependencies** | `TASK-P2-03` |

#### Problem Description
The database models `DocumentSpatialAnchor` and `RequirementSpatialAnchor` define fields for `x0`, `y0`, `x1`, `y1`, `page_number`, and `text_hash`. However, `document_parser.py` currently extracts plain text strings only and discards PyMuPDF bounding box coordinates (`rect`). Exact visual provenance cannot be highlighted on the source document in the frontend.

#### Acceptance Criteria
1. Update `parse_pdf` to extract word/block bounding boxes using `page.get_text("blocks")`.
2. For each extracted chunk or requirement excerpt, calculate the matching bounding box coordinates on the page.
3. Persist `DocumentSpatialAnchor` and `RequirementSpatialAnchor` records linked to the requirement.
4. Expose bounding boxes in `GET /api/v1/requirements/{id}` so the frontend can render PDF highlight overlays.

#### Required Tests
- Unit test: Parse PDF page $\rightarrow$ Assert bounding boxes `(x0, y0, x1, y1)` populated and bounded within page dimensions.

---

### TASK-P2-05: Implement Unit Tests for Celery Background Workers and Fault Recovery

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P2-05` |
| **Priority** | **P2 (Medium)** |
| **Complexity** | **M** |
| **Status** | 0% Worker Test Coverage |
| **Category** | Testing / Quality Assurance |
| **Target Files** | Create `backend/tests/unit/test_workers.py`, [`backend/app/workers/document_processor.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/document_processor.py), [`backend/app/workers/requirements_extractor.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py) |
| **Dependencies** | None |

#### Problem Description
The two Celery workers (`document_processor.py` and `requirements_extractor.py`) currently have 0% test coverage. Their execution path, DB session management, retry behavior, and error handling are untested.

#### Acceptance Criteria
1. Create `backend/tests/unit/test_workers.py`.
2. Mock Celery task execution synchronously using `CELERY_TASK_ALWAYS_EAGER = True`.
3. Test successful execution of `process_document_task`: assert chunks generated, job status updated to `COMPLETED`.
4. Test failure handling: simulate storage failure or corrupted document $\rightarrow$ assert job status set to `FAILED`, error trace persisted, and audit event logged.

#### Required Tests
- Pytest suite: Run `pytest backend/tests/unit/test_workers.py` $\rightarrow$ Assert 100% test pass and worker code coverage $\ge 80\%$.

---

### TASK-P2-06: Persist AI Model Identifier, Inference Parameters, and Prompts per Run

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P2-06` |
| **Priority** | **P2 (Medium)** |
| **Complexity** | **S** |
| **Status** | Ephemeral Configuration / Untracked AI Invocations |
| **Category** | AI Governance / Provenance |
| **Target Files** | [`backend/app/framework/llm.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/framework/llm.py), [`backend/app/models/job.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/job.py), [`backend/app/workers/requirements_extractor.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py) |
| **Dependencies** | None |

#### Problem Description
The `AgentRun` model in `job.py` defines fields for `prompt_template`, `prompt_version`, `model_name`, `temperature`, `token_usage`, and `cost`. However, `requirements_extractor.py` does not populate these fields when invoking the LLM. AI execution parameters are lost after inference, preventing audit reproducibility.

#### Acceptance Criteria
1. In `requirements_extractor.py`, create an `AgentRun` record before invoking `LLMService.generate_response`.
2. Record `model_name`, `prompt_version` (hash or semver), `temperature`, and input token count.
3. Upon completion, record output token count, latency, and execution status.
4. Expose run details via `GET /api/v1/jobs/{job_id}/runs`.

#### Required Tests
- Pytest test: Trigger requirement extraction with Mock LLM $\rightarrow$ Assert `AgentRun` record created in DB with valid model name and token metrics.

---

## 5. P3: Hardening, Governance Maturity, and Production Readiness

These tasks establish formal regulatory controls, CI/CD pipelines, automated security scanning, and operational governance required for full production and GxP qualification.

---

### TASK-P3-01: Implement Formal 21 CFR Part 11 Electronic Signature Modal

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P3-01` |
| **Priority** | **P3 (Regulatory Maturity)** |
| **Complexity** | **M** |
| **Status** | Unimplemented (REST action only; no password challenge or manifestation of meaning) |
| **Category** | GxP / 21 CFR Part 11 / Frontend & Backend |
| **Target Files** | Create `frontend/src/components/SignatureModal.tsx`, [`backend/app/api/v1/endpoints/requirements.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py), [`backend/app/models/review.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/review.py) |
| **Dependencies** | `TASK-P0-04` |

#### Problem Description
Under 21 CFR Part 11 (§ 11.50 and § 11.200), electronic signatures must include:
1. Printed name of the signer.
2. The date and time when the signature was executed.
3. The meaning (such as review, approval, responsibility, or authorship) associated with the signature.
4. Password re-entry or dual-factor authentication challenge at the exact moment of signing.
Currently, approving a requirement is a simple REST click without password re-entry or manifestation of meaning.

#### Acceptance Criteria
1. Create `SignatureModal.tsx` in frontend:
   - Displays signer full name, current timestamp, artifact ID, and version.
   - Dropdown for signatory meaning: *"Approved as to requirements accuracy"*, *"Approved as to GxP risk assessment"*, *"Approved for protocol execution"*.
   - Password confirmation field (or TOTP MFA challenge).
2. Backend validates password against user password hash prior to committing `ArtifactApproval`.
3. Store immutable signature snapshot including user ID, timestamp, meaning, and SHA-256 hash of the signed artifact version.

#### Required Tests
- Pytest API test: Submit approval with incorrect password $\rightarrow$ Assert HTTP `401 Unauthorized` and no signature recorded.
- Pytest API test: Submit approval with valid password $\rightarrow$ Assert signature recorded with exact meaning and timestamp.

---

### TASK-P3-02: Implement CI/CD Pipeline with Automated Linting, Typecheck, and Tests

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P3-02` |
| **Priority** | **P3 (Operational Maturity)** |
| **Complexity** | **M** |
| **Status** | Missing (0 CI workflows in repository) |
| **Category** | DevOps / Quality Engineering |
| **Target Files** | Create `.github/workflows/ci.yml` or `.gitlab-ci.yml` |
| **Dependencies** | `TASK-P0-01` |

#### Problem Description
The repository contains no CI/CD configuration files (`.github/workflows/`, `.gitlab-ci.yml`, or `Jenkinsfile`). All testing and linting must currently be executed manually on developer machines. Untested or broken code can be pushed directly to version control.

#### Acceptance Criteria
1. Create `.github/workflows/ci.yml` with parallel jobs:
   - **Backend Job:** Setup Python 3.11, install dependencies, run `flake8`/`black`, execute `pytest --cov=app --cov-report=xml`, assert coverage $\ge 70\%$.
   - **Frontend Job:** Setup Node.js 20, install dependencies, run `npm run lint`, execute `tsc --noEmit`, run `vite build`.
   - **Security Job:** Run `pip-audit` or `safety` on backend, run `npm audit` on frontend.
2. Configure branch protection rules requiring all CI checks to pass before merging into `main`.

#### Required Tests
- Trigger CI workflow on a test branch $\rightarrow$ Assert all jobs run and pass.

---

### TASK-P3-03: Remediate Frontend NPM Vulnerabilities and Pin Dependencies

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P3-03` |
| **Priority** | **P3 (Security Hardening)** |
| **Complexity** | **S** |
| **Status** | 3 Moderate Vulnerabilities (`postcss-selector-parser`) |
| **Category** | Security / Dependency Management |
| **Target Files** | [`frontend/package.json`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/package.json), [`frontend/package-lock.json`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/package-lock.json) |
| **Dependencies** | None |

#### Problem Description
Running `npm audit` in `frontend/` reports 3 moderate severity vulnerabilities in `postcss-selector-parser < 7.1.6` (advisory `GHSA-rj75-hqrm-r3gf`), pulled in via `@tailwindcss/vite` and `tailwindcss`.

#### Acceptance Criteria
1. Upgrade `postcss-selector-parser` to version `$\ge 7.1.6$` via `npm audit fix` or explicit package resolution.
2. Re-run `npm audit` $\rightarrow$ Assert 0 vulnerabilities found.
3. Re-run `npm run build` $\rightarrow$ Assert frontend build completes with 0 errors.

#### Required Tests
- CLI test: Execute `npm audit` $\rightarrow$ Assert exit code 0.

---

### TASK-P3-04: Implement AI Model Drift and Output Reliability Monitoring Dashboard

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P3-04` |
| **Priority** | **P3 (AI Governance)** |
| **Complexity** | **L** |
| **Status** | Unimplemented |
| **Category** | AI Monitoring / ISO 42001 |
| **Target Files** | Create `backend/app/api/v1/endpoints/metrics.py`, Create `backend/app/services/drift_detector.py`, [`frontend/src/pages/Dashboard.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Dashboard.tsx) |
| **Dependencies** | `TASK-P2-06` (AI execution persistence) |

#### Problem Description
The platform lacks any ongoing monitoring for LLM output drift, hallucination rates, token cost spikes, or schema rejection rates as mandated by ISO/IEC 42001 and the Organizational AI Master Policy (§ E9).

#### Acceptance Criteria
1. Create Prometheus-compatible metrics endpoint `GET /api/v1/metrics`:
   - `llm_requests_total{provider, model, status}`
   - `llm_request_duration_seconds{provider, model}`
   - `llm_token_usage_total{provider, model, type="prompt|completion"}`
   - `llm_schema_validation_failures_total{extractor}`
2. Expose quality KPI summary in the admin dashboard.

#### Required Tests
- API test: Trigger AI extractions $\rightarrow$ Assert Prometheus metrics increment correctly.

---

### TASK-P3-05: Remove Hardcoded UI Mock Statistics and Connect to Real Metrics API

| Attribute | Specification |
| :--- | :--- |
| **Task ID** | `TASK-P3-05` |
| **Priority** | **P3 (Data Integrity)** |
| **Complexity** | **S** |
| **Status** | Misleading UI Mock Data |
| **Category** | Frontend / Presentation Integrity |
| **Target Files** | [`frontend/src/pages/Dashboard.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Dashboard.tsx#L40-L75) |
| **Dependencies** | `TASK-P1-04` |

#### Problem Description
In `frontend/src/pages/Dashboard.tsx`, metric cards display hardcoded strings:
- *"100% Audit Completeness"*
- *"AI Powered Extraction Pipeline Active"*
- *"0 Compliance Gaps"*
These claims are presented to users regardless of actual project state or audit trail completeness.

#### Acceptance Criteria
1. Implement `GET /api/v1/projects/{project_id}/dashboard-summary` endpoint returning real computed project statistics:
   - Real requirement count and acceptance status breakdown.
   - Real risk assessment coverage percentage.
   - Real test execution pass/fail metrics.
   - Unresolved quality findings count.
2. Update `Dashboard.tsx` to display real fetched metrics or display "Data unavailable" badges.

#### Required Tests
- Frontend integration test: Verify dashboard shows 0% and warning badge on a newly initialized empty project.

---

## 6. Backlog Summary and Execution Roadmap

| Tier | Task ID | Name | Complexity | Dependencies |
| :--- | :--- | :--- | :---: | :--- |
| **P0** | `TASK-P0-01` | Generate Initial Alembic Migrations & Fix PG Crash | **S** | Working PostgreSQL instance |
| **P0** | `TASK-P0-02` | Enforce Project Isolation on Job & Audit Endpoints | **S** | None |
| **P0** | `TASK-P0-03` | Fix Authorization Bypass in Project Mutation | **S** | None |
| **P0** | `TASK-P0-04` | Enforce GxP Four-Eyes Principle on Requirements | **M** | None |
| **P0** | `TASK-P0-05` | Terminate Startup on Default `APP_SECRET_KEY` | **S** | None |
| **P0** | `TASK-P0-06` | Remediate Path Traversal in Storage Service | **S** | None |
| **P1** | `TASK-P1-01` | Implement Document Download & Preview Endpoints | **S** | `TASK-P0-06` |
| **P1** | `TASK-P1-02` | Implement FMEA Risk API & Scoring Engine | **L** | `TASK-P0-01` |
| **P1** | `TASK-P1-03` | Implement Test Protocol & Step Execution API | **L** | `TASK-P1-02` |
| **P1** | `TASK-P1-04` | Implement TraceLink API & Connect Matrix UI | **M** | `TASK-P1-02`, `TASK-P1-03` |
| **P1** | `TASK-P1-05` | Implement Regulatory Export Engine & Replace Alert | **M** | `TASK-P1-04` |
| **P1** | `TASK-P1-06` | Wire SlowAPI Rate Limiting to Login & Uploads | **S** | None |
| **P2** | `TASK-P2-01` | Implement Deviation & CAPA Management API | **L** | `TASK-P1-03` |
| **P2** | `TASK-P2-02` | Enforce Pydantic Validation in Extractor Worker | **M** | None |
| **P2** | `TASK-P2-03` | Fix PDF Parser Closed-Doc Defect & Add Fixtures | **S** | None |
| **P2** | `TASK-P2-04` | Implement PDF Spatial Bounding Box Extraction | **M** | `TASK-P2-03` |
| **P2** | `TASK-P2-05` | Implement Unit Tests for Celery Workers | **M** | None |
| **P2** | `TASK-P2-06` | Persist AI Model, Parameters & Prompts per Run | **S** | None |
| **P3** | `TASK-P3-01` | Implement 21 CFR Part 11 Electronic Signature Modal | **M** | `TASK-P0-04` |
| **P3** | `TASK-P3-02` | Implement CI/CD Pipeline (Lint, Test, Security) | **M** | `TASK-P0-01` |
| **P3** | `TASK-P3-03` | Remediate Frontend NPM Vulnerabilities | **S** | None |
| **P3** | `TASK-P3-04` | Implement AI Model Drift & Metrics Dashboard | **L** | `TASK-P2-06` |
| **P3** | `TASK-P3-05` | Remove Hardcoded UI Mock Statistics | **S** | `TASK-P1-04` |

---
*End of Report 7 (Implementation Backlog).*
