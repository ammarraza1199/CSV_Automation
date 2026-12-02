# GENQUANTAA CSV COPILOT — CLAIMS AND EVIDENCE REGISTER

**Document ID:** AUDIT-CLAIMS-2026-10-26  
**Version:** 1.0.0  
**Status:** Audit Deliverable  
**Date:** October 26, 2026  
**Auditors:** Principal Software Architect, Senior Full-Stack Engineer, Application Security Engineer, GxP/CSV Validation Specialist, AI Governance Specialist  

---

## 1. Executive Summary and Evaluation Framework

In regulatory compliance audits (FDA 21 CFR Part 11, EU Annex 11, GAMP 5) and AI governance assessments (ISO/IEC 42001, EU AI Act), **overstated, unsubstantiated, or misleading claims** represent severe compliance risks. In software validation, claiming that a control, security boundary, or compliance capability exists when it is only a placeholder, mock, or partial implementation can lead to regulatory enforcement action, audit failure, or legal liability.

This register catalogs significant claims made across the **GENQUANTAA CSV Copilot** codebase, including documentation (`docs/`), presentation guides (`docs/PLATFORM_MEETING_GUIDE.md`), user interface strings (`frontend/src/`), database models, and configuration.

### Substantiation Classifications
- **Substantiated:** Supported by verified, executing code paths, automated tests, and operational evidence.
- **Partially Substantiated:** Relevant code or foundational structures exist, but functionality is incomplete, unverified across edge cases, or missing critical controls.
- **Unsubstantiated:** Stated in documentation, UI, or marketing copy, but contradicted by source inspection (e.g., hardcoded mocks, unbuilt backends, empty stubs).
- **Not Applicable:** References an external or separate initiative not part of this specific codebase.

---

## 2. Comprehensive Claims Register

---

