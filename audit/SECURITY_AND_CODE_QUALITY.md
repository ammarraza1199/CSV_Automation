# GENQUANTAA CSV Copilot — Security & Code Quality Audit
## Report 5: Application Security, Threat Analysis & Code Quality Findings

- **Audit Date:** October 26, 2026
- **Auditor Roles:** Application Security Engineer, Principal Software Architect, Senior Full-Stack Engineer
- **Scope:** FastAPI backend, React SPA frontend, Celery workers, database models, Docker configuration, and dependencies.
- **Reference Standards:** OWASP Top 10 (2021), OWASP API Security Top 10 (2023), ISO/IEC 27001:2022, GAMP 5 Second Edition, FDA 21 CFR Part 11.

---

## 1. Executive Security Summary

The application demonstrates good foundational security practices in certain core areas:
- Password hashing uses modern `bcrypt` 5.0.0 with salt generation.
- Authentication tokens use industry-standard JSON Web Tokens (JWT) signed via HS256.
- Role dependencies (`require_roles`, `require_project_access`) exist in dependency injection.
- Document storage isolates binary files from the database and assigns random UUID storage keys.
- Audit records are stored in an append-only database table without update or delete endpoints.

However, the audit revealed **two Critical vulnerabilities**, **four High-severity issues**, and multiple architectural security gaps that make the platform unsuitable for multi-tenant, cloud, or regulated GxP deployment in its current state.

---

## 2. Vulnerability Findings by Severity

```
┌───────────────┬───────┬────────────────────────────────────────────────────────────────────────┐
│ Severity      │ Count │ Key Highlights                                                         │
├───────────────┼───────┼────────────────────────────────────────────────────────────────────────┤
│ CRITICAL      │   2   │ Cross-tenant audit/job exposure; Broken PostgreSQL startup (Alembic)   │
│ HIGH          │   4   │ Project auth bypass; GxP self-approval; Default secrets; Path traversal│
│ MEDIUM        │   5   │ Inert rate limiting; Extension-only upload check; npm vulnerabilities  │
│ LOW           │   2   │ PyMuPDF PDF parser defect; LLM schema validation bypass                │
│ INFORMATIONAL │   1   │ Untracked Git repository (no initial commit)                           │
└───────────────┴───────┴────────────────────────────────────────────────────────────────────────┘
```

---

### 2.1 Critical Severity Findings

