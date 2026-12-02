# GENQUANTAA CSV Copilot — Architecture & Data Flow Analysis
## Report 3: Verified Architecture vs. Documented Architecture

- **Audit Date:** October 26, 2026
- **Auditor Roles:** Principal Software Architect, Senior Full-Stack Engineer, AI/ML Engineer, Application Security Engineer

---

## 1. Actual System Architecture

The GENQUANTAA CSV Copilot codebase is structured as a decoupled client-server web application with asynchronous background worker queues.

### 1.1 Frontend Architecture
- **Framework & Core:** React 19.3.1, TypeScript 5.8, Vite 8.3.4.
- **Routing:** React Router DOM v7 (`BrowserRouter`, `Routes`, `Route`, `Navigate`).
- **Styling & Icons:** Tailwind CSS 3.4.19, PostCSS 8.5.30, Lucide React 1.61.0.
- **State & HTTP:** Axios 1.20.0 with request interceptor for JWT bearer tokens and response interceptor redirecting HTTP 401 errors to `/login`. React Context API for authentication state ([`auth.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/lib/auth.tsx)).
- **Implemented Pages:**
  - [`Login.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Login.tsx): Enterprise authentication form with fast-track demo buttons.
  - [`Dashboard.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Dashboard.tsx): Validation KPI center with hardcoded 100% audit completeness card and active project list.
  - [`ProjectList.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Projects/ProjectList.tsx): Project filtering, table, and creation modal.
  - [`DocumentLibrary.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Documents/DocumentLibrary.tsx): Drag-and-drop file upload, SHA-256 fingerprint display, and trigger for requirements extraction.
  - [`RequirementsWorkbench.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Requirements/RequirementsWorkbench.tsx): Interactive workbench for reviewing, accepting, rejecting, and editing requirements with electronic rationale capture.
  - [`TraceabilityMatrix.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Traceability/TraceabilityMatrix.tsx): **Client-side mock** synthesizing fake risk (`RSK-001`) and test (`OQ-001`) IDs from requirement items.
  - [`AuditTrail.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Audit/AuditTrail.tsx): Chronological event log table.
  - [`ExportPackage.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Export/ExportPackage.tsx): **Client-side mock** using `setTimeout` (1200ms) and `alert()` for downloads.

### 1.2 Backend Architecture
- **Framework & Core:** FastAPI 0.115.5, Starlette 0.41.3, Python 3.11.9, uvicorn 0.32.1.
- **Data Validation:** Pydantic v2 (2.10.3) schemas and `pydantic-settings` 2.6.1.
- **Database Engine:** SQLAlchemy 2.0.36 asynchronous ORM using `aiosqlite` for SQLite and `asyncpg` 0.30.0 for PostgreSQL.
- **Migration Framework:** Alembic 1.14.0 configuration present, but **`app/db/migrations/versions/` is empty (0 migrations)**.
- **Mounted API Routers (`/api/v1`):**
  - `/auth`: Login, logout, current user ([`auth.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/auth.py)).
  - `/projects`: Project CRUD and memberships ([`projects.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/projects.py)).
  - `/projects/{id}/documents`: Upload, anchor listing, extraction trigger ([`documents.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/documents.py)).
  - `/projects/{id}/requirements`: Requirements CRUD, accept, reject, versions ([`requirements.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/requirements.py)).
  - `/health`, `/jobs`, `/audit`, `/admin`, `/users`: Operations and administration ([`admin.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/admin.py)).
- **Unmounted Routers (Missing from API layer):**
  - `/projects/{id}/risks` (No endpoint exists).
  - `/projects/{id}/test-cases` (No endpoint exists).
  - `/projects/{id}/executions` (No endpoint exists).
  - `/projects/{id}/traceability` (No endpoint exists).
  - `/projects/{id}/deviations` (No endpoint exists).
  - `/projects/{id}/exports` (No endpoint exists).