### CLAIM-01: "10 Specialized Multi-Agent AI Orchestration"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"10 Specialized AI Agents operating as an autonomous, coordinated validation lifecycle team."* |
| **Locations Found** | [`docs/ARCHITECTURE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/ARCHITECTURE.md), [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md#L45-L65), [`docs/IMPLEMENTATION_PLAN.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/IMPLEMENTATION_PLAN.md) |
| **Supporting Evidence** | Celery task framework is configured in [`backend/app/worker.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/worker.py). Two workers exist: `document_processor.py` (parsing) and `requirements_extractor.py` (LLM extraction). Database models define `WorkflowJob` and `AgentRun`. |
| **Contradictory Evidence** | 8 of the 10 claimed agents do not exist in code (Risk Analyst, Test Designer, Traceability Analyst, Evidence Reviewer, Deviation Assistant, Report Generator, Quality Gate Engine, Orchestrator). The 2 existing workers run as point-to-point Celery tasks without an autonomous orchestrator. |
| **Substantiation Status** | **Partially Substantiated (20% implemented; 2/10 agents exist)** |
| **Regulatory & Governance Risk** | **High.** Misleading stakeholders to believe an autonomous multi-agent validation suite is operating when only document parsing and basic requirement extraction exist. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Update documentation to state: *"Phase 1 Document Intelligence and Requirements Extraction workers implemented; specialized risk, test design, and traceability agents planned for Phase 2–3."* |

---

### CLAIM-02: "100% Audit Completeness & Automated 21 CFR Part 11 Audit Trail"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"100% Audit Completeness"* (KPI Card) and *"Comprehensive 21 CFR Part 11 compliant tamper-evident audit trail capturing all system events."* |
| **Locations Found** | [`frontend/src/pages/Dashboard.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Dashboard.tsx#L45-L55), [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md), [`docs/THREAT_MODEL.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/THREAT_MODEL.md) |
| **Supporting Evidence** | SQLAlchemy model `AuditEvent` in [`backend/app/models/audit.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/audit.py) has columns for `user_id`, `project_id`, `action`, `resource_type`, `old_values`, `new_values`, and `ip_address`. `AuditService.log()` is called during user login, document upload, and project creation. |
| **Contradictory Evidence** | 1. The frontend dashboard hardcodes the string `"100% Audit Completeness"` regardless of project data.<br>2. Endpoint `GET /api/v1/audit` leaks all audit records globally across all projects due to missing authorization checks.<br>3. Critical mutations (requirement text edits, project metadata changes, user role assignments) do not record audit events.<br>4. No cryptographic chain, hash sealing, or append-only database constraint protects against administrative tampering. |
| **Substantiation Status** | **Partially Substantiated (Event table exists; coverage is partial; UI metric is fabricated)** |
| **Regulatory & Governance Risk** | **Critical.** In a GxP inspection, presenting a hardcoded "100% Audit Completeness" metric while the audit trail omits key mutations and leaks cross-tenant records is an immediate finding of data unreliability. |
| **Corrective Action & Safe Wording** | **Corrective Action:**<br>1. Connect `Dashboard.tsx` to dynamic audit statistics.<br>2. Restrict `GET /api/v1/audit` to verified project members.<br>3. Hook `AuditService.log()` into all resource mutation endpoints.<br>**Safe Wording:** *"Core user actions logged to an electronic audit trail; comprehensive coverage and cryptographic verification in development."* |

---

### CLAIM-03: "GAMP 5 Functional FMEA Risk Engine"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"Automated GAMP 5 FMEA risk assessment with deterministic Risk Priority Number (RPN) calculations and mitigation controls."* |
| **Locations Found** | [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md), [`docs/IMPLEMENTATION_STATUS.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/IMPLEMENTATION_STATUS.md), [`README.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/README.md) |
| **Supporting Evidence** | SQLAlchemy model `FMEARisk` exists in [`backend/app/models/risk.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/risk.py) with fields for `severity`, `likelihood`, `detectability`, and `rpn`. |
| **Contradictory Evidence** | There are **zero API endpoints**, zero service modules, zero background workers, and zero frontend pages for FMEA risk assessment. The router [`backend/app/api/v1/router.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/router.py) does not mount any risk routes. No RPN calculation logic is executed in code. |
| **Substantiation Status** | **Unsubstantiated (Database schema only; zero functional implementation)** |
| **Regulatory & Governance Risk** | **High.** Advertising or documenting a risk assessment engine that cannot be accessed or executed. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Implement `TASK-P1-02` (FMEA Risk API, service engine, and frontend workbench).<br>**Safe Wording:** *"FMEA risk schema established; automated risk calculation and interactive review workbench scheduled for Phase 2."* |

---

### CLAIM-04: "Bidirectional Requirements Traceability Matrix (RTM)"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"Complete end-to-end bidirectional traceability linking Requirements $\rightarrow$ Risks $\rightarrow$ Tests $\rightarrow$ Executions $\rightarrow$ Deviations with automated gap detection."* |
| **Locations Found** | [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md), [`README.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/README.md), [`frontend/src/pages/Traceability/TraceabilityMatrix.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Traceability/TraceabilityMatrix.tsx) |
| **Supporting Evidence** | SQLAlchemy model `TraceLink` exists in [`backend/app/models/traceability.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/traceability.py). Frontend has a page `TraceabilityMatrix.tsx` with a styled matrix table. |
| **Contradictory Evidence** | The frontend page `TraceabilityMatrix.tsx:L55-L105` renders **synthetic mock IDs** generated via a client-side JavaScript loop (`mockRisks = ['RSK-001', ...]`, `mockTests = ['OQ-001', ...]`). There is no backend endpoint `GET /traceability-matrix`. No real relationships from the database are queried or rendered. |
| **Substantiation Status** | **Unsubstantiated (Simulated / UI Prototype only)** |
| **Regulatory & Governance Risk** | **High.** A demonstration presenting client-side loops as "live traceability" creates a severe credibility gap when auditors examine the network traffic or database state. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Implement `TASK-P1-04` (backend TraceLink API and connect `TraceabilityMatrix.tsx` to real data).<br>**Safe Wording:** *"Interactive Traceability Matrix user interface prototyped; dynamic backend relationship engine currently being connected."* |

---

### CLAIM-05: "Document Parsers (PDF, DOCX, XLSX, TXT) Verified (8/8 tests passing)"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"Document Parsers (PDF, DOCX, XLSX, TXT) Fully Verified (8/8 tests passing)."* |
| **Locations Found** | [`docs/IMPLEMENTATION_STATUS.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/IMPLEMENTATION_STATUS.md) |
| **Supporting Evidence** | [`backend/app/services/document_parser.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/document_parser.py) implements parsing logic for PDF (`PyMuPDF`), DOCX (`python-docx`), XLSX (`openpyxl`), and TXT. `pytest backend/tests/unit/test_document_parser.py` passes with 8 passing tests. |
| **Contradictory Evidence** | All 8 tests in `test_document_parser.py` test **only plain text strings and SHA-256 calculation**. There is **not a single test assertion or test fixture** for PDF, DOCX, or XLSX parsing. Furthermore, `parse_pdf` in `document_parser.py:L74` has a defect calling `len(doc)` on a closed document. |
| **Substantiation Status** | **Partially Substantiated (Parser code exists; test claim is misleading because 3/4 formats are completely untested)** |
| **Regulatory & Governance Risk** | **Medium.** Relying on untested binary parsers in production risks unhandled crashes or silent data loss on complex customer files. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Implement `TASK-P2-03` (add binary test fixtures for PDF, DOCX, and XLSX and fix PDF closed-doc defect).<br>**Safe Wording:** *"Multi-format document parsing engine implemented; automated unit test coverage currently verified for text files, with binary format test suites in progress."* |

---

### CLAIM-06: "Strict 21 CFR Part 11 Electronic Signatures"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"Strict 21 CFR Part 11 compliant electronic signatures with dual authentication and non-repudiation."* |
| **Locations Found** | [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md), [`docs/THREAT_MODEL.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/THREAT_MODEL.md) |
| **Supporting Evidence** | `ArtifactApproval` model exists in [`backend/app/models/review.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/review.py) with fields for `user_id`, `artifact_type`, `artifact_id`, and `signature_meaning`. |
| **Contradictory Evidence** | Requirement approval in `POST /api/v1/requirements/{id}/accept` is a simple REST click:
1. No password or MFA challenge is re-prompted at the time of signing (violating § 11.200).
2. Authors can approve their own requirements (violating Four-Eyes Principle).
3. No manifestation of meaning is captured from the user.
4. No cryptographic signature or public-key non-repudiation mechanism is implemented. |
| **Substantiation Status** | **Unsubstantiated (Database schema only; workflow fails fundamental Part 11 criteria)** |
| **Regulatory & Governance Risk** | **Critical.** Claiming 21 CFR Part 11 compliance for simple database flag flips is a major regulatory compliance violation. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Implement `TASK-P0-04` (Four-Eyes principle) and `TASK-P3-01` (Part 11 signature modal with password re-entry).<br>**Safe Wording:** *"Electronic review and approval schema designed to support 21 CFR Part 11 controls; formal electronic signature ceremony under development."* |

---

### CLAIM-07: "One-Click Deliverable Compilation (DOCX, XLSX, PDF/A)"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"One-Click Deliverable Compilation generating audit-ready DOCX, XLSX, and PDF/A validation packages with embedded source references."* |
| **Locations Found** | [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md), [`frontend/src/pages/Export/ExportPackage.tsx`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/frontend/src/pages/Export/ExportPackage.tsx) |
| **Supporting Evidence** | SQLAlchemy model `ReportExport` exists in [`backend/app/models/export.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/models/export.py). |
| **Contradictory Evidence** | In `ExportPackage.tsx:L58-L68`, clicking "Download" runs:
```tsx
const handleDownload = (format: string) => {
  setIsExporting(true);
  setTimeout(() => {
    setIsExporting(false);
    alert(`Generating ${format.toUpperCase()} package... In production, this compiles the complete validation package...`);
  }, 1200);
};
```
No backend export endpoints exist (`router.py` mounts no export routes). No report compilation engine exists. |
| **Substantiation Status** | **Unsubstantiated (Browser alert placeholder)** |
| **Regulatory & Governance Risk** | **High.** Creates false expectation of functional export capabilities during demonstrations. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Implement `TASK-P1-05` (backend export service and real file download handler).<br>**Safe Wording:** *"Export packaging interface scaffolded; automated multi-document compilation engine currently under construction."* |

---

### CLAIM-08: "Provider-Independent AI Gateway (OpenAI, Anthropic, Azure, Google)"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"Enterprise AI Gateway supporting hot-swappable providers including OpenAI, Anthropic Claude, Azure OpenAI, and Google Vertex AI."* |
| **Locations Found** | [`docs/ARCHITECTURE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/ARCHITECTURE.md), [`docs/PLATFORM_MEETING_GUIDE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/PLATFORM_MEETING_GUIDE.md) |
| **Supporting Evidence** | Abstract base class `LLMProvider` and factory `LLMService` exist in [`backend/app/framework/llm.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/framework/llm.py). `MockLLMProvider` and `OpenAIProvider` are implemented. |
| **Contradictory Evidence** | `AnthropicProvider`, `AzureProvider`, and `GoogleProvider` classes **do not exist**. In `LLMService.__init__`, configuring any provider other than `openai` or `mock` logs a warning and silently falls back to `MockLLMProvider`. |
| **Substantiation Status** | **Partially Substantiated (Architecture exists; 2 providers implemented, 3 missing)** |
| **Regulatory & Governance Risk** | **Low to Medium.** Configuring `LLM_PROVIDER=anthropic` produces mock responses rather than real inference, which can confuse deployment teams. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Implement provider adapters for Anthropic and Azure or update configuration schema to explicitly reject unsupported provider keys.<br>**Safe Wording:** *"Pluggable LLM interface supporting OpenAI and local Mock providers; Anthropic and Azure adapters planned."* |

---

### CLAIM-09: "Enterprise Security: Role-Based Access Control and Tenant Isolation"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"Enterprise-grade security featuring strict multi-tenant isolation, cryptographically secure sessions, and least-privilege RBAC."* |
| **Locations Found** | [`docs/THREAT_MODEL.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/THREAT_MODEL.md), [`docs/ARCHITECTURE.md`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/ARCHITECTURE.md) |
| **Supporting Evidence** | JWT tokens signed via HMAC-SHA256, bcrypt password hashing, `ProjectMember` association table with role enumerations. |
| **Contradictory Evidence** | Code inspection revealed:
1. `_require_project_write_access` has a `pass` flaw allowing unauthorized project mutations (`HIGH-01`).
2. `GET /api/v1/jobs` and `GET /api/v1/audit` leak records across all projects and tenants (`CRIT-01`).
3. Default hardcoded `APP_SECRET_KEY` in `config.py` allows JWT forgery (`CRIT-02`).
4. `LocalStorageBackend._full_path` has directory traversal vulnerability (`CRIT-03`). |
| **Substantiation Status** | **Partially Substantiated (Security framework designed, but compromised by 4 critical/high vulnerabilities)** |
| **Regulatory & Governance Risk** | **Critical.** Claiming enterprise-grade security while exploitable authorization and traversal flaws exist creates severe legal and security exposure. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Remediate `TASK-P0-02`, `TASK-P0-03`, `TASK-P0-05`, and `TASK-P0-06`.<br>**Safe Wording:** *"Security architecture featuring JWT authentication and role-based data models; multi-tenant hardening and security boundary audit currently underway."* |

---

### CLAIM-10: "GenQuantaa × ICMR First in the World Challenge 2026: Protein Screening & Validation"

| Field | Detail |
| :--- | :--- |
| **Claim Text** | *"High-throughput protein-embedding generation, computational screening, candidate ranking, and experimental biological validation."* |
| **Locations Found** | User Audit Prompt Scope & Reference Documents |
| **Supporting Evidence** | None in this repository. |
| **Contradictory Evidence** | Thorough ripgrep and directory analysis across the entire workspace confirmed zero bioinformatics, FASTA, ESM, AlphaFold, molecular docking, or ICMR project code, files, or dependencies. |
| **Substantiation Status** | **Not Applicable (Outside Scope of this Codebase)** |
| **Regulatory & Governance Risk** | **Informational.** Conflating CSV Copilot with biological research would create false expectations regarding software capabilities. |
| **Corrective Action & Safe Wording** | **Corrective Action:** Explicitly document boundary: *"This repository is strictly the computerized system validation (CSV Copilot) automation engine. The ICMR protein-discovery research initiative resides in a separate research repository."* |

---

## 3. Claims Summary Matrix

| Claim ID | Stated Capability | Claim Location | Actual Implementation State | Substantiation Status | Regulatory Risk Level |
| :---: | :--- | :--- | :--- | :---: | :---: |
| **CLAIM-01** | 10 Specialized AI Agents | Docs / Meeting Guide | 2 Celery workers (Document Parsing & Requirements Extractor) | **Partially Substantiated** | High |
| **CLAIM-02** | 100% Audit Completeness | Frontend Dashboard | Static UI text; audit table exists but leaks cross-project data | **Partially Substantiated** | **Critical** |
| **CLAIM-03** | GAMP 5 FMEA Risk Engine | Docs / Readme | SQLAlchemy model only; 0 endpoints, 0 workers, 0 UI | **Unsubstantiated** | High |
| **CLAIM-04** | Bidirectional RTM Matrix | Docs / Matrix UI | Frontend renders synthetic JavaScript loop IDs (`RSK-001`) | **Unsubstantiated** | High |
| **CLAIM-05** | Document Parsers Verified (8/8) | Implementation Status | 8 tests pass, but all 8 test only TXT; PDF/DOCX/XLSX untested | **Partially Substantiated** | Medium |
| **CLAIM-06** | 21 CFR Part 11 Electronic Signatures | Docs / Threat Model | Simple REST POST; no password re-entry; self-approval allowed | **Unsubstantiated** | **Critical** |
| **CLAIM-07** | One-Click Deliverable Export | Docs / Export UI | Frontend button triggers 1.2s `setTimeout` and `alert()` | **Unsubstantiated** | High |
| **CLAIM-08** | Multi-Provider AI Gateway | Docs / Architecture | OpenAI and Mock work; Anthropic/Azure fall back to Mock | **Partially Substantiated** | Low |
| **CLAIM-09** | Enterprise RBAC & Isolation | Docs / Threat Model | JWT/roles exist, but 4 critical authorization/traversal flaws present | **Partially Substantiated** | **Critical** |
| **CLAIM-10** | ICMR Protein Screening & Biology | User Reference Scope | 0 bioinformatics files or code in repository | **Not Applicable** | Info |

---

## 4. Policy for Marketing, Demonstration, and Regulatory Communications

To ensure ethical compliance, protect against legal liability, and satisfy regulatory authorities (FDA, EMA, ISO auditors), the following rules must be enforced across all documentation, pitch decks, user interfaces, and customer communications:

1. **Never use the terms "Validated", "GxP Compliant", or "21 CFR Part 11 Certified" to describe unreleased or unverified software.** Software is not "certified" by the FDA; it must be qualified and validated by the regulated user organization in its specific operating environment. Safe terminology: *"Designed to support GAMP 5 and 21 CFR Part 11 compliance requirements."*
2. **Never present synthetic client-side data loops as "live AI results" or "real-time traceability" without explicit labeling.** If a UI feature is a prototype, display a visible badge: `[DEMO PROTOTYPE - STATIC DATA]`.
3. **Remove hardcoded KPI claims (e.g., "100% Audit Completeness") from the frontend.** Display real computed metrics or a `Data Pending` state.
4. **Ensure product claims match verified code paths.** Before publishing release notes or documentation claiming a feature (e.g., FMEA Risk Engine, Report Generation), verify that the API endpoints and tests are merged and passing in the build pipeline.

---
*End of Report 8 (Claims and Evidence Register).*