#### CRIT-01: Cross-Tenant Data Leakage via Unscoped Job & Audit Endpoints
- **OWASP Category:** API1:2023 Broken Object Level Authorization (BOLA) / API3:2023 Broken Object Property Level Authorization
- **Affected Components:**
  - File: [`backend/app/api/v1/endpoints/admin.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py)
  - Endpoints: `GET /api/v1/jobs` ([Lines 70–86](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L70-L86)), `GET /api/v1/jobs/{job_id}` ([Lines 58–68](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L58-L68)), `GET /api/v1/audit` ([Lines 88–107](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py#L88-L107))
- **Reproducible Evidence:**
  Inspection of `list_audit_events`:
  ```python
  @audit_router.get("", response_model=list[AuditEventResponse])
  async def list_audit_events(
      user=Depends(get_current_user_id),
      db: Annotated[AsyncSession, Depends(get_db)] = None,
      project_id: uuid.UUID | None = None,
      event_type: str | None = None,
      limit: int = Query(50, ge=1, le=500),
      offset: int = Query(0, ge=0),
  ):
      query = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)
      if project_id:
          query = query.where(AuditEvent.project_id == project_id)
      # ... returns all events!
  ```
  And in `list_jobs`:
  ```python
  @jobs_router.get("", response_model=list[WorkflowJobResponse])
  async def list_jobs(
      user=Depends(get_current_user_id),
      project_id: uuid.UUID | None = None,
      # ... returns all jobs!
  ```
- **Impact:** Any authenticated user from Sponsor A can send a `GET /api/v1/audit` or `GET /api/v1/jobs` request without parameters and receive the entire electronic audit trail, system names, file names, actor IDs, and extraction job payloads belonging to Sponsor B.
- **Exploitability:** Trivial. Requires only a valid JWT token from any registered user account.
- **Remediation:**
  1. For `GET /api/v1/audit` and `GET /api/v1/jobs`, require `project_id` as a mandatory query parameter.
  2. Enforce `require_project_access` dependency to verify that the requesting user is an active member of that project (or a global system administrator).
  3. Filter query results strictly by user project memberships.

---

#### CRIT-02: Missing Alembic Migrations Causing Immediate PostgreSQL Crash in Docker Compose
- **OWASP Category:** A05:2021 Security Misconfiguration / Availability
- **Affected Components:**
  - Directory: [`backend/app/db/migrations/versions/`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/db/migrations/versions/) (Empty)
  - Files: [`backend/app/main.py:L31-L35`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/main.py#L31-L35), [`docker-compose.yml:L64`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docker-compose.yml#L64)
- **Reproducible Evidence:**
  In `app/main.py`:
  ```python
  # Auto-create tables if using SQLite for instant local dev
  if settings.DATABASE_URL.startswith("sqlite"):
      from app.db.session import engine, Base
      import app.models  # noqa: F401
      async with engine.begin() as conn:
          await conn.run_sync(Base.metadata.create_all)
  ```
  In `docker-compose.yml`:
  ```yaml
  backend:
    environment:
      DATABASE_URL: postgresql+asyncpg://csvcopilot:csvcopilot@postgres:5432/csvcopilot
  ```
  Directory inspection of `backend/app/db/migrations/versions/` reveals zero migration scripts.
- **Impact:** When starting the application via `docker compose up --build`, the backend connects to PostgreSQL. Because `DATABASE_URL` does not start with `"sqlite"`, `create_all` does not execute. Because no migration files exist, Alembic cannot run. The database starts with **zero tables**. The application fails immediately on any API request with `UndefinedTableError: relation "users" does not exist`.
- **Exploitability:** Deterministic failure on any standard PostgreSQL or Docker deployment.
- **Remediation:**
  1. Generate the initial Alembic migration script (`alembic revision --autogenerate -m "0001_initial_schema"`).
  2. Verify that `alembic upgrade head` runs cleanly against PostgreSQL in container startup scripts.
  3. Remove conditional SQLite table creation from `app/main.py` in favor of standard Alembic execution.

---

### 2.2 High Severity Findings

#### HIGH-01: Authorization Bypass in Project Mutation (`_require_project_write_access`)
- **OWASP Category:** API5:2023 Broken Function Level Authorization
- **Affected Components:**
  - File: [`backend/app/api/v1/endpoints/projects.py:L116-L125`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py#L116-L125), [`L214-L218`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py#L214-L218)
  - Endpoint: `PATCH /api/v1/projects/{project_id}`
- **Reproducible Evidence:**
  Lines 214–218 of `projects.py`:
  ```python
  def _require_project_write_access(project_id: uuid.UUID, user, db):
      if user.role in ("administrator", "csv_engineer"):
          return
      # Additional project-role check can be added
  ```
  Notice: If `user.role` is NOT `"administrator"` or `"csv_engineer"` (e.g. `auditor`, `qa_reviewer`, `validation_engineer`), the function does not raise an `HTTPException(403)`. It simply returns `None`, allowing execution to proceed into lines 126–142, mutating the project!
- **Impact:** Users with the `auditor` role or non-administrative project members can modify project names, intended use, GxP relevance, and SOP configurations, directly violating 21 CFR Part 11 auditor read-only isolation.
- **Exploitability:** High. Any auditor or read-only user can update projects via PATCH requests.
- **Remediation:**
  Rewrite `_require_project_write_access` to explicitly raise `HTTPException(status_code=403, detail="Write access required")` if the user does not possess write privileges:
  ```python
  def _require_project_write_access(project_id: uuid.UUID, user, db):
      if user.role not in ("administrator", "csv_engineer"):
          raise HTTPException(status_code=403, detail="Write permission denied for role: " + user.role)
  ```

---

#### HIGH-02: GxP Four-Eyes Principle Violation (Self-Approval of Requirements)
- **OWASP Category:** GxP / 21 CFR Part 11 / EU Annex 11 Compliance Violation
- **Affected Components:**
  - File: [`backend/app/api/v1/endpoints/requirements.py:L193-L202`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L193-L202), [`L269-L297`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py#L269-L297)
  - Endpoint: `POST /api/v1/projects/{project_id}/requirements/{requirement_id}/accept`
- **Reproducible Evidence:**
  Lines 269–272:
  ```python
  async def _set_status(request, project_id, requirement_id, new_status, user, db):
      await _check_project_access(project_id, user, db)
      _check_not_auditor(user)
      req = await _get_req(project_id, requirement_id, db)
      req.status = new_status
      req.reviewed_by_id = user.id
      # ...
  ```
- **Impact:** The code only verifies that the user is not an `auditor`. A `csv_engineer` can author a requirement, update it, and immediately approve it themselves without review from a `qa_reviewer` or `system_owner`. This violates the mandatory regulatory principle of author-approver role separation ("Four-Eyes Principle") required by GAMP 5 and FDA/EMA inspectors.
- **Exploitability:** High. Any CSV engineer can self-approve their own work.
- **Remediation:**
  1. Require role `qa_reviewer` or `administrator` to call `/accept`.
  2. Verify that `req.changed_by_id != user.id` (preventing an author from approving their own changes).

---

#### HIGH-03: Hardcoded Default Secret Key and Exposed Credentials
- **OWASP Category:** A02:2021 Cryptographic Failures
- **Affected Components:**
  - Files: [`backend/app/core/config.py:L24`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/core/config.py#L24), [`backend/.env:L2`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/.env#L2)
- **Reproducible Evidence:**
  In `config.py`:
  ```python
  APP_SECRET_KEY: str = "local-dev-secret-key-genquantaa-csv-copilot-2026"
  ```
  In `backend/.env`:
  ```ini
  APP_SECRET_KEY=local-dev-secret-key-genquantaa-csv-copilot-2026
  ```
- **Impact:** If deployed to staging or production without an environment variable override, an attacker can use this known static secret key to forge arbitrary administrative JWT access tokens (`{"sub": "<admin_uuid>", "role": "administrator"}`) and achieve full administrative takeover.
- **Exploitability:** Trivial if default configurations are deployed.
- **Remediation:**
  1. In `config.py`, fail startup with `ValueError("APP_SECRET_KEY must be set in production")` when `APP_ENV != "development"`.
  2. Rotate keys and inject secrets via environment variables or secret manager.

---

#### HIGH-04: Path Traversal Vulnerability in Local Storage Key Resolution
- **OWASP Category:** A01:2021 Broken Access Control / Path Traversal
- **Affected Components:**
  - File: [`backend/app/services/storage.py:L40-L43`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/storage.py#L40-L43) `LocalStorageBackend._full_path`
- **Reproducible Evidence:**
  Lines 40–43:
  ```python
  def _full_path(self, key: str) -> Path:
      # Prevent path traversal
      safe_key = key.replace("..", "").lstrip("/\\")
      return self.base / safe_key
  ```
  The sanitization logic uses `.replace("..", "")` once. If a malicious key containing `....//` is passed:
  - Replacing `..` transforms `....//` into `../`.
  - The resulting path escapes `self.base`.
- **Impact:** An attacker could craft a malicious storage key to read or write files outside the intended uploads directory.
- **Exploitability:** Medium (requires control of the storage key parameter).
- **Remediation:**
  Use `Path.resolve()` and verify that the target path strictly starts with the resolved base directory:
  ```python
  def _full_path(self, key: str) -> Path:
      resolved_base = self.base.resolve()
      resolved_target = (self.base / key.lstrip("/\\")).resolve()
      if not resolved_target.is_relative_to(resolved_base):
          raise ValueError(f"Path traversal attempt detected: {key}")
      return resolved_target
  ```

---

### 2.3 Medium Severity Findings

#### MED-01: Ineffective Rate Limiting (SlowAPI Unattached to Routes)
- **OWASP Category:** API4:2023 Unrestricted Resource Consumption
- **Affected Components:**
  - File: [`backend/app/main.py:L128-L139`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/main.py#L128-L139)
- **Evidence:** SlowAPI `Limiter` is instantiated and set on `app.state.limiter`. However, **no routes in `app/api/v1/endpoints/` are decorated with `@limiter.limit`**, and no SlowAPI middleware is attached to the FastAPI application.
- **Impact:** Authentication endpoint `/api/v1/auth/login` and upload endpoint `/documents/upload` are completely unprotected from brute-force password guessing or resource exhaustion.
- **Remediation:** Attach SlowAPI middleware to FastAPI app (`app.add_middleware(SlowAPIMiddleware)`) and apply `@limiter.limit("10/minute")` specifically to `/api/v1/auth/login`.

#### MED-02: Missing File MIME-Type / Magic Byte Validation on Uploads
- **OWASP Category:** A04:2021 Insecure Design / Unrestricted File Upload
- **Affected Components:**
  - File: [`backend/app/api/v1/endpoints/documents.py:L90-L96`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py#L90-L96)
- **Evidence:** The upload handler only validates the filename extension (`ext = filename.rsplit(".", 1)[-1].lower()`). It does not verify file magic bytes or content MIME type using `python-magic` or header inspection.
- **Impact:** An attacker can upload an executable file disguised as `.txt` or `.docx`.
- **Remediation:** Inspect the first 2048 bytes of uploaded files using `filetype` or `magic` library to verify that actual file contents match the claimed extension.

#### MED-03: Known Dependency Vulnerabilities in Frontend NPM Packages
- **OWASP Category:** A06:2021 Vulnerable and Outdated Components
- **Affected Components:**
  - Component: `postcss-selector-parser < 7.1.6` via `tailwindcss` 3.4.19
  - Advisory: GHSA-rj75-hqrm-r3gf (Severity: Moderate)
- **Evidence:** Execution of `npm audit` in `frontend/` returned exit code 1 with:
  ```
  postcss-selector-parser <7.1.6
  Severity: moderate
  PostCSS: Quadratic complexity in flat selector parsing allows CPU exhaustion
  Depends on vulnerable versions: postcss-nested, tailwindcss
  3 moderate severity vulnerabilities
  ```
- **Impact:** Denial of service via CPU exhaustion during CSS selector parsing.
- **Remediation:** Upgrade `tailwindcss` and `postcss-selector-parser` to patched versions.

#### MED-04: Missing HTTP Security Headers & Overly Permissive CORS
- **OWASP Category:** A05:2021 Security Misconfiguration
- **Affected Components:**
  - File: [`backend/app/main.py:L119-L125`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/main.py#L119-L125)
- **Evidence:** CORS allows all methods (`allow_methods=["*"]`) and all headers (`allow_headers=["*"]`). Furthermore, no security headers middleware is mounted:
  - Missing `Content-Security-Policy` (CSP)
  - Missing `X-Frame-Options: DENY` (Clickjacking vulnerability)
  - Missing `X-Content-Type-Options: nosniff`
  - Missing `Strict-Transport-Security` (HSTS)
- **Impact:** Susceptible to clickjacking, MIME-confusion, and cross-site framing.
- **Remediation:** Add middleware injecting standard security headers and restrict CORS methods to `["GET", "POST", "PATCH", "DELETE", "OPTIONS"]`.

#### MED-05: Missing Unique Constraint on `(project_id, req_id)` in Database
- **OWASP Category:** Data Integrity & Concurrency Failure
- **Affected Components:**
  - File: [`backend/app/models/requirement.py:L44-L54`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/requirement.py#L44-L54)
- **Evidence:** `req_id` is defined as `mapped_column(String(64), nullable=False)`. There is no `UniqueConstraint("project_id", "req_id")`.
- **Impact:** Concurrent requirement creation requests can generate duplicate requirement identifiers (e.g., two different requirements named `REQ-002` within the same project), corrupting traceability.
- **Remediation:** Add `UniqueConstraint("project_id", "req_id", name="uq_project_req_id")` to `Requirement.__table_args__`.

---

### 2.4 Low Severity & Defect Findings

#### LOW-01: PyMuPDF PDF Parser Resource Defect (`len(doc)` after `close()`)
- **Affected Components:**
  - File: [`backend/app/services/document_parser.py:L71-L75`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/document_parser.py#L71-L75)
- **Evidence:**
  ```python
  doc.close()
  return {
      "text": "\n".join(full_text_parts),
      "page_count": len(doc),  # Calling len on a closed fitz.Document!
      "anchors": anchors,
  }
  ```
- **Impact:** Calling `len(doc)` on a closed PyMuPDF document can raise a `RuntimeError: document closed` in certain versions of PyMuPDF or return an unexpected value.
- **Remediation:** Store `page_count = len(doc)` before calling `doc.close()`.

#### LOW-02: Structured Output Schema Validation Bypass
- **Affected Components:**
  - File: [`backend/app/workers/requirements_extractor.py:L139-L147`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/workers/requirements_extractor.py#L139-L147)
- **Evidence:** The extractor checks `output_data = json.loads(raw_output)` and immediately flags `schema_valid = True`. It does **not validate fields against a Pydantic model**. If an LLM returns `{}` or malformed keys, `schema_valid` is still marked `True`, leading to silent field corruption or `KeyError` during extraction.
- **Remediation:** Validate `output_data` against a typed Pydantic schema: `ExtractionOutputSchema.model_validate(output_data)`.

---

### 2.5 Informational Finding

#### INFO-01: Untracked Git State (Master Branch Has No Commits)
- **Evidence:** Running `git status` reports:
  ```
  On branch master
  No commits yet
  Untracked files: .env.example, .gitignore, README.md, backend/, docker-compose.yml, docs/, frontend/
  ```
- **Impact:** No change history, baseline tags, or commit signing exists in the local repository. If changes are lost or overwritten, recovery is impossible.
- **Remediation:** Initialize an initial baseline commit (`git add . && git commit -m "chore: initial repository baseline"`).

---

## 3. Test & Verification Execution Summary

| Check Executed | Command Run | Exit Status | Summary of Results |
| :--- | :--- | :---: | :--- |
| **Backend Unit & API Tests** | `.\venv\Scripts\python.exe -m pytest tests/ -v` | **0 (Success)** | 40 passed in 37.60s. Line coverage: 66.00%. |
| **Frontend Production Build** | `npm run build` | **0 (Success)** | TypeScript (`tsc`) verified clean; Vite built 2007 modules in 36.07s. |
| **NPM Dependency Audit** | `npm audit` | **1 (Vulnerabilities)** | 3 moderate vulnerabilities detected in `postcss-selector-parser` / `tailwindcss`. |
| **Git Repository State** | `git status` | **1 (No commits)** | Master branch has no commits; all project files are untracked. |
| **Static Code Analysis** | `ruff` / `flake8` | **NOT RUN** | Not installed in `backend/venv`. |
| **Python Security Scan** | `bandit` / `pip-audit` | **NOT RUN** | Not installed in `backend/venv`. |
| **PostgreSQL Integration** | `docker compose up` | **NOT RUN** | Destructive/operational action; verified statically via schema and migration inspection. |
