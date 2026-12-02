# GENQUANTAA CSV COPILOT — SYSTEM ARCHITECTURE & DATA FLOW

**Document ID:** GQ-CSV-ARCH-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Approved Technical Baseline  

---

## 1. Architectural Philosophy & Overview

GENQUANTAA CSV Copilot is engineered as a **modular monolith** optimized for GxP validation environments where determinism, traceability, tamper evidence, and auditability take precedence over microservice complexity.

```mermaid
graph TD
    Client["React 19 SPA<br/>(TypeScript / Vite / Tailwind)"] -->|"REST APIs / Bearer Token"| Gateway["FastAPI Web Layer<br/>(app/main.py)"]
    
    subgraph "Core Backend Services"
        AuthSvc["Authentication & RBAC<br/>(app/core/deps.py)"]
        AuditSvc["Audit Trail Logger<br/>(app/services/audit.py)"]
        StorageSvc["Storage Service<br/>(app/services/storage.py)"]
        ExportEngine["Binary Export Engine<br/>(app/services/export_engine.py)"]
    end

    subgraph "CSV Lifecycle Domain"
        ReqEngine["Requirements Domain<br/>(app/api/v1/endpoints/requirements.py)"]
        RiskEngine["FMEA Risk Engine<br/>(app/api/v1/endpoints/risks.py)"]
        TestEngine["Test Protocol & Executions<br/>(app/api/v1/endpoints/executions.py)"]
        RTMCompiler["Traceability Matrix Compiler<br/>(app/api/v1/endpoints/traceability.py)"]
        DevEngine["Deviations & CAPA<br/>(app/api/v1/endpoints/deviations.py)"]
    end

    subgraph "21 CFR Part 11 Compliance Agent"
        P11Intake["Intake & Applicability<br/>(app/api/v1/endpoints/part11.py)"]
        P11Knowledge["Controlled Knowledge Service<br/>(app/services/part11/knowledge_service.py)"]
        P11Checker["Deterministic Compliance Checker<br/>(app/services/part11/compliance_checker.py)"]
        P11Deliverables["12 Deliverables Generator<br/>(app/services/part11/deliverables_generator.py)"]
    end

    subgraph "Persistence & Background Processing"
        Database[(PostgreSQL / SQLite<br/>SQLAlchemy 2.x)]
        Redis[(Redis 7.x Broker)]
        CeleryWorker["Celery 5.x Worker<br/>(Document Ingestion & AI)"]
        FileStore["Controlled Storage Root<br/>(SHA-256 Hashed Evidence)"]
    end

    Gateway --> AuthSvc
    Gateway --> AuditSvc
    Gateway --> CSVLifecycleDomain
    Gateway --> Part11Agent

    CSVLifecycleDomain --> Database
    CSVLifecycleDomain --> StorageSvc
    CSVLifecycleDomain --> ExportEngine
    Part11Agent --> Database
    Part11Agent --> P11Knowledge
    Part11Agent --> P11Checker
    StorageSvc --> FileStore
    Gateway --> CeleryWorker
    CeleryWorker --> Redis
```

---

## 2. Core Subsystems

### 2.1 Backend Application Layer (FastAPI & SQLAlchemy)
- **Framework:** FastAPI with Python 3.11 asynchronous handlers.
- **ORM:** SQLAlchemy 2.0 with mapped types and explicit relationship joins.
- **Validation:** Pydantic v2 schemas providing strict inbound and outbound serialization.
- **Fail-Fast Startup:** Verification of database connectivity on application startup (`app/main.py`) ensuring no requests are served without an initialized schema.

### 2.2 CSV Lifecycle Domain Engines
1. **Requirements Engine:** Captures URS statements, categories, AI extraction flags, and enforces segregation of duties on acceptance.
2. **FMEA Risk Engine:** Quantitative scoring calculating Risk Priority Numbers ($RPN = \text{Severity} \times \text{Occurrence} \times \text{Detectability}$), categorizing risks into Low, Medium, High tiers.
3. **Test Protocol & Execution Engine:** IQ/OQ/PQ protocol design, structured verification steps, execution records with tester identity snapshot, environment configuration, and SHA-256 cryptographic evidence hashing.
4. **Bidirectional RTM Compiler:** Performs database joins across URS, risks, test cases, executions, and deviations to evaluate real coverage percentage without synthetic data.
5. **Deviation & CAPA Engine:** Discrepancy logging, root-cause analysis, impact assessment, CAPA tracking, and formal QA closure.

### 2.3 21 CFR Part 11 Compliance Agent Subsystem
- **Controlled Knowledge Service (`knowledge_service.py`):** Authoritative baseline of 17 regulatory controls (§ 11.10 - § 11.300). Rejects citation hallucinations and flags obsolete source versions.
- **Deterministic Compliance Checker (`compliance_checker.py`):** Independently assesses closed/open system controls, audit trail requirements, signature manifestations (§ 11.50), signature-to-record linkage (§ 11.70), and password/identification controls (§ 11.300).
- **Deliverables Generator (`deliverables_generator.py`):** Compiles all 12 formal regulatory deliverables (P11-D01 through P11-D12).
- **Four-Eyes Governance:** Non-autonomous assertion preventing AI or authors from signing off on regulatory compliance decisions.

### 2.4 Document Export Engine (`export_engine.py`)
- Real binary document generation using `python-docx` for structured Word deliverables, `openpyxl` for multi-column traceability and FMEA matrices, and standard CSV for electronic audit trails.
- All exported deliverables are logged with actor identity, timestamp, format, and storage key.

### 2.5 Storage Subsystem (`storage.py`)
- Canonical filesystem path resolution preventing directory traversal (`../`), symlink escapes, and absolute path injection.
- Files stored with unique UUID storage keys and content-addressable SHA-256 checksums.

---

## 3. Data Flow

### 3.1 Traceability Flow
1. Source documents are ingested and parsed.
2. Requirements are extracted and accepted by QA.
3. FMEA risks are created and linked to requirements via `TraceLink`.
4. Test cases are authored and approved by QA.
5. Controlled executions are run against approved protocols, capturing step results and hashed evidence files.
6. Non-conformances generate deviations and CAPA actions linked to the test execution.
7. RTM queries all relational links and calculates deterministic coverage metrics.

### 3.2 Part 11 Audit Flow
1. Project Intake: System boundary, intended use, open/closed system status, and predicate rules are captured in `Part11Assessment`.
2. Evaluator scans project requirements, audit trail models, and user controls against the 17 regulatory controls.
3. Findings are generated with explicit statuses (`Pass — Evidence verified`, `Fail`, `Partial`, `Pending human review`).
4. Reviewer reviews findings and assigns remediation.
5. Deliverables compiler generates P11-D01 through P11-D12.
6. Independent QA approver reviews and signs off on assessment baseline under Four-Eyes controls.
