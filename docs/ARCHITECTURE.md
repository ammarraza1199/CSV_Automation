# GENQUANTAA CSV Copilot — Architecture

## Overview

GENQUANTAA CSV Copilot is an AI-assisted Computerized System Validation (CSV) automation platform for pharmaceutical, biotechnology, and medical device organizations.

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React/Vite)                     │
│  React 18 · TypeScript · Tailwind CSS · React Router · TanStack  │
│  React Hook Form · Zod · Axios                                   │
└──────────────────────┬───────────────────────────────────────────┘
                       │ HTTPS / REST API
┌──────────────────────▼───────────────────────────────────────────┐
│                  BACKEND API (FastAPI / Python 3.11)              │
│  FastAPI · Pydantic v2 · SQLAlchemy 2 (async) · Alembic          │
│  JWT Authentication · Role-Based Authorization                    │
│  Structured Logging · Rate Limiting · Health Endpoints           │
└──────────┬───────────────────┬───────────────────────────────────┘
           │                   │
┌──────────▼──────┐  ┌─────────▼──────────────────────────────────┐
│   PostgreSQL 16  │  │        Redis (Celery Broker/Backend)        │
│   Primary DB     │  └─────────┬──────────────────────────────────┘
└─────────────────┘             │
                    ┌──────────▼─────────────────────────────────┐
                    │         Celery Workers                       │
                    │  Document Processor · Requirements Extractor │
                    │  Risk Analyst · Test Design Agent           │
                    └──────────┬──────────────────────────────────┘
                               │
                    ┌──────────▼──────────────────────────────────┐
                    │           AI Gateway (Provider-Independent)  │
                    │  Mock · OpenAI · Anthropic · Azure OpenAI   │
                    └─────────────────────────────────────────────┘

Storage: MinIO (S3-compatible) / Local Filesystem
```

## Key Design Principles

1. **AI Assists, Humans Decide** — Every AI output is a draft. All regulated decisions require human approval. The system never auto-approves, auto-certifies, or fabricates results.

2. **Deterministic Quality Gates** — Coverage calculations, risk scoring, workflow state transitions, and completeness checks use deterministic code, not AI.

3. **Full Audit Trail** — Every significant action creates an append-only AuditEvent record. Artifact changes create RequirementVersion / RiskVersion / TestCaseVersion records.

4. **Tenant/Project Isolation** — All data is scoped to projects. Project membership is required for access. Administrators can cross project boundaries.

5. **Provider Independence** — AI provider abstracted behind an LLMProvider interface. Application starts and all non-AI features work even if no AI provider is configured.

## Database Schema

### Core Tables
- `users` — Authentication and system roles
- `projects` — Validation projects with GxP metadata
- `project_memberships` — User-to-project associations with project roles
- `project_configurations` — Risk methodology, templates, AI overrides

### Document Management
- `source_documents` — Uploaded files with storage references (no binary blobs in DB)
- `source_document_versions` — Version history
- `source_anchors` — Source locations (page, section, paragraph, table, row, cell)

### Validation Artifacts (all versioned)
- `requirements` + `requirement_versions`
- `risks` + `risk_versions`
- `test_cases` + `test_case_versions`
- `test_executions` + `step_results` + `evidence`

### Traceability
- `trace_links` — Bidirectional links between any artifact types

### Review & Governance
- `approvals` — Approval records referencing specific artifact versions
- `review_comments` — Review notes per artifact version
- `audit_events` — Append-only audit log
- `change_records` — Diff records between versions

### Background Processing
- `workflow_jobs` — Celery task tracking with status, retries, payloads
- `agent_runs` — AI agent invocation records with prompt versioning, token costs

### Quality & Export
- `quality_findings` — Output from deterministic Quality Gate Engine
- `export_records` — Generated report tracking

## API Structure

All endpoints under `/api/v1`:

| Domain | Prefix |
|--------|--------|
| Auth | `/api/v1/auth` |
| Projects | `/api/v1/projects` |
| Documents | `/api/v1/projects/{id}/documents` |
| Requirements | `/api/v1/projects/{id}/requirements` |
| Risks | `/api/v1/projects/{id}/risks` |
| Test Cases | `/api/v1/projects/{id}/test-cases` |
| Executions | `/api/v1/projects/{id}/executions` |
| Traceability | `/api/v1/projects/{id}/traceability` |
| Jobs | `/api/v1/jobs` |
| Audit Events | `/api/v1/audit` |
| Users | `/api/v1/users` |
| Health | `/api/v1/health` |

## Security Architecture

- JWT Bearer tokens (access + refresh)
- bcrypt password hashing
- Server-side role checks on every endpoint
- Project membership enforcement
- File type and size validation on upload
- SHA-256 content hashing for duplicate detection
- Storage keys are UUIDs (non-guessable)
- No binary files in database
- Prompt injection defense: user document content clearly delimited from system instructions
- Audit events cannot be modified via application endpoints

## AI Framework

Each AI agent invocation:
1. Creates a `WorkflowJob` record
2. Creates an `AgentRun` record with prompt version and model
3. Calls the LLM with a bounded timeout
4. Validates structured output against Pydantic schema
5. Persists validated output as draft artifacts
6. Records token usage and estimated cost
7. Updates job status

All AI outputs are labeled as drafts. Schema validation failure blocks artifact creation.
