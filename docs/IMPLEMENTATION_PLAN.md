# GENQUANTAA CSV Copilot — Implementation Plan

## 1. Executive Summary
GENQUANTAA CSV Copilot is an AI-powered Computerized System Validation (CSV) automation platform built for regulated life sciences companies (pharmaceutical, biotech, medical device). The platform provides end-to-end traceability, human-in-the-loop review, and immutable audit trails designed to support 21 CFR Part 11, EU Annex 11, and GAMP 5 validation requirements.

## 2. Phased Rollout Strategy

```mermaid
graph TD
    A[Phase 1: Foundation & Vertical Slice] --> B[Phase 2: Risk Engine & Test Generation]
    B --> C[Phase 3: Traceability & Deviation Tracking]
    C --> D[Phase 4: Regulatory Export & E-Signatures]
    D --> E[Phase 5: Enterprise Scaling & Connectors]
```

### Phase 1: Foundation & First Vertical Slice (Completed)
- **Data Layer**: PostgreSQL asynchronous schema with SQLAlchemy 2.0 and Alembic migrations.
- **Security & RBAC**: JWT bearer tokens, bcrypt password hashing, 6 granular roles (`administrator`, `csv_engineer`, `validation_engineer`, `qa_reviewer`, `system_owner`, `auditor`).
- **Document Ingestion**: Parsing for PDF, DOCX, XLSX, and TXT with SHA-256 integrity hashing and anchor citation indexing.
- **AI Extraction Pipeline**: Celery asynchronous worker with MockLLMProvider and OpenAI gateway recording complete prompt/output provenance in `agent_runs`.
- **Human-in-the-Loop Workbench**: Interactive requirement acceptance/rejection with mandatory review rationale and append-only audit trail logging.
- **Frontend SPA**: React 19, TypeScript, Vite, Tailwind CSS with GENQUANTAA design language.

### Phase 2: Risk Engine & Test Generation (Next)
- FMEA Risk assessment agent calculating risk priority levels deterministically from project configuration.
- Test case generation for IQ, OQ, and PQ with pre-conditions and expected evidence requirements.
- Gap detection for test cases lacking acceptance criteria.

### Phase 3: Dynamic Traceability & Deviations
- Automated bidirectional RTM graph generation (URS &rarr; Risk &rarr; Test Case &rarr; Execution &rarr; Evidence).
- Deviation reporting with CAPA action planning and root-cause verification workflows.

### Phase 4: Formal Validation Package Generation
- Automated report generation compiling Requirements Register, FMEA Risk Matrix, RTM, and Validation Summary Report.
- Cryptographic package manifest hashes for inspection readiness.

---

## 3. Technology Stack Architecture
- **Backend API**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 Async, structlog.
- **Asynchronous Processing**: Celery 5.4, Redis 7, PyMuPDF, python-docx, openpyxl.
- **Frontend SPA**: React 19, TypeScript 5+, Vite 8, Tailwind CSS 3.4, Lucide Icons, Axios.
- **Storage Layer**: Pluggable storage abstraction supporting LocalStorage and AWS S3/MinIO.
- **Compliance Enforcement**: Read-only enforcement for auditor roles, immutable append-only audit event log.
