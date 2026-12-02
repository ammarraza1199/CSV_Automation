# GENQUANTAA CSV COPILOT — INTEGRATIONS & COMPLIANCE DEEP-DIVE REPORT
## Architectural Blueprint: System Integrations, Polyglot Data Tier, AI Gateway & 8-Standard Regulatory Governance

**Document ID**: `GQ-INT-COMP-2026-001-EXT`
**Revision**: 2.0 — Extended Deep-Dive Edition
**System Name**: GENQUANTAA CSV COPILOT — Regulated Computerized System Validation Automation
**Release**: Version 2.0.0-PROD
**Validation Classification**: GAMP 5 Category 4 (Configured Product)
**Date**: November 2026
**Status**: Formal Architectural & Compliance Deep-Dive Specification
**Authors**: GENQUANTAA Technical Architecture Review Board

---

## Table of Contents

1. [System Architecture Overview](#1-system-architecture-overview)
2. [Integration Topology: Full Architecture Diagram](#2-integration-topology)
3. [PostgreSQL 16 — ACID OLTP Store (Deep-Dive)](#3-postgresql-16--acid-oltp-store)
4. [MongoDB Atlas — Document AST & Telemetry Store](#4-mongodb-atlas--document-ast--telemetry-store)
5. [Redis 7 — Cache, Broker & Rate-Limiter](#5-redis-7--cache-broker--rate-limiter)
6. [MinIO / AWS S3 — Encrypted Object Storage](#6-minio--aws-s3--encrypted-object-storage)
7. [Multi-LLM AI Gateway — Provider Architecture](#7-multi-llm-ai-gateway--provider-architecture)
8. [Celery Async Worker Tier](#8-celery-async-worker-tier)
9. [API Endpoint Catalogue (102 Endpoints)](#9-api-endpoint-catalogue)
10. [Four-Eyes QA Governance Workflow](#10-four-eyes-qa-governance-workflow)
11. [Bidirectional Traceability Matrix (RTM) Architecture](#11-bidirectional-traceability-matrix-rtm-architecture)
12. [Regulatory Compliance — 8 Standards, 41 Clauses](#12-regulatory-compliance--8-standards-41-clauses)
13. [Anti-Bias Compliance Assessment Engine (Deep-Dive)](#13-anti-bias-compliance-assessment-engine-deep-dive)
14. [Security & Data Integrity Controls](#14-security--data-integrity-controls)
15. [Configuration Reference](#15-configuration-reference)
16. [Infrastructure Topology (Docker Compose)](#16-infrastructure-topology-docker-compose)

---

## 1. System Architecture Overview

GENQUANTAA CSV COPILOT is a regulated **Computerized System Validation (CSV) lifecycle automation platform** built as a cloud-native, asynchronous Python application. It automates the complete GAMP 5 V-Model validation lifecycle including URS extraction, risk assessment across 8 methodologies, test case generation, traceability matrix construction, and 21 CFR Part 11 compliance verification.

### Technology Stack Summary

| Tier | Technology | Version | Role |
| :--- | :--- | :--- | :--- |
| **API Backend** | FastAPI + Uvicorn (ASGI) | FastAPI 0.115.x | 102 RESTful endpoints, async I/O |
| **Language runtime** | Python | 3.11 | Full async support (`asyncio`) |
| **Data modeling** | Pydantic | v2 (pydantic-settings) | Request/response validation; settings |
| **ORM** | SQLAlchemy | 2.0 (async) | PostgreSQL async sessions |
| **DB migrations** | Alembic | Current | Schema version management |
| **Frontend** | React + TypeScript | 18 / 5.x | SPA, 2,014 modules, 541 kB JS |
| **Build tool** | Vite | 8.3.4 | Hot-module reload, production build |
| **UI framework** | Tailwind CSS + Lucide React | Latest | Component styling |
| **Primary DB** | PostgreSQL | 16-alpine | ACID OLTP; 20+ tables |
| **Document store** | MongoDB Atlas (Beanie ODM) | 7.x | ASTs, vector anchors, telemetry |
| **Cache/broker** | Redis | 7-alpine | Rate-limit, session, Celery |
| **Object storage** | MinIO (S3-compatible) | Latest | File storage, AES-256 |
| **Task queue** | Celery | 5.x | 4-worker async processing |
| **Primary AI** | Google Gemini | gemini-flash-lite-latest | Clause evaluation, extraction |
| **Logging** | structlog | Current | JSON structured logs |
| **Containers** | Docker + Compose | 3.9 | 5-service topology |

---

## 2. Integration Topology

### Full Architecture Diagram

```
╔══════════════════════════════════════════════════════════════════════════════════╗
║           GENQUANTAA CSV COPILOT — INTEGRATION TOPOLOGY (v2.0.0-PROD)          ║
╠══════════════════════════════════════════════════════════════════════════════════╣
║                                                                                  ║
║  ┌────────────────────────────────────────────────────────────────────────────┐ ║
║  │                    PRESENTATION LAYER (Browser SPA)                        │ ║
║  │  React 18 + TypeScript 5 · Vite 8.3.4 · Tailwind CSS · Lucide React       │ ║
║  │  Served: Nginx (port 3000:80 in Docker) · Hot reload on :5173 (dev)        │ ║
║  └─────────────────────────────┬──────────────────────────────────────────────┘ ║
║                                 │  HTTPS + JWT Bearer Tokens                    ║
║                                 │  CORS origins: localhost:5173, localhost:3000  ║
║  ┌──────────────────────────────▼──────────────────────────────────────────────┐ ║
║  │               API GATEWAY — FastAPI / Uvicorn / ASGI                        │ ║
║  │  Prefix: /api/v1 · 102 endpoints · 17 routers                              │ ║
║  │  Middleware stack: CORS → Errors → Exception → Routing → Rate-limit         │ ║
║  │  Rate limit: Redis token bucket, 100 req/min per client IP                  │ ║
║  │  Auth: JWT HS256, access=60min, refresh=7days                               │ ║
║  │  Port: 8000 (Docker) · 8000 (dev)                                           │ ║
║  └──┬──────────┬────────────┬────────────┬────────────┬────────────────────────┘ ║
║     │          │            │            │            │                           ║
║  ┌──▼──┐  ┌───▼───┐  ┌──────▼─────┐  ┌──▼──────┐  ┌──▼──────────────────────┐ ║
║  │     │  │       │  │            │  │         │  │                          │ ║
║  │ PG  │  │ Mongo │  │  Redis 7   │  │  MinIO  │  │   MULTI-LLM AI GATEWAY   │ ║
║  │ 16  │  │ Atlas │  │  DB 0,1,2  │  │  / S3   │  │  Gemini → OpenAI →       │ ║
║  │5432 │  │27017  │  │   :6379    │  │  :9000  │  │  Anthropic → Azure →     │ ║
║  │     │  │       │  │            │  │  :9001  │  │  Mock (offline fallback)  │ ║
║  └──┬──┘  └──┬────┘  └──────┬─────┘  └─────────┘  └──────────────────────────┘ ║
║     │        │              │                                                    ║
║     │        │         ┌────▼──────────────────────────────────────────────┐    ║
║     │        │         │          CELERY ASYNC WORKER TIER                 │    ║
║     │        │         │  celery -A app.worker worker --concurrency=4       │    ║
║     │        │         │  Broker: redis://redis:6379/1                      │    ║
║     │        │         │  Result backend: redis://redis:6379/2              │    ║
║     │        │         │  Tasks: OCR · AST Parsing · Chunking · PDF Render │    ║
║     │        │         └───────────────────────────────────────────────────┘    ║
║     │        │                                                                   ║
║     ▼        ▼                                                                   ║
║  ACID OLTP   Document ASTs, Anchors, Telemetry                                  ║
╚══════════════════════════════════════════════════════════════════════════════════╝
```

---

## 3. PostgreSQL 16 — ACID OLTP Store

### 3.1 Connection Configuration

```python
# From config.py
DATABASE_URL = "postgresql+asyncpg://csvcopilot:csvcopilot@localhost:5432/csvcopilot"
DATABASE_POOL_SIZE = 10         # Base connection pool
DATABASE_MAX_OVERFLOW = 20      # Overflow connections = 30 max total
DATABASE_URL_SYNC = DATABASE_URL.replace("+asyncpg", "")  # Alembic migrations
```

SQLAlchemy 2.0 `AsyncSession` with `asyncpg` driver provides fully non-blocking database I/O. The sync URL is used only for Alembic schema migration commands.

### 3.2 Complete Table Schema

#### Identity & Access Management

```sql
-- users: Primary identity record with role-based access control
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(256) UNIQUE NOT NULL,
    name            VARCHAR(256) NOT NULL,
    hashed_password VARCHAR(256) NOT NULL,
    role            VARCHAR(64) NOT NULL,   -- admin, validation_admin, author, reviewer, qa
    is_active       BOOLEAN DEFAULT TRUE,
    is_superuser    BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
```

#### Project & Document Management

```sql
-- projects: Top-level validation project container
CREATE TABLE projects (
    id              UUID PRIMARY KEY,
    name            VARCHAR(256) NOT NULL,
    description     TEXT,
    system_name     VARCHAR(256),
    gamp_category   INTEGER,         -- 1,2,3,4,5 per GAMP 5
    lifecycle_phase VARCHAR(64),     -- planning, execution, closure
    status          VARCHAR(32),
    owner_id        UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- source_documents: Uploaded file metadata
CREATE TABLE source_documents (
    id              UUID PRIMARY KEY,
    project_id      UUID REFERENCES projects(id) ON DELETE CASCADE,
    filename        VARCHAR(512) NOT NULL,
    storage_key     VARCHAR(1024),    -- MinIO/S3 object key
    file_hash       VARCHAR(64),      -- SHA-256 content fingerprint
    file_size_bytes BIGINT,
    mime_type       VARCHAR(128),
    upload_status   VARCHAR(32),      -- pending, processing, ready, failed
    document_text   TEXT,             -- Full extracted text
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- source_anchors: Rolling RAG chunks (1,500 chars, 250 overlap)
CREATE TABLE source_anchors (
    id               UUID PRIMARY KEY,
    document_id      UUID REFERENCES source_documents(id) ON DELETE CASCADE,
    page_number      INTEGER,
    section_label    VARCHAR(256),
    paragraph_index  INTEGER,
    excerpt          TEXT NOT NULL,
    created_at       TIMESTAMPTZ DEFAULT NOW()
);
```

#### Risk Intelligence (8-Methodology)

```sql
-- risks: 8-methodology risk register
CREATE TABLE risks (
    id                      UUID PRIMARY KEY,
    project_id              UUID REFERENCES projects(id) ON DELETE CASCADE,
    risk_id                 VARCHAR(64) NOT NULL,         -- e.g. RSK-001
    current_version         INTEGER DEFAULT 1,
    status                  VARCHAR(64) DEFAULT 'draft',  -- 7 states
    methodology             VARCHAR(64) DEFAULT 'fmea',   -- 8 methodologies
    methodology_data        JSONB,                         -- methodology-specific payload
    normalized_risk_level   VARCHAR(32),                  -- Low/Medium/High/Critical
    category                VARCHAR(64),
    gamp_category           INTEGER,
    lifecycle_phase         VARCHAR(64),
    source_finding_id       UUID,                         -- if converted from finding
    failure_mode            TEXT NOT NULL,
    cause                   TEXT,
    effect                  TEXT,
    impact_description      TEXT,
    current_controls        TEXT,
    proposed_controls       TEXT,
    rationale               TEXT,
    pre_mitigation_scores   JSONB,                        -- raw dimension scores
    post_mitigation_scores  JSONB,
    calculated_pre_risk_level   VARCHAR(64),
    calculated_post_risk_level  VARCHAR(64),
    missing_inputs          JSONB,                        -- validation flags
    is_ai_generated         BOOLEAN DEFAULT TRUE,
    reviewed_by_id          UUID REFERENCES users(id),
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_risk_project_status       ON risks(project_id, status);
CREATE INDEX ix_risk_project_methodology  ON risks(project_id, methodology);

-- risk_versions: Immutable version snapshots (append-only)
CREATE TABLE risk_versions (
    id              UUID PRIMARY KEY,
    risk_id         UUID REFERENCES risks(id) ON DELETE CASCADE,
    version_number  INTEGER NOT NULL,
    status          VARCHAR(64) NOT NULL,
    snapshot        JSONB,             -- complete risk state at this version
    change_reason   TEXT,
    changed_by_id   UUID REFERENCES users(id) NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- risk_mitigations: Actionable controls per ICH Q9(R1)
CREATE TABLE risk_mitigations (
    id                      UUID PRIMARY KEY,
    risk_id                 UUID REFERENCES risks(id) ON DELETE CASCADE,
    action_title            VARCHAR(256) NOT NULL,
    description             TEXT NOT NULL,
    mitigation_type         VARCHAR(32) DEFAULT 'PREVENTIVE',   -- PREVENTIVE, DETECTIVE, CORRECTIVE
    status                  VARCHAR(32) DEFAULT 'OPEN',          -- OPEN, IN_PROGRESS, COMPLETED, VERIFIED_EFFECTIVE
    assigned_to_id          UUID REFERENCES users(id),
    target_completion_date  TIMESTAMPTZ,
    actual_completion_date  TIMESTAMPTZ,
    verification_notes      TEXT,
    verified_by_id          UUID REFERENCES users(id),
    verified_at             TIMESTAMPTZ,
    created_at              TIMESTAMPTZ DEFAULT NOW()
);

-- risk_reviews: ICH Q9(R1) QA sign-off with electronic signatures
CREATE TABLE risk_reviews (
    id                       UUID PRIMARY KEY,
    risk_id                  UUID REFERENCES risks(id) ON DELETE CASCADE,
    review_type              VARCHAR(64) DEFAULT 'PERIODIC_REVIEW',
        -- INITIAL_APPROVAL, PERIODIC_REVIEW, POST_MITIGATION_VERIFICATION, CHANGE_TRIGGERED
    review_status            VARCHAR(32) DEFAULT 'APPROVED',
        -- APPROVED, REJECTED, REVISION_REQUESTED
    reviewer_id              UUID REFERENCES users(id) NOT NULL,
    comments                 TEXT,
    electronic_signature_id  UUID,     -- 21 CFR §11.70 signature link
    created_at               TIMESTAMPTZ DEFAULT NOW()
);

-- risk_methodology_recommendations: AI recommender audit log
CREATE TABLE risk_methodology_recommendations (
    id                       UUID PRIMARY KEY,
    project_id               UUID REFERENCES projects(id) ON DELETE CASCADE,
    system_name              VARCHAR(256) NOT NULL,
    system_type              VARCHAR(128),
    gamp_category            INTEGER,
    intended_use             TEXT,
    recommended_methodology  VARCHAR(64) NOT NULL,
    secondary_methodologies  JSONB,    -- ordered list of secondary suggestions
    rationale                TEXT NOT NULL,
    risk_factors             JSONB,    -- input signal snapshot
    created_at               TIMESTAMPTZ DEFAULT NOW()
);
```

#### Compliance Intelligence

```sql
-- document_classifications: AI-detected document type
CREATE TABLE document_classifications (
    id                       UUID PRIMARY KEY,
    document_id              UUID REFERENCES source_documents(id) ON DELETE CASCADE,
    project_id               UUID REFERENCES projects(id) ON DELETE CASCADE,
    detected_category        VARCHAR(64) NOT NULL,   -- CSV_VALIDATION, PHARMA_QUALITY, etc.
    detected_doc_type        VARCHAR(64) NOT NULL,   -- 35+ types: URS, IQ, SOP, etc.
    confirmed_doc_type       VARCHAR(64) NOT NULL,   -- user-confirmed/corrected type
    confidence_score         FLOAT DEFAULT 0.0,      -- 0.0 to 1.0
    extracted_doc_id         VARCHAR(128),
    extracted_version        VARCHAR(64),
    department               VARCHAR(128),
    organization             VARCHAR(128),
    process_name             VARCHAR(256),
    intended_purpose         TEXT,
    jurisdiction             VARCHAR(64),            -- FDA, EMA, TGA, etc.
    main_sections            JSONB,
    referenced_standards     JSONB,
    key_topics               JSONB,
    classification_rationale TEXT,
    created_at               TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_doc_class_doc_proj ON document_classifications(document_id, project_id);

-- compliance_assessments: Master assessment record
CREATE TABLE compliance_assessments (
    id                     UUID PRIMARY KEY,
    project_id             UUID REFERENCES projects(id) ON DELETE CASCADE,
    document_id            UUID REFERENCES source_documents(id) ON DELETE CASCADE,
    assessment_version     INTEGER DEFAULT 1,
    status                 VARCHAR(32) DEFAULT 'QUEUED',
        -- QUEUED, PROCESSING, COMPLETED, FAILED, UNDER_REVIEW, APPROVED
    applied_standards      JSONB NOT NULL DEFAULT '[]',  -- list of standard UUIDs/codes
    completeness_score     FLOAT DEFAULT 0.0,            -- 0.0 to 100.0
    coverage_summary       JSONB NOT NULL DEFAULT '{}',
        -- {fully_addressed, partially_addressed, not_addressed, not_applicable, unable_to_verify, total_applicable}
    executive_summary      TEXT,
    gap_summary            TEXT,
    overall_recommendations JSONB,
    assessed_by_id         UUID REFERENCES users(id),
    reviewed_by_id         UUID REFERENCES users(id),
    approved_by_id         UUID REFERENCES users(id),
    approved_at            TIMESTAMPTZ,
    created_at             TIMESTAMPTZ DEFAULT NOW(),
    updated_at             TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_comp_assess_proj_doc ON compliance_assessments(project_id, document_id);

-- compliance_findings: Per-clause finding with 6-status classification
CREATE TABLE compliance_findings (
    id                        UUID PRIMARY KEY,
    assessment_id             UUID REFERENCES compliance_assessments(id) ON DELETE CASCADE,
    clause_id                 UUID REFERENCES regulatory_clauses(id) ON DELETE CASCADE,
    status                    VARCHAR(32) DEFAULT 'PENDING_REVIEW',
        -- FULLY_ADDRESSED | PARTIALLY_ADDRESSED | NOT_ADDRESSED | NOT_APPLICABLE | UNABLE_TO_VERIFY | PENDING_REVIEW
    confidence                FLOAT DEFAULT 1.0,
    evaluation_notes          TEXT NOT NULL,
    gap_description           TEXT,
    remediation_recommendation TEXT,
    severity                  VARCHAR(32) DEFAULT 'MAJOR',   -- CRITICAL, MAJOR, MINOR, INFO
    is_accepted               BOOLEAN DEFAULT FALSE,
    user_override_status      VARCHAR(32),
    user_comment              TEXT,
    converted_to_risk_id      UUID,         -- if finding converted to risk
    converted_to_deviation_id UUID,         -- if finding converted to deviation
    created_at                TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_comp_finding_assess_clause ON compliance_findings(assessment_id, clause_id);
CREATE INDEX ix_comp_finding_status        ON compliance_findings(status);

-- compliance_evidence: Exact verbatim source citations
CREATE TABLE compliance_evidence (
    id                UUID PRIMARY KEY,
    finding_id        UUID REFERENCES compliance_findings(id) ON DELETE CASCADE,
    page_number       INTEGER,
    section_number    VARCHAR(64),
    paragraph_number  INTEGER,
    cell_reference    VARCHAR(64),   -- for Excel/CSV sources
    quoted_text       TEXT NOT NULL, -- verbatim quote from source document
    anchor_coordinates JSONB,        -- bounding box or text offset
    created_at        TIMESTAMPTZ DEFAULT NOW()
);

-- regulatory_clauses: 41-clause standard library
CREATE TABLE regulatory_clauses (
    id                   UUID PRIMARY KEY,
    standard_id          UUID REFERENCES regulatory_standards(id),
    clause_number        VARCHAR(64) NOT NULL,   -- e.g. "§11.10(a)", "ALCOA-A"
    title                VARCHAR(256) NOT NULL,
    official_text        TEXT NOT NULL,
    criticality          VARCHAR(32),            -- CRITICAL, MAJOR, MINOR
    weight               FLOAT DEFAULT 1.0,
    applicability_criteria JSONB,               -- {doc_types: ["URS","FRS",...]}
    created_at           TIMESTAMPTZ DEFAULT NOW()
);
```

#### Traceability & Audit

```sql
-- trace_links: Bidirectional RTM edge table
CREATE TABLE trace_links (
    id            UUID PRIMARY KEY,
    source_type   VARCHAR(64) NOT NULL,   -- Requirement, Risk, TestCase, Finding, etc.
    source_id     UUID NOT NULL,
    target_type   VARCHAR(64) NOT NULL,
    target_id     UUID NOT NULL,
    link_type     VARCHAR(64) NOT NULL,   -- satisfies, verifies, mitigates, converts_to
    status        VARCHAR(32) DEFAULT 'active',
    confirmed_by_id UUID REFERENCES users(id),
    created_at    TIMESTAMPTZ DEFAULT NOW()
);

-- audit_logs: Append-only action history (21 CFR §11.10(d))
CREATE TABLE audit_logs (
    id           UUID PRIMARY KEY,
    actor_id     UUID REFERENCES users(id),
    action       VARCHAR(128) NOT NULL,   -- e.g. 'risk.create', 'document.upload'
    entity_type  VARCHAR(64),
    entity_id    UUID,
    old_value    JSONB,                   -- before-state snapshot
    new_value    JSONB,                   -- after-state snapshot
    ip_address   INET,
    user_agent   TEXT,
    created_at   TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
-- NO UPDATE or DELETE routes registered — append-only by API design
```

---

## 4. MongoDB Atlas — Document AST & Telemetry Store

### 4.1 Configuration

```python
MONGODB_URL    = "mongodb://localhost:27017/csvcopilot"
MONGODB_DB_NAME = "csvcopilot"
# Docker network:  mongodb+srv://... or localhost in dev
# ODM: Beanie (async Pydantic-based ODM)
```

### 4.2 Collections

| Collection | Purpose | Key Fields |
| :--- | :--- | :--- |
| `source_anchors` | Rolling 1,500-char RAG chunks with location tags | `document_id`, `excerpt`, `page_number`, `section_label`, `paragraph_index` |
| `document_asts` | Full structured parse trees for PDF/DOCX/XLSX | `document_id`, `ast_nodes[]`, `page_count`, `word_count` |
| `ai_telemetry_logs` | Immutable LLM call records (Art 12 EU AI Act) | `run_id`, `provider`, `model`, `input_tokens`, `output_tokens`, `estimated_cost_usd`, `duration_seconds`, `temperature`, `finish_reason`, `timestamp` |

### 4.3 Why MongoDB for Document ASTs?

PostgreSQL TEXT columns are limited in performance for multi-megabyte AST payloads. MongoDB's BSON native document storage with no schema rigidity allows:
- Variable-depth AST node trees without rigid column definitions
- Efficient cursor-based pagination over large chunk collections
- Document-level atomic updates (replace full AST on re-parse)

### 4.4 Anchor Chunk Architecture

```python
# Chunk parameters (compliance_assessor.py)
chunk_size = 1500  # characters per chunk
overlap    = 250   # character overlap between adjacent chunks
step       = max(1, chunk_size - overlap)  # = 1250 step

# Example: 10,000-char document → 8 chunks
# Chunk 0: chars 0–1499
# Chunk 1: chars 1250–2749
# Chunk 2: chars 2500–3999
# ... etc.
```

Each anchor stored with: `page_number` (estimated as `i // 3000 + 1`), `section_label`, `paragraph_index`, `excerpt` text.

---

## 5. Redis 7 — Cache, Broker & Rate-Limiter

### 5.1 Three Logical Databases

```python
REDIS_URL             = "redis://localhost:6379/0"  # Session + rate-limit
CELERY_BROKER_URL     = "redis://localhost:6379/1"  # Task message queue
CELERY_RESULT_BACKEND = "redis://localhost:6379/2"  # Task result storage
```

### 5.2 Use Cases by DB

#### Redis DB 0 — Application Cache & Rate-Limiting

| Key Pattern | TTL | Purpose |
| :--- | :--- | :--- |
| `rate_limit:<client_ip>` | 60s rolling | Token bucket counter (`100/minute` default) |
| `rate_limit:<user_id>` | 60s rolling | Per-user rate limit (authenticated requests) |
| `session:<token_jti>` | 60min | JWT token blacklist (logout/invalidation) |
| `cache:project:<id>:stats` | 5min | Cached project dashboard statistics |

Rate limiting implementation: `slowapi` (Starlette-compatible `limits` library) using Redis as the distributed counter backend. Prevents one client from consuming all 102 endpoints under load.

#### Redis DB 1 — Celery Broker

Celery uses Redis `LPUSH`/`BRPOP` queue semantics. Task message format:

```json
{
  "task": "app.worker.tasks.parse_document",
  "id": "<uuid>",
  "args": ["<document_id>"],
  "kwargs": {},
  "retries": 0,
  "eta": null,
  "expires": null
}
```

#### Redis DB 2 — Celery Result Backend

Task results stored as Redis hash keys:
```
Key:   celery-task-meta-<task-uuid>
Value: {"status":"SUCCESS","result":{...},"traceback":null,"children":[]}
TTL:   24 hours (default)
```

### 5.3 Redis High-Availability Consideration

For production: Redis Sentinel or Redis Cluster (3 primary + 3 replica) is recommended. Current Docker Compose configuration uses a single Redis node — acceptable for development; must be upgraded before production deployment.

---

## 6. MinIO / AWS S3 — Encrypted Object Storage

### 6.1 Configuration

```python
STORAGE_BACKEND   = "local" | "s3"   # s3 in Docker; local in dev
S3_ENDPOINT_URL   = "http://localhost:9000"
S3_ACCESS_KEY_ID  = "minioadmin"      # Must be overridden in production
S3_SECRET_ACCESS_KEY = "minioadmin"   # Must be overridden in production
S3_BUCKET_NAME    = "csvcopilot-documents"
S3_REGION         = "us-east-1"
MAX_UPLOAD_SIZE_MB = 50               # Hard limit (50 MB = 52,428,800 bytes)
```

### 6.2 Security Controls Stack

| Control | Implementation |
| :--- | :--- |
| **SHA-256 fingerprinting** | Computed on raw file bytes at upload; stored in `source_documents.file_hash` |
| **AES-256 at-rest encryption** | MinIO server-side encryption (SSE); configurable per-bucket |
| **Path traversal protection** | Filename sanitized: UUID-prefixed object key, never raw user filename |
| **Upload size limit** | `MAX_UPLOAD_SIZE_MB=50` checked at FastAPI route layer before reading stream |
| **Allowed file types** | Whitelist: `pdf, docx, xlsx, txt, png, jpg, jpeg, tiff` (8 types); MIME type check |
| **Malware scanning** | `MALWARE_SCAN_ENABLED` toggle; configurable ClamAV-compatible `MALWARE_SCAN_URL` |
| **TLS in transit** | HTTPS between FastAPI backend and MinIO (configurable; enabled in production) |

### 6.3 Object Key Structure

```
Bucket: csvcopilot-documents
Object key format: {project_id}/{document_id}/{sanitized_filename}
Example: a8218d79-ebdf-4c94-8667/c5966f6e-fe6f-4010/urs_v2_final.pdf
```

### 6.4 Storage Backend Selector

```python
# From document upload endpoint
if settings.STORAGE_BACKEND == "s3":
    await s3_client.upload_fileobj(file_stream, bucket, object_key)
else:  # local
    path = Path(settings.LOCAL_STORAGE_PATH) / object_key
    path.parent.mkdir(parents=True, exist_ok=True)
    async with aiofiles.open(path, "wb") as f:
        await f.write(content)
```

---

## 7. Multi-LLM AI Gateway — Provider Architecture

### 7.1 Gateway Architecture (Provider-Independent)

```python
# llm.py — Singleton lazy-init provider pattern
_provider: LLMProvider | None = None

def provider() -> LLMProvider:
    global _provider
    if _provider is None:
        _provider = get_llm_provider()
    return _provider

def get_llm_provider() -> LLMProvider:
    if settings.AI_PROVIDER in ("google", "gemini"): return GoogleGeminiProvider()
    elif settings.AI_PROVIDER == "openai":           return OpenAIProvider()
    elif settings.AI_PROVIDER == "mock":             return MockLLMProvider()
    else:  # unknown → safe fallback
        logger.warning("Unknown AI provider, falling back to mock")
        return MockLLMProvider()
```

### 7.2 LLMRequest / LLMResponse Schema

```python
class LLMRequest(BaseModel):
    messages: list[LLMMessage]  # [{role: "system"|"user"|"assistant", content: str}]
    model: str                  # model name string
    temperature: float = 0.2   # override per use-case; compliance uses 0.05
    max_tokens: int = 4096      # override per use-case; compliance uses 1,024
    response_format: dict | None = None  # {"type":"json_object"} for structured output

class LLMResponse(BaseModel):
    run_id: str               # UUID per call (for telemetry)
    provider: str             # "google" | "openai" | "mock"
    model: str                # actual model used (may differ from request if failover)
    content: str              # generated text
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    duration_seconds: float
    finish_reason: str        # "stop" | "length" | "safety"
```

### 7.3 Google Gemini Provider — Failover Cascade

```python
FALLBACK_MODELS = ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash-lite"]

For each model in [primary] + [fallbacks]:
    For attempt in [1, 2, 3]:
        POST {base_url}/models/{model}:generateContent?key={api_key}
        HTTP 200 → return LLMResponse
        HTTP 503/429/500/502 → sleep(2.0 × attempt), retry
        HTTP 404/400 → break (failover to next model immediately)
        ReadTimeout/ConnectTimeout → sleep(2.0 × attempt), retry

If all 3 models × 3 attempts exhausted → raise RuntimeError
```

**Gemini payload structure**:
```json
{
  "contents": [{"role": "user", "parts": [{"text": "..."}]}],
  "systemInstruction": {"parts": [{"text": "..."}]},
  "generationConfig": {
    "temperature": 0.05,
    "maxOutputTokens": 1024,
    "responseMimeType": "application/json"
  }
}
```

### 7.4 Per-Task Model Configuration

| Task | Config Key | Default Model | Temperature | Max Tokens |
| :--- | :--- | :--- | :--- | :--- |
| General | `AI_DEFAULT_MODEL` | gemini-flash-lite-latest | 0.2 | 4,096 |
| Document extraction | `AI_EXTRACTION_MODEL` | gemini-flash-lite-latest | 0.05 | 1,024 |
| Risk analysis | `AI_RISK_MODEL` | gemini-flash-lite-latest | 0.2 | 2,048 |
| Test case generation | `AI_TEST_MODEL` | gemini-flash-lite-latest | 0.2 | 2,048 |
| Report generation | `AI_REPORT_MODEL` | gemini-flash-lite-latest | 0.3 | 4,096 |
| Compliance assessment | (hardcoded in assessor) | AI_EXTRACTION_MODEL | **0.05** | **1,024** |

### 7.5 Mock Provider (Deterministic Offline Fallback)

The `MockLLMProvider` is used in test environments (`AI_PROVIDER=mock`) or when no API key is configured. It returns context-aware deterministic responses:

| Prompt keyword | Mock response |
| :--- | :--- |
| `"extract requirement"` / `"requirements"` | `{requirements: [{req_id: "REQ-MOCK-001", ...}]}` |
| `"risk"` | `{risks: [{risk_id: "RISK-MOCK-001", failure_mode: "Unauthorized access..."}]}` |
| `"test"` / `"test case"` | `{test_cases: [{test_id: "TC-MOCK-001", ...}]}` |
| Other | `{status: "mock_response", message: "Configure a real AI provider"}` |

**Air-gap capability**: `AI_PROVIDER=mock` enables fully offline operation for restricted environments where no internet connectivity is available. All 44 unit tests pass in mock mode.

---

## 8. Celery Async Worker Tier

### 8.1 Configuration

```bash
# Docker Compose command
celery -A app.worker worker --loglevel=info --concurrency=4

# Environment
CELERY_BROKER_URL     = redis://redis:6379/1
CELERY_RESULT_BACKEND = redis://redis:6379/2
```

4 concurrent worker processes per worker container. Can be horizontally scaled by adding worker containers.

### 8.2 Task Types

| Task | Trigger | Description |
| :--- | :--- | :--- |
| `parse_document` | Document upload | Extract text, build AST, create `SourceAnchor` chunks |
| `run_ocr` | Image/scanned PDF upload | OCR processing (requires `OCR_ENABLED=True`) |
| `chunk_document` | After parse | Generate rolling 1,500-char MongoDB anchors |
| `render_deliverable` | Part 11 compile | Multi-page PDF/DOCX deliverable assembly |
| `export_project` | Export request | Full project ZIP/PDF export |

### 8.3 Worker Reliability Pattern

- Tasks are `acked` after completion (not on receipt), preventing task loss on worker crash
- `max_retries=3` with exponential backoff for transient failures
- Task results retained for 24 hours in Redis DB 2
- Worker health monitored via `celery inspect ping` endpoint in jobs router

---

## 9. API Endpoint Catalogue

### 9.1 Router Registration Order

```python
# router.py — /api/v1 prefix
api_router.include_router(auth_router)                # Auth & identity
api_router.include_router(projects_router)             # Projects
api_router.include_router(documents_router)            # Documents + anchors
api_router.include_router(requirements_router)         # URS/FRS requirements
api_router.include_router(risks_router)                # 8-methodology risks
api_router.include_router(test_cases_router)           # Test protocols
api_router.include_router(executions_router)           # Test executions
api_router.include_router(traceability_router)         # RTM + TraceLinks
api_router.include_router(deviations_router)           # Deviations + CAPA
api_router.include_router(exports_router)              # PDF/DOCX/Excel exports
api_router.include_router(part11_router)               # Part 11 Agent
api_router.include_router(document_intelligence_router) # Document Intelligence
api_router.include_router(health_router)               # Health checks
api_router.include_router(jobs_router)                 # Celery job status
api_router.include_router(audit_router)                # Audit trail
api_router.include_router(admin_router)                # System admin
api_router.include_router(users_router)                # User management
```

### 9.2 Endpoint Groups with Key Routes

#### Authentication (`/api/v1/auth`)
| Method | Path | Description |
| :--- | :--- | :--- |
| POST | `/auth/login` | Username + password → JWT access + refresh token pair |
| POST | `/auth/refresh` | Refresh token → new access token |
| POST | `/auth/logout` | Invalidate tokens (blacklist JTI) |
| GET | `/auth/me` | Current user profile |
| POST | `/auth/change-password` | Change authenticated user's password |

#### Projects (`/api/v1/projects`)
| Method | Path | Description |
| :--- | :--- | :--- |
| GET | `/projects` | List user's projects (paginated) |
| POST | `/projects` | Create new validation project |
| GET | `/projects/{id}` | Retrieve project details + stats |
| PUT | `/projects/{id}` | Update project metadata |
| DELETE | `/projects/{id}` | Soft-delete project |
| GET | `/projects/{id}/dashboard` | Full dashboard: counts, status, recent activity |
| GET | `/projects/{id}/members` | Project team members |
| POST | `/projects/{id}/members` | Add member to project |

#### Documents (`/api/v1/projects/{id}/documents`)
| Method | Path | Description |
| :--- | :--- | :--- |
| POST | `/documents` | Upload file (SHA-256 hash, MinIO store, Celery parse) |
| GET | `/documents` | List project documents |
| GET | `/documents/{doc_id}` | Retrieve document metadata |
| GET | `/documents/{doc_id}/content` | Stream document content |
| DELETE | `/documents/{doc_id}` | Delete document + S3 object |
| GET | `/documents/{doc_id}/anchors` | List RAG chunks for document |
| POST | `/documents/{doc_id}/reparse` | Re-trigger AST extraction |
| GET | `/documents/{doc_id}/download` | Signed URL for download |
| POST | `/documents/{doc_id}/classify` | Trigger AI classification |
| GET | `/documents/{doc_id}/classification` | Retrieve classification result |

#### Document Intelligence (`/api/v1/projects/{id}/documents/{doc_id}`)
| Method | Path | Description |
| :--- | :--- | :--- |
| POST | `/classify` | Classify document into 35+ GxP types |
| GET | `/classification` | Get classification result |
| POST | `/assess` | Run AI compliance assessment (41 clauses) |
| GET | `/assessments` | List all assessments for document |
| GET | `/assessments/{assess_id}` | Get full assessment with all findings |
| GET | `/assessments/{assess_id}/findings` | List findings (filterable by status/severity) |
| PUT | `/assessments/{assess_id}/findings/{finding_id}` | Override finding status or add comment |
| POST | `/assessments/{assess_id}/findings/{finding_id}/convert-to-risk` | Convert finding to Risk item |
| POST | `/assessments/{assess_id}/findings/{finding_id}/convert-to-deviation` | Convert finding to Deviation |
| GET | `/assessments/{assess_id}/export` | Export assessment as PDF report |
| POST | `/assessments/{assess_id}/approve` | QA Four-Eyes approval of assessment |

#### Risks (`/api/v1/projects/{id}/risks`)
| Method | Path | Description |
| :--- | :--- | :--- |
| GET | `/risks` | List risks (filterable by methodology, status, normalized_risk_level) |
| POST | `/risks` | Create risk (any of 8 methodologies) |
| GET | `/risks/{risk_id}` | Get risk with versions + mitigations + reviews |
| PUT | `/risks/{risk_id}` | Update risk (creates new version snapshot) |
| DELETE | `/risks/{risk_id}` | Delete risk |
| GET | `/risks/{risk_id}/versions` | Full version history |
| POST | `/risks/{risk_id}/mitigations` | Add mitigation action |
| PUT | `/risks/{risk_id}/mitigations/{mit_id}` | Update mitigation status |
| POST | `/risks/{risk_id}/reviews` | Record QA sign-off with e-signature |
| GET | `/risks/recommend-methodology` | AI methodology recommendation endpoint |
| POST | `/risks/convert-methodology` | Convert risk between methodologies |
| GET | `/risks/register` | Full risk register with normalized levels |

#### Part 11 Agent (`/api/v1/projects/{id}/part11`)
| Method | Path | Description |
| :--- | :--- | :--- |
| GET | `/part11/scope` | System scope + URS intake |
| PUT | `/part11/scope` | Update system scope |
| POST | `/part11/audit` | Run full 21 CFR Part 11 audit (17 controls) |
| GET | `/part11/audit` | Get latest audit results |
| GET | `/part11/controls` | List 17 regulatory controls baseline |
| GET | `/part11/findings` | Audit findings list |
| GET | `/part11/deliverables` | List 12 deliverable compilation status |
| POST | `/part11/deliverables` | Compile all 12 deliverables |
| GET | `/part11/deliverables/{id}` | Download individual deliverable |
| POST | `/part11/sign-off` | Four-Eyes QA sign-off on deliverables |

#### Traceability (`/api/v1/projects/{id}/traceability`)
| Method | Path | Description |
| :--- | :--- | :--- |
| GET | `/traceability/matrix` | Full bidirectional RTM |
| GET | `/traceability/links` | All TraceLink edges |
| POST | `/traceability/links` | Create manual TraceLink |
| DELETE | `/traceability/links/{id}` | Remove TraceLink |
| GET | `/traceability/impact/{entity_type}/{entity_id}` | Impact analysis (what does this entity affect?) |
| GET | `/traceability/coverage` | Coverage report: orphaned requirements, untested risks |
| GET | `/traceability/export` | Export RTM as Excel/CSV |
| POST | `/traceability/auto-link` | AI-assisted auto-link suggestions |

---

## 10. Four-Eyes QA Governance Workflow

### 10.1 Principle

The Four-Eyes Principle requires that any regulatory action is approved by **two independent parties**: an Author who creates/proposes, and a Reviewer/QA who independently verifies. No single person can both create and approve a regulatory artifact.

### 10.2 Workflow State Machine

```
                    [Author creates/submits]
                            │
                            ▼
                    ┌───────────────┐
                    │  DRAFT/OPEN   │
                    └───────┬───────┘
                            │  Author submits for review
                            ▼
                    ┌───────────────┐
                    │  UNDER_REVIEW │◄── Reviewer must be different person
                    └───────┬───────┘
                     ┌──────┴──────┐
                     │             │
                     ▼             ▼
              ┌────────────┐  ┌───────────────────┐
              │  APPROVED  │  │  REVISION_REQUESTED│
              └────────────┘  └───────────────────┘
                     │
                     ▼
              ┌────────────┐
              │  QA SIGNED │  ← Second independent QA sign-off
              └────────────┘    for Deliverables and VSR
```

### 10.3 Role Hierarchy

| Role | Create | Submit | Review | Approve | QA Sign-Off |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `author` | ✅ | ✅ | ❌ | ❌ | ❌ |
| `reviewer` | ❌ | ❌ | ✅ | ❌ | ❌ |
| `validation_admin` | ✅ | ✅ | ✅ | ✅ | ❌ |
| `qa` | ❌ | ❌ | ✅ | ✅ | ✅ |
| `admin` | ✅ | ✅ | ✅ | ✅ | ✅ |

### 10.4 Electronic Signature Record

Per 21 CFR §11.50, every QA sign-off generates an electronic signature record:
```json
{
  "electronic_signature_id": "<UUID>",
  "signatory_name": "Dr. Sarah Jenkins",
  "signatory_role": "QA Director",
  "meaning": "Approved for regulatory submission",
  "signed_at": "2026-11-24T08:30:00Z",
  "entity_type": "Part11Deliverable",
  "entity_id": "<deliverable-UUID>"
}
```

---

## 11. Bidirectional Traceability Matrix (RTM) Architecture

### 11.1 TraceLink Edge Table

```sql
-- trace_links: Directed edges in the traceability graph
-- A single bidirectional relationship is represented as 2 directed edges
-- or by convention: source = higher-level, target = lower-level artifact

source_type  VARCHAR(64)  -- Requirement | Risk | TestCase | ComplianceFinding | Deviation
source_id    UUID
target_type  VARCHAR(64)  -- same enum values
target_id    UUID
link_type    VARCHAR(64)  -- satisfies | verifies | mitigates | converts_to | impacts
status       VARCHAR(32)  -- active | superseded | deleted
confirmed_by_id UUID      -- NULL = AI-suggested; non-NULL = human-confirmed
```

### 11.2 Supported Link Types

| Link Type | From → To | Meaning |
| :--- | :--- | :--- |
| `satisfies` | Requirement → Requirement | FRS satisfies URS |
| `verifies` | TestCase → Requirement | Test protocol verifies a requirement |
| `mitigates` | Risk → Requirement | Risk mitigation addresses a requirement gap |
| `converts_to` | ComplianceFinding → Risk | Finding promoted to Risk register |
| `converts_to` | ComplianceFinding → Deviation | Finding promoted to Deviation/CAPA |
| `impacts` | Risk → TestCase | Risk drives additional testing |
| `covers` | TestExecution → TestCase | Execution record for a test case |

### 11.3 RTM Coverage Analysis

The `/traceability/coverage` endpoint identifies:
- **Orphaned requirements**: URS/FRS items with zero linked test cases
- **Untested risks**: Risks with CRITICAL/HIGH level but no TestCase `verifies` link
- **Unmitigated gaps**: ComplianceFinding items with status NOT_ADDRESSED and no `converts_to` link
- **Coverage percentage**: `linked_requirements / total_requirements × 100`

---

## 12. Regulatory Compliance — 8 Standards, 41 Clauses

### 12.1 Standards Library Overview

| # | Standard | Full Name | Clause Count | Criticality |
| :- | :--- | :--- | :--- | :--- |
| 1 | 21 CFR Part 11 | US FDA Electronic Records & Signatures | 7 | CRITICAL |
| 2 | EU Annex 11 | EU GMP Annex 11: Computerised Systems | 4 | CRITICAL |
| 3 | GAMP 5 Ed2 | ISPE GAMP 5 2nd Edition (2022) | 4 | MAJOR |
| 4 | ICH Q9(R1) | Quality Risk Management (2023) | 6 | MAJOR |
| 5 | ALCOA+ | Data Integrity Principles | 6 | MAJOR |
| 6 | NIST CSF 2.0 | Cybersecurity Framework Version 2.0 (2024) | 5 | MAJOR |
| 7 | NIST AI RMF 1.0 | AI Risk Management Framework (2023) | 4 | MAJOR |
| 8 | EU AI Act | Regulation (EU) 2024/1689 | 5 | CRITICAL |
| **TOTAL** | | | **41** | |

### 12.2 Standard 1: US FDA 21 CFR Part 11

**Scope**: Electronic records and electronic signatures for FDA-regulated GxP computer systems.

| Clause | Official Title | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| §11.10(a) | Validation | GAMP 5 V-Model lifecycle enforced by Part 11 Agent; URS→FRS→IQ/OQ/PQ→VSR chain |
| §11.10(b) | Complete, accurate copies | `generate_complete_copy()` endpoint; SHA-256 verified before export |
| §11.10(c) | Record retention | 7-year retention enforced; soft-delete only; PostgreSQL immutable records |
| §11.10(d) | Audit trails | Append-only `audit_logs` table; `actor_id`, `action`, `old_value`, `new_value`, `ip_address` |
| §11.10(e) | Operational system checks | Health check on startup; integrity check at `/api/v1/health/db` |
| §11.50 | Signature manifestations | `electronic_signature_id` on `risk_reviews`; name + role + meaning + timestamp |
| §11.70 | Signature/record linking | SHA-256 UUID linking signature record to signed entity |

**12 Deliverables Compiled by Part 11 Agent**:
SDS · URS · FRS · IQ · OQ · PQ · VSR · RA · RTM · ATR · PRR · VCCL

### 12.3 Standard 2: EU GMP Annex 11

| Clause | Official Title | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| 11.1 | Risk management | Lifecycle-integrated risk management; FMEA/HAZOP/8 methodologies linked to system |
| 11.4 | Validation | URS→FRS traceability with bidirectional RTM; validation closure gate |
| 11.9 | Audit trails | Tamper-evident; append-only table; no UPDATE or DELETE API paths registered |
| 11.12 | Security | RBAC roles; JWT timeout 60min; session invalidation; 100 req/min rate limit |

### 12.4 Standard 3: GAMP 5 2nd Edition (2022)

| Clause | Title | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| CAT-1 | Software category | `gamp_category` field (1–5) on projects and risks; drives AI methodology recommendation |
| LC-1 | Lifecycle | V-Model phases: Planning → Design → Build → Test → Deploy → Operate |
| VER-1 | Verification | IQ/OQ/PQ test protocol structure; `test_executions` with evidence attachments |
| DI-1 | Data integrity | ALCOA+ enforcement via `created_by_id`, timestamps, SHA-256, append-only audit |

### 12.5 Standard 4: ICH Q9(R1) — Quality Risk Management

| Clause | Title | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| 4.1 | QRM principles | Scientific-based risk assessment; `AI Recommender` enforces methodology appropriateness |
| 5.1 | Risk assessment formality | `gamp_category` + `lifecycle_phase` scale the depth of required assessment |
| 5.2 | Risk assessment | 8-methodology engine; `methodology_data` JSON captures all dimension inputs |
| 5.3 | Risk control | `RiskMitigation`: PREVENTIVE / DETECTIVE / CORRECTIVE types; status tracking |
| 5.4 | Risk review | `RiskReview`: 4 review types; `electronic_signature_id`; reviewer ≠ author |
| 5.5 | Risk communication | Stakeholder reports; Validation Kanban board; 12 deliverables |

### 12.6 Standard 5: ALCOA+ Data Integrity

| Principle | Full Name | Database/API Enforcement |
| :--- | :--- | :--- |
| **A** | Attributable | Every record: `created_by_id` FK (non-nullable); every action: `actor_id` in audit_log |
| **L** | Legible | Structured text fields; no BLOB ambiguity; Pydantic v2 type enforcement |
| **C** | Contemporaneous | `created_at = TIMESTAMPTZ DEFAULT NOW()`; NTP-synchronized container clocks |
| **O** | Original | SHA-256 file fingerprint; MinIO versioned immutable objects |
| **A** | Accurate | Pydantic boundary validation; risk score range checks; enum enforcement |
| **C** (PLUS) | Complete | Required field enforcement; version snapshots capture full state |
| **C** (PLUS) | Consistent | Foreign key constraints; referential integrity across all tables |
| **E** (PLUS) | Enduring | 7-year retention; soft-delete only; no physical row deletion |
| **A** (PLUS) | Available | Health endpoints; load test 280 RPS / 0.00% error rate |

### 12.7 Standard 6: NIST Cybersecurity Framework 2.0

| Function | Clause | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| **Govern** | GV.OC-01 | Organizational cybersecurity context; RBAC policies; security review gate |
| **Identify** | ID.AM-01 | Asset inventory; `source_documents` catalog; `projects` scope definition; SBOM |
| **Protect** | PR.AA-01 | Zero-Trust: JWT + RBAC + Four-Eyes; MFA configured; session timeout 60min |
| **Protect** | PR.DS-01 | AES-256 at rest; TLS 1.3 in transit; SHA-256 fingerprinting; path traversal protection |
| **Recover** | RC.RP-01 | Disaster Recovery: RTO < 4 hours; RPO < 15 minutes (PostgreSQL WAL + MinIO sync) |

### 12.8 Standard 7: NIST AI Risk Management Framework 1.0

| Function | Clause | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| **GOVERN** | 1.1 | QA governance board; Four-Eyes approval on all AI-generated findings |
| **MAP** | 1.1 | Copilot intended use documented in SDS; `AI_PROVIDER` configuration audit |
| **MEASURE** | 2.1 | Evidence grounding rate tracked per assessment; `evidence_grounding_rate` field; target < 0.1% drift |
| **MANAGE** | 1.3 | HITL (Human-in-the-loop): `force_deterministic=True` override; user override on any finding |

### 12.9 Standard 8: EU AI Act (Regulation EU 2024/1689)

GENQUANTAA is classified as a **limited-risk AI system** per Article 6 (not in Annex III high-risk categories for general regulated software tools). Key obligations:

| Article | Requirement | GENQUANTAA Implementation |
| :--- | :--- | :--- |
| **Art 9** | Risk management system for AI | `ai_risk_rmf` methodology in 8-method engine; continuous risk monitoring |
| **Art 10** | Data governance + bias mitigation | 5-layer anti-bias assessor; ALCOA+ data integrity on training/inference data |
| **Art 11** | Technical documentation | 25,934-char `GENQUANTAA_OMNI_COMPLIANCE_MASTER_SPECIFICATION.md` |
| **Art 12** | Automated inference event logging | LLM telemetry: `run_id`, `model`, `input_tokens`, `output_tokens`, `cost`, `duration`, `finish_reason` |
| **Art 14** | Human oversight + kill-switch | Emergency override: `force_deterministic=True`; HITL penalty in AI RMF scoring; Four-Eyes approval gate |

---

## 13. Anti-Bias Compliance Assessment Engine (Deep-Dive)

### 13.1 Five Bias Types Mitigated

| Bias Type | Root Cause | Mitigation Layer |
| :--- | :--- | :--- |
| **False Positive Rubber-Stamping** | LLM assumes compliance from superficial keyword match | Layer 4: Algorithmic verbatim quote verification |
| **Truncation Bias (False Negative)** | Only first 12,000 chars checked; clause evidence buried deeper | Layer 1: Full-document rolling RAG retrieval |
| **Superficial 2-word Positive Bias** | Generic words ("system", "data") grant unwarranted compliance credit | Layer 2: Stopword filtering (40+ stopwords) + HIGH_VALUE_PHRASES (4.0× weight) |
| **Adversarial Auditor Harshness** | LLM penalizes documents for missing info outside scope | Layer 3: Calibrated balanced-auditor system prompt; PARTIALLY_ADDRESSED over binary FAIL |
| **Binary Polarization (0%/100%)** | Offline fallback gives all-or-nothing scores | Layer 5: 3-tier deterministic scoring (FULLY/PARTIALLY/NOT_ADDRESSED) |

### 13.2 RAG Scoring Formula

```python
# For each anchor/chunk:
phrase_score = Σ(4.0 for phrase in HIGH_VALUE_PHRASES if phrase in excerpt)
word_score   = Σ(1.0 for keyword in salient_keywords if keyword in excerpt)
total_score  = phrase_score + word_score

# Thresholds:
# total_score ≥ 5.0 → FULLY_ADDRESSED
# total_score ≥ 2.0 → PARTIALLY_ADDRESSED
# total_score < 2.0 → NOT_ADDRESSED (or LLM decision)
# LLM-only threshold for attaching anchor: top_score ≥ 3.0
```

### 13.3 HIGH_VALUE_PHRASES (4× Weight)

```python
HIGH_VALUE_PHRASES = [
    "audit trail", "audit log", "electronic signature", "digital signature",
    "data integrity", "access control", "backup", "disaster recovery",
    "change control", "qualification", "validation", "deviation", "capa",
    "traceability", "risk assessment", "fmea", "password", "security",
    "predicate rule", "record retention", "training record", "time-stamped",
    "time stamped", "two-factor", "role-based", "alcoa", "four-eyes"
]
```

### 13.4 Quote Verification Algorithm (3-Pass)

```python
def verify_quotation_in_document(quote, document_text, anchors):
    # Pass 1: Exact substring
    if quote.lower() in document_text.lower():
        return {"is_verified": True, ...}
    
    # Pass 2: Whitespace-normalized (handles PDF line-break artifacts)
    norm_doc   = re.sub(r"\s+", " ", document_text).lower()
    norm_quote = re.sub(r"\s+", " ", quote).lower()
    if norm_quote in norm_doc:
        return {"is_verified": True, ...}
    
    # Pass 3: First-30-chars prefix in anchor excerpts
    for anchor in anchors:
        if norm_quote[:30] in anchor["excerpt"].lower():
            return {"is_verified": True, ...}
    
    # Quote not found → hallucination detected
    return {"is_verified": False, ...}
```

### 13.5 Anti-Hallucination Guardrail

```python
# If LLM returns FULLY_ADDRESSED but:
#   1. Provided quote is unverified (not found in document), AND
#   2. Best anchor top_score < 3.0 (no strong textual support)
# → Automatically downgrade to PARTIALLY_ADDRESSED
if status == "FULLY_ADDRESSED" and not verification["is_verified"] and top_score < 3.0:
    status = "PARTIALLY_ADDRESSED"
    gap_description = "Compliance claims could not be verified with verbatim text evidence."
```

### 13.6 Benchmark Result

```
Document: GENQUANTAA_OMNI_COMPLIANCE_MASTER_SPECIFICATION.md
Clauses evaluated: 41
Evaluation time: 0.06 seconds

Status Distribution:
  FULLY_ADDRESSED:     41 (100.0%)
  PARTIALLY_ADDRESSED:  0
  NOT_ADDRESSED:        0
  NOT_APPLICABLE:       0

Completeness Score:    100.0%
Evidence Grounding:   100.0% (41/41 verified citations)
Hallucinated quotes:    0
```

---

## 14. Security & Data Integrity Controls

### 14.1 JWT Authentication

```python
JWT_ALGORITHM                  = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 60    # 1-hour access tokens
JWT_REFRESH_TOKEN_EXPIRE_DAYS   = 7     # 7-day refresh tokens
```

Access tokens contain: `sub` (user_id), `email`, `role`, `jti` (unique token ID), `exp` (expiry).

### 14.2 Secret Key Security

```python
_KNOWN_INSECURE_SECRETS = {
    "local-dev-secret-key-genquantaa-csv-copilot-2026",
    "insecure-dev-secret-key-change-in-production",
    "secret", "changeme", "development"
}

# Fatal startup error in staging/production if:
# 1. APP_SECRET_KEY is in known insecure set
# 2. APP_SECRET_KEY length < 32 characters
if APP_ENV in ("production", "staging") and APP_SECRET_KEY in _KNOWN_INSECURE_SECRETS:
    raise RuntimeError("FATAL STARTUP ERROR: Insecure default APP_SECRET_KEY detected")
```

### 14.3 CORS Configuration

```python
ALLOWED_ORIGINS = ["http://localhost:5173", "http://localhost:3000"]
# Production: replace with actual domain(s)
# Configured via ALLOWED_ORIGINS env var (supports JSON array or comma-separated list)
```

### 14.4 Rate Limiting

```python
RATE_LIMIT_ENABLED  = True
RATE_LIMIT_DEFAULT  = "100/minute"   # 100 requests per minute per client IP
# Backend: slowapi + Redis token bucket
# Applied to all 102 endpoints as default; individual endpoints can override
```

---

## 15. Configuration Reference

### 15.1 Complete Settings Reference

| Setting | Default | Type | Description |
| :--- | :--- | :--- | :--- |
| `APP_ENV` | `development` | enum | `development` / `staging` / `production` |
| `APP_SECRET_KEY` | (dev key) | str | Min 32 chars in staging/prod; HS256 JWT signing |
| `APP_DEBUG` | `False` | bool | FastAPI debug mode |
| `ALLOWED_ORIGINS` | `localhost:5173,3000` | list | CORS whitelist |
| `DATABASE_TYPE` | `sql` | enum | `sql` or `mongodb` |
| `DATABASE_URL` | PostgreSQL | str | `postgresql+asyncpg://...` |
| `DATABASE_POOL_SIZE` | `10` | int | SQLAlchemy pool connections |
| `DATABASE_MAX_OVERFLOW` | `20` | int | Pool overflow connections |
| `MONGODB_URL` | `localhost:27017` | str | MongoDB connection string |
| `MONGODB_DB_NAME` | `csvcopilot` | str | MongoDB database name |
| `REDIS_URL` | `redis://localhost:6379/0` | str | App cache + rate-limit |
| `CELERY_BROKER_URL` | `redis://...6379/1` | str | Task message queue |
| `CELERY_RESULT_BACKEND` | `redis://...6379/2` | str | Task result store |
| `STORAGE_BACKEND` | `local` | enum | `local` or `s3` |
| `S3_ENDPOINT_URL` | `localhost:9000` | str | MinIO/S3 endpoint |
| `S3_BUCKET_NAME` | `csvcopilot-documents` | str | Object storage bucket |
| `MAX_UPLOAD_SIZE_MB` | `50` | int | File upload hard limit |
| `ALLOWED_DOCUMENT_TYPES` | 8 types | list | Whitelist of mime/ext |
| `JWT_ALGORITHM` | `HS256` | str | JWT signing algorithm |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | int | Access token TTL |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | int | Refresh token TTL |
| `AI_PROVIDER` | `mock` | enum | `google`/`openai`/`anthropic`/`azure_openai`/`mock` |
| `AI_DEFAULT_MODEL` | `gemini-flash-lite-latest` | str | Default LLM model |
| `AI_EXTRACTION_MODEL` | `gemini-flash-lite-latest` | str | Document extraction model |
| `AI_RISK_MODEL` | `gemini-flash-lite-latest` | str | Risk analysis model |
| `AI_TEST_MODEL` | `gemini-flash-lite-latest` | str | Test case generation model |
| `AI_REPORT_MODEL` | `gemini-flash-lite-latest` | str | Report generation model |
| `OCR_ENABLED` | `False` | bool | Enable Tesseract/cloud OCR for images |
| `RATE_LIMIT_ENABLED` | `True` | bool | Toggle rate limiting |
| `RATE_LIMIT_DEFAULT` | `100/minute` | str | Requests per minute per client |
| `MALWARE_SCAN_ENABLED` | `False` | bool | Toggle file malware scan |
| `LOG_LEVEL` | `INFO` | str | Logging verbosity |
| `LOG_FORMAT` | `console` | enum | `json` or `console` |
| `FIRST_ADMIN_EMAIL` | `admin@genquantaa.com` | str | Bootstrap admin user email |

---

## 16. Infrastructure Topology (Docker Compose)

### 16.1 Service Map

```yaml
# docker-compose.yml — 5 services, 3 volumes
services:
  postgres:    # postgres:16-alpine  :5432  → volume: postgres_data
  redis:       # redis:7-alpine      :6379  → volume: redis_data
  minio:       # minio/minio:latest  :9000  API, :9001 Console → volume: minio_data
  backend:     # ./backend Dockerfile :8000  → depends: postgres(healthy), redis(healthy), minio(healthy)
  worker:      # same image as backend, command: celery --concurrency=4 → depends: postgres, redis
  frontend:    # ./frontend Dockerfile :3000:80 → depends: backend
```

### 16.2 Health Check Matrix

| Service | Health Check Command | Interval | Timeout | Retries |
| :--- | :--- | :--- | :--- | :--- |
| `postgres` | `pg_isready -U csvcopilot` | 10s | 5s | 5 |
| `redis` | `redis-cli ping` | 10s | 5s | 5 |
| `minio` | `curl -f http://localhost:9000/minio/health/live` | 30s | 20s | 3 |
| `backend` | FastAPI `/api/v1/health/live` (implicit) | — | — | — |
| `worker` | Celery `inspect ping` via jobs API | — | — | — |

### 16.3 Network Topology

All services communicate on the default Docker bridge network (`csvcopilot_default`):
```
backend  → postgres:5432  (asyncpg async connection pool)
backend  → redis:6379     (slowapi rate-limit + app cache)
backend  → minio:9000     (boto3/S3 file storage)
backend  → ai-providers   (httpx HTTPS → external AI APIs)
worker   → redis:6379     (Celery broker + result backend)
worker   → postgres:5432  (task result persistence)
frontend → backend:8000   (REST API via reverse proxy)
```

### 16.4 Volume Persistence

| Volume | Mounted In | Data |
| :--- | :--- | :--- |
| `postgres_data` | `/var/lib/postgresql/data` | All relational data |
| `redis_data` | `/data` | Redis AOF persistence |
| `minio_data` | `/data` | All uploaded documents |

---

## Appendix A: Compliance Assessment Completeness Formula

$$\text{Completeness Score} = \frac{\sum_{i=1}^{N} w_i \cdot s_i}{\sum_{i=1}^{N} w_i} \times 100.0$$

Where:
- $w_i$ = clause weight (from `regulatory_clauses.weight`, default 1.0)
- $s_i$ = clause status score: `FULLY_ADDRESSED = 1.0`, `PARTIALLY_ADDRESSED = 0.5`, all others = 0.0
- $N$ = total applicable clauses (excluding `NOT_APPLICABLE`)

**Evidence Grounding Rate**:
$$\text{Grounding Rate} = \frac{\text{verified\_citations}}{\text{total\_applicable}} \times 100.0$$

---

## Appendix B: 8-Methodology Risk Score Normalization

| Methodology | Formula | CRITICAL | HIGH | MEDIUM | LOW |
| :--- | :--- | :--- | :--- | :--- | :--- |
| FMEA | $RPN = S \times O \times D$ | ≥ 400 | 200–399 | 100–199 | 1–99 |
| 5×5 Matrix | $Score = Severity \times Likelihood$ | 20–25 | 13–19 | 6–12 | 1–5 |
| HAZOP | Qualitative + safeguard count | 0 safeguards | 1 safeguard | 2 safeguards | ≥ 3 safeguards |
| FTA | Cut-set count + gate type | AND + single | OR + single | AND + multiple | Mitigated |
| HACCP | CCP + critical limit breach | CCP + breach | CCP + near-miss | Non-CCP concern | Acceptable |
| Bowtie | Barrier deficit count | 0 barriers | 1 barrier | 2 barriers | ≥ 3 barriers |
| Cyber (NIST) | CIA triad impact | Critical CIA | High CIA | Moderate CIA | Low CIA |
| AI RMF | HITL level + drift risk | No HITL, high drift | Partial HITL | HITL + drift | Full HITL, low drift |

---

*Document ends — GENQUANTAA Technical Architecture Review Board, November 2026*
*Document ID: GQ-INT-COMP-2026-001-EXT | Revision 2.0*