### 1.3 Asynchronous Workers & Task Queue
- **Task Broker:** Celery 5.4.0 backed by Redis 7 (broker DB 1, result backend DB 2).
- **Worker Concurrency:** Configured with `solo` pool on Windows or 4 processes in Docker.
- **Offline / Local Fallback:** In `documents.py` lines 163-170 and 287-292, if Celery/Redis is unreachable, the API gracefully falls back to `asyncio.create_task`, executing the async worker function locally within the FastAPI event loop.
- **Implemented Worker Tasks:**
  1. `tasks.process_document` (`document_processor.py`): Downloads document bytes from storage, calls parsers, extracts spatial anchors, updates `SourceDocument.status = "parsed"`.
  2. `tasks.extract_requirements` (`requirements_extractor.py`): Ingests parsed document text, constructs LLM prompt, calls AI gateway, parses JSON, creates draft `Requirement` and `RequirementVersion` records, and commits an `AgentRun` record.

### 1.4 AI Integration Layer
- **Provider Gateway:** Abstract base class [`LLMProvider`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L45-L54) with `complete(LLMRequest) -> LLMResponse`.
- **Active Providers:**
  1. [`MockLLMProvider`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L56-L162): Deterministic, offline mock returning structured requirements, risks, or test cases based on keywords in prompt.
  2. [`OpenAIProvider`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/agents/framework/llm.py#L164-L209): Calls `openai.AsyncOpenAI` using model `gpt-4o-mini` with token and cost tracking.
- **Stubbed Providers:** While `config.py` defines `anthropic`, `azure_openai`, and `google` settings, `get_llm_provider()` silently falls back to `MockLLMProvider` for all other values.
- **Structured Output Validation:** The extractor only runs `json.loads(raw_output)`. It does not validate against a Pydantic schema model at runtime.

---

## 2. Mermaid Diagram: Actually Implemented Architecture & Data Flows

The diagram below reflects the **verified, executable execution paths** in the codebase:

```mermaid
graph TD
    subgraph Client [Untrusted Web Browser / SPA]
        UI[React 19 Frontend SPA]
        Pages[Login, Dashboard, Projects, Documents, Requirements, Audit]
        MockPages[TraceabilityMatrix.tsx & ExportPackage.tsx <br><i>(Client-Side Mocks)</i>]
    end

    subgraph API_Gateway [FastAPI Backend Service :8000]
        Router[FastAPI API Router /api/v1]
        AuthRoute[/auth/login & /auth/me]
        ProjRoute[/projects CRUD]
        DocRoute[/documents/upload & /extract-requirements]
        ReqRoute[/requirements CRUD & /accept & /reject]
        AdminRoute[/jobs, /audit, /health, /users]
        StorageSvc[Storage Service: LocalStorage / S3]
    end

    subgraph Data_Storage [Data & Storage Layer]
        SQLite[(SQLite csvcopilot.db <br><i>Local Dev Mode</i>)]
        Postgres[(PostgreSQL 16 <br><i>BROKEN: Missing Migrations</i>)]
        Uploads[(File Storage: ./uploads / MinIO)]
    end

    subgraph Queue_Workers [Asynchronous Processing]
        Redis[(Redis 7 Broker)]
        CeleryWorker[Celery Task Worker]
        AsyncFallback[asyncio.create_task Fallback]
        DocProc[document_processor.py <br><i>PyMuPDF / docx / openpyxl</i>]
        ReqExt[requirements_extractor.py <br><i>Requirements Analyst</i>]
    end

    subgraph AI_Gateway [AI Inference Gateway]
        Gateway[LLMProvider Interface]
        MockLLM[MockLLMProvider <br><i>Deterministic Local Engine</i>]
        OpenAILLM[OpenAIProvider <br><i>gpt-4o-mini API</i>]
    end

    %% Client Interactions
    UI -->|1. POST credentials| AuthRoute
    AuthRoute -->|Returns JWT Bearer| UI
    UI -->|2. Multipart Form Upload| DocRoute
    DocRoute -->|Write bytes| StorageSvc
    StorageSvc -->|Save file| Uploads
    DocRoute -->|SHA-256 & Metadata| SQLite

    %% Processing Flow
    DocRoute -->|3. Enqueue parsing job| Redis
    Redis -->|Dispatch task| CeleryWorker
    DocRoute -.->|Offline fallback| AsyncFallback
    CeleryWorker --> DocProc
    AsyncFallback --> DocProc
    DocProc -->|Read document| Uploads
    DocProc -->|Save SourceAnchors| SQLite

    %% Extraction Flow
    UI -->|4. Trigger Extraction| DocRoute
    DocRoute -->|Dispatch extraction| CeleryWorker
    CeleryWorker --> ReqExt
    AsyncFallback --> ReqExt
    ReqExt -->|5. Prompt with Document Text| Gateway
    Gateway --> MockLLM
    Gateway --> OpenAILLM
    ReqExt -->|6. Save Requirements & AgentRun| SQLite

    %% Review Flow
    UI -->|7. Accept / Reject Requirement| ReqRoute
    ReqRoute -->|Update status & version snapshot| SQLite
    ReqRoute -->|Append audit event| SQLite
    UI -->|8. View Audit Trail| AdminRoute
    AdminRoute -->|Query audit_events| SQLite
```

---

## 3. Mermaid Diagram: Intended Architecture vs. Actually Implemented

This diagram compares the **documented system** ([`PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md)) against the **actual implementation**:

```mermaid
graph TD
    classDef verified fill:#dcfce7,stroke:#16a34a,stroke-width:2px;
    classDef partial fill:#fef9c3,stroke:#ca8a04,stroke-width:2px;
    classDef unbuilt fill:#fee2e2,stroke:#dc2626,stroke-width:2px,stroke-dasharray: 5 5;
    classDef mock fill:#ede9fe,stroke:#7c3aed,stroke-width:2px;

    subgraph Ten_Agents [Documented 10-Agent Pipeline]
        A1[1. Document Intelligence Agent]:::partial
        A2[2. Requirements Analyst Agent]:::partial
        A3[3. Risk Analyst Agent]:::unbuilt
        A4[4. Test Design Agent]:::unbuilt
        A5[5. Traceability Analyst Agent]:::unbuilt
        A6[6. Evidence Reviewer Agent]:::unbuilt
        A7[7. Deviation & CAPA Agent]:::unbuilt
        A8[8. Report Generator Agent]:::unbuilt
        A9[9. Quality Gate Engine]:::unbuilt
        A10[10. Workflow Orchestrator]:::unbuilt
    end

    subgraph Data_Models [Database Models & Schemas]
        M_User[User & ProjectMembership]:::verified
        M_Project[Project & Config]:::verified
        M_Doc[SourceDocument & Anchors]:::verified
        M_Req[Requirement & Versions]:::verified
        M_Audit[AuditEvent & ChangeRecord]:::verified
        M_Risk[Risk & RiskVersion Models]:::partial
        M_Test[TestCase & Versions Models]:::partial
        M_Exec[Execution & Evidence Models]:::partial
        M_Trace[TraceLink Model]:::partial
        M_Dev[Deviation & CAPA Models]:::partial
        M_Qual[QualityFinding Model]:::partial
        M_Export[ExportRecord Model]:::partial
    end

    subgraph API_Endpoints [API v1 Endpoints]
        E_Auth[/api/v1/auth]:::verified
        E_Proj[/api/v1/projects]:::verified
        E_Doc[/api/v1/documents]:::partial
        E_Req[/api/v1/requirements]:::verified
        E_Audit[/api/v1/audit]:::partial
        E_Jobs[/api/v1/jobs]:::partial
        E_Risk[/api/v1/risks]:::unbuilt
        E_Test[/api/v1/test-cases]:::unbuilt
        E_Exec[/api/v1/executions]:::unbuilt
        E_Trace[/api/v1/traceability]:::unbuilt
        E_Dev[/api/v1/deviations]:::unbuilt
        E_Export[/api/v1/exports]:::unbuilt
    end

    subgraph Frontend_Pages [React 19 Frontend SPA]
        P_Login[Login Page]:::verified
        P_Dash[Dashboard Page]:::partial
        P_Proj[Project List Page]:::verified
        P_Doc[Document Library Page]:::verified
        P_Req[Requirements Workbench Page]:::verified
        P_Audit[Audit Trail Page]:::verified
        P_RTM[Traceability Matrix Page]:::mock
        P_Export[Export Center Page]:::mock
        P_Risk[Risk Workbench Page]:::unbuilt
        P_Test[Test Protocols Page]:::unbuilt
        P_Exec[Execution / Evidence Page]:::unbuilt
        P_Dev[Deviations / CAPA Page]:::unbuilt
    end

    %% Legend
    subgraph Legend [Legend & Verification Key]
        L1[VERIFIED: Code Exists & Tested]:::verified
        L2[PARTIAL: Code Exists, Untested / Defective]:::partial
        L3[MOCK: Frontend UI Placeholder / Fake Data]:::mock
        L4[UNBUILT: No Backend Routes, Workers, or UI]:::unbuilt
    end
```

---

## 4. End-to-End Execution Trace: Document Ingestion & Requirements Extraction

Below is the verified end-to-end execution flow through the codebase:

```mermaid
sequenceDiagram
    autonumber
    actor User as CSV Validation Engineer
    participant FE as React Frontend (SPA)
    participant API as FastAPI Backend (/api/v1)
    participant DB as SQLite / PostgreSQL Database
    participant Storage as File Storage (Local / S3)
    participant Celery as Celery Task Queue
    participant Parser as document_parser.py
    participant LLM as AI Gateway (Mock / OpenAI)

    %% Step 1: Upload
    User->>FE: Select file (e.g. URS_CDS_4.2.txt) & click Upload
    FE->>API: POST /projects/{id}/documents/upload (multipart/form-data)
    Note over API: Validates file extension & size (<=50MB)<br>Computes SHA-256 checksum<br>Checks duplicate hash in project
    API->>Storage: upload(storage_key, data)
    Storage-->>API: storage_key (UUID-based path)
    API->>DB: INSERT INTO source_documents (status='uploaded')
    API->>DB: INSERT INTO workflow_jobs (job_type='process_document', status='queued')
    API->>DB: INSERT INTO audit_events (event_type='document.uploaded')
    API->>Celery: process_document_task.delay(doc_id, job_id)
    API-->>FE: HTTP 202 Accepted {job_id, status: 'queued'}

    %% Step 2: Background Document Parsing
    Celery->>Parser: process_document(doc_id, job_id)
    Parser->>Storage: download(storage_key)
    Storage-->>Parser: raw file bytes
    Parser->>Parser: parse_document(data, ext)
    Note over Parser: Splits paragraphs & headings<br>Generates spatial SourceAnchor dicts
    Parser->>DB: INSERT INTO source_anchors
    Parser->>DB: UPDATE source_documents SET status='parsed', page_count=X
    Parser->>DB: UPDATE workflow_jobs SET status='complete'

    %% Step 3: Trigger Requirements Extraction
    User->>FE: Click "Extract Requirements"
    FE->>API: POST /projects/{id}/documents/{doc_id}/extract-requirements
    API->>DB: INSERT INTO workflow_jobs (job_type='extract_requirements', status='queued')
    API->>Celery: extract_requirements_task.delay(doc_id, project_id, job_id)
    API-->>FE: HTTP 200 OK {job_id, status: 'queued'}

    %% Step 4: AI Extraction Execution
    Celery->>API: extract_requirements(doc_id, project_id, job_id)
    API->>Storage: download(storage_key)
    API->>DB: INSERT INTO agent_runs (agent_name='requirements_analyst', status='running')
    API->>LLM: complete(LLMRequest with SYSTEM_PROMPT + doc_text)
    LLM-->>API: LLMResponse {content: JSON, input_tokens, output_tokens, cost}
    Note over API: Runs json.loads(content)<br>Updates agent_run record
    loop For each requirement in JSON
        API->>DB: INSERT INTO requirements (req_id, statement, category, flags, status='draft')
        API->>DB: INSERT INTO requirement_versions (version_number=1, snapshot)
    end
    API->>DB: UPDATE workflow_jobs SET status='complete'

    %% Step 5: Human-in-the-Loop Review
    User->>FE: Open Requirements Workbench
    FE->>API: GET /projects/{id}/requirements
    API->>DB: SELECT * FROM requirements WHERE project_id = X
    DB-->>API: List of requirements
    API-->>FE: PaginatedResponse[RequirementResponse]
    User->>FE: Click "Accept" on REQ-001 & enter review rationale
    FE->>API: POST /projects/{id}/requirements/{req_id}/accept {review_notes}
    Note over API: Checks project membership<br>Verifies user != 'auditor'
    API->>DB: UPDATE requirements SET status='accepted', reviewed_by_id=user.id, current_version=2
    API->>DB: INSERT INTO requirement_versions (version_number=2, reason='Status changed to accepted')
    API->>DB: INSERT INTO audit_events (event_type='requirement.accepted')
    API-->>FE: HTTP 200 OK (Updated requirement)
```

---

## 5. Architectural Deficiencies & Inconsistencies

1. **Missing Workflow Orchestrator**:
   - `PLATFORM_MEETING_GUIDE.md` Section 5 describes an autonomous coordinator agent (*Agent 10: `workflow_orchestrator`*) that pauses execution in `waiting_for_human` status and resumes downstream risk generation upon approval.
   - In reality, **no orchestrator exists**. The backend only provides disconnected manual endpoints for document upload and requirement extraction.
2. **Deterministic Quality Gate Absolutes**:
   - Section 1.3 of the guide emphasizes *Deterministic Quality Gates* that calculate coverage metrics, risk priority, and release blocks.
   - In reality, **`quality.py` defines the model `QualityFinding`, but zero deterministic rules, checks, or evaluation routines exist in code**.
3. **Database Migration Disconnect**:
   - `docker-compose.yml` configures PostgreSQL 16. However, `app/main.py` contains:
     ```python
     if settings.DATABASE_URL.startswith("sqlite"):
         async with engine.begin() as conn:
             await conn.run_sync(Base.metadata.create_all)
     ```
   - Because `DATABASE_URL` starts with `postgresql+asyncpg` in Docker, `create_all` does not run, and since Alembic has no migration files, PostgreSQL starts with **zero tables**.
4. **Client-Side Data Fabrication**:
   - `frontend/src/pages/Traceability/TraceabilityMatrix.tsx` renders a table with columns: `Requirement ID`, `URS Statement`, `Category`, `Risk Item (FMEA)`, `Test Protocol (OQ/PQ)`.
   - Because no backend API exists for risks or trace links, the JSX synthesizes fake strings:
     ```tsx
     <span className="font-mono text-xs">RSK-{(idx + 1).toString().padStart(3, '0')}</span>
     <span className="font-mono text-xs">OQ-{(idx + 1).toString().padStart(3, '0')}</span>
     ```
   - This gives a completely false visual impression of a functioning Traceability Matrix.
5. **Simulated Document Downloads**:
   - `frontend/src/pages/Export/ExportPackage.tsx` renders buttons for downloading URS (DOCX/PDF), RTM (XLSX), Audit Trail (CSV), and VSR (PDF).
   - Clicking any button executes:
     ```tsx
     const handleDownload = (id: string) => {
       setDownloading(id);
       setTimeout(() => {
         setDownloading(null);
         alert(`Package deliverable generated and digitally timestamped under project ${projectId}.`);
       }, 1200);
     };
     ```
   - No file is requested, compiled, or downloaded.
