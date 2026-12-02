# GENQUANTAA CSV COPILOT — CODEBASE IMPLEMENTATION PLAN
## Document Compliance Intelligence & Multi-Methodology Pharmaceutical Risk Management

**System**: GENQUANTAA CSV COPILOT  
**Document Version**: 1.0.0  
**Classification**: GxP Software Lifecycle Design & Implementation Specification  
**Governing Regulations**: 21 CFR Part 11, EU GMP Annex 11, EU GMP Annex 15, GAMP 5 Second Edition, ICH Q9(R1), ICH Q10, ISO 14971, NIST CSF 2.0, NIST AI RMF 1.0, EU AI Act (Regulation EU 2024/1689)

---

## 1. Existing Architecture Discovered

### 1.1 Technology Stack & Architectural Patterns
- **Backend**: Python 3.11, FastAPI (async/await), SQLAlchemy 2.0 (dual SQLite WAL and PostgreSQL compatibility), Pydantic v2 schemas.
- **NoSQL / Document Layer**: MongoDB Atlas integration via Beanie ODM (`UserDocument`, `ProjectDocument`, `RequirementDocument`, `RiskDocument`, etc.) with dual-persistence patterns.
- **Frontend**: React 19, TypeScript, Vite, Tailwind CSS, Lucide React icons, React Router DOM v7, TanStack Query, Axios.
- **AI Gateway**: Provider-independent abstraction (`LLMProvider`, `LLMRequest`, `LLMResponse`) supporting Google Gemini (`GoogleGeminiProvider` with exponential backoff & failover chain), OpenAI, and deterministic `MockLLMProvider` for offline test suites.
- **Storage**: Local filesystem storage (`uploads/`) with S3/MinIO pluggable backend.
- **Security & Integrity**: Passlib/Bcrypt password hashing, JWT stateless access tokens, SHA-256 document hashing & cryptographic digest verification, immutable audit trail with actor/action tracking.

### 1.2 Existing Modules & Reusable Services
1. **Authentication & RBAC**: Roles (`administrator`, `csv_engineer`, `qa_reviewer`, `system_owner`, `auditor`) with segregation of duties (Four-Eyes principle) and dual-signature approval gates.
2. **Project Management**: Multi-project lifecycle, GxP classification, AI governance tiering, team membership access control.
3. **Document Ingestion & Parsing**: Multi-format document parser (`PDF`, `DOCX`, `XLSX`, `TXT`) extracting structural text blocks and `SourceAnchor` coordinates (page number, bounding box, text offset).
4. **AI Requirements Extraction**: LLM-assisted requirement extraction with ambiguity detection, GxP categorization, and versioning.
5. **Risk Assessment (Baseline FMEA)**: 1-5 scale for Severity, Occurrence, Detectability; deterministic RPN calculation ($RPN = S \times O \times D$); pre-mitigation and post-mitigation scoring.
6. **Validation Test Protocols**: IQ/OQ/PQ test case authoring, step-by-step test execution recording, evidence attachments, and execution status tracking.
7. **Requirements Traceability Matrix (RTM)**: Bidirectional linkage across Requirements $\leftrightarrow$ Risks $\leftrightarrow$ Test Cases $\leftrightarrow$ Test Executions $\leftrightarrow$ Deviations with coverage and gap calculations.
8. **Deviations & CAPA**: Root cause investigation, CAPA action assignment, impact assessment, and formal closure workflows.
9. **21 CFR Part 11 Compliance Agent**: Audit of technical and procedural controls against Predicate Rules, open vs closed system evaluation, deliverable compilation.
10. **EU AI Act Governance**: Classification of AI computerized systems across Annex III tiers, risk classification, and quality management requirements.
11. **Immutable Audit Trail**: Event sourcing for every state transition and document change with SHA-256 fingerprints.
12. **Export Engine**: Export of validation dossiers into DOCX, XLSX, and JSON packages.

---

## 2. New Components Required

### 2.1 Capability A: AI-Powered Document Compliance Intelligence Agent
1. **Regulatory Knowledge Base Service & Models**:
   - `RegulatoryStandard`: Catalog of 12+ international standards (ICH Q9(R1), ICH Q10, GAMP 5, FDA CSA, EU GMP Annex 11/15, 21 CFR Part 11, ALCOA+, NIST CSF 2.0, ISO 27001, NIST AI RMF, ISO 42001, EU AI Act).
   - `RegulatoryVersion`: Publication, effective dates, official source URLs, checksums, and approval tracking.
   - `RegulatoryClause`: Structured clauses/articles with mandatory flags, criticality tiers (Critical, Major, Minor), guidance notes, and verification status (`OFFICIAL_VERIFIED`, `PENDING_VERIFICATION`).
2. **Document Classification Engine**:
   - Comprehensive multi-class categorizer covering 35+ document types across CSV/Validation, Pharma Quality/QMS, and Security/AI.
   - Confidence scoring, automated metadata extraction (department, process, version, referenced standards), and user manual correction workflow.
3. **Regulatory Applicability Recommendation Engine**:
   - Rule-based and LLM-augmented recommendation of applicable standards based on document classification, system category (GAMP 1-5), and intended use.
4. **Compliance Assessment Engine & Deterministic Completeness Calculator**:
   - Ingests document text against selected regulatory clauses.
   - Evaluates each requirement against 6 standardized statuses:
     - `FULLY_ADDRESSED`
     - `PARTIALLY_ADDRESSED`
     - `NOT_ADDRESSED`
     - `NOT_APPLICABLE`
     - `UNABLE_TO_VERIFY`
     - `PENDING_REVIEW`
   - Exact source citations: Page number, section, paragraph, and table/cell coordinates.
   - **Deterministic Completeness Formula**:
     $$\text{Completeness } \% = \frac{\sum (\text{Fully Addressed} \times 1.0) + \sum (\text{Partially Addressed} \times 0.5)}{\text{Total Applicable Requirements}} \times 100$$
     *(Note: `NOT_APPLICABLE` clauses are excluded from the denominator; AI never hallucinates the percentage).*
5. **Gap Remediation & Traceability Bridge**:
   - Automatically generates gap summaries and actionable remediation recommendations.
   - One-click action to convert any compliance gap/finding directly into a Risk item, Deviation, or CAPA.

### 2.2 Capability B: Multi-Methodology Pharmaceutical Risk Intelligence Agent
1. **8 Dedicated Risk Methodologies**:
   - **FMEA (Failure Mode and Effects Analysis)**: Preserves existing 1-5 Severity, Occurrence, Detectability scale with $RPN = S \times O \times D$.
   - **5x5 Risk Matrix**: Severity (1-5) $\times$ Likelihood (1-5) yielding Low, Medium, High, Critical risk matrix heatmap.
   - **HAZOP (Hazard and Operability Study)**: Process nodes, parameters (Flow, Temperature, Pressure, Level, Composition, Time, Operation), standard guide words (NO/NOT, MORE, LESS, AS WELL AS, PART OF, REVERSE, OTHER THAN), deviations, causes, consequences, safeguards.
   - **Fault Tree Analysis (FTA)**: Top Undesired Event, Intermediate Events, Basic Events, Logic Gates (AND gate, OR gate, Voting gate), minimal cut set analysis.
   - **HACCP (Hazard Analysis Critical Control Point)**: Process steps, biological/chemical/physical/data hazards, Critical Control Points (CCPs), critical limits, monitoring procedures, corrective actions.
   - **Bowtie Analysis**: Central Hazard / Top Event, Threat pathways (left side), Preventive Barriers, Consequence pathways (right side), Mitigating/Recovery Barriers.
   - **Cybersecurity Risk Assessment (NIST CSF 2.0)**: Functions (Govern, Identify, Protect, Detect, Respond, Recover), threat agents, asset vulnerabilities, likelihood/impact scoring.
   - **AI Risk Assessment (NIST AI RMF 1.0)**: 4 Core Functions (GOVERN, MAP, MEASURE, MANAGE), AI-specific risks (algorithmic bias, data drift, hallucination, lack of explainability, human-in-the-loop failure).
2. **Risk Methodology Recommender**:
   - Explainable AI recommendation engine evaluating system nature, GAMP category, hardware/software balance, process complexity, and lifecycle phase.
3. **Unified Pharmaceutical Risk Register & Mitigation Tracker**:
   - Cross-methodology consolidated register with normalized risk tiers (Low, Medium, High, Critical).
   - Actionable mitigation tracking: preventive vs detective vs corrective actions, assignees, due dates, re-scoring (pre- vs post-mitigation), and QA verification of effectiveness.

---

## 3. Database Schema Changes

### 3.1 SQLAlchemy Models (SQLite / PostgreSQL)
1. **`backend/app/models/regulatory.py`**:
   - `RegulatoryStandard`: Primary key UUID, `code`, `name`, `issuing_body`, `category`, `jurisdiction`, `is_binding`, `status`.
   - `RegulatoryVersion`: Primary key UUID, `standard_id` (FK), `version_label`, `publication_date`, `effective_date`, `checksum`, `official_source_url`, `is_current`.
   - `RegulatoryClause`: Primary key UUID, `version_id` (FK), `clause_number`, `title`, `official_text`, `guidance_notes`, `is_mandatory`, `verification_status`, `weight`, `applicability_criteria` (JSON).
2. **`backend/app/models/compliance.py`**:
   - `DocumentClassification`: Primary key UUID, `document_id` (FK), `project_id` (FK), `detected_category`, `detected_doc_type`, `confirmed_doc_type`, `confidence_score`, `detected_metadata` (JSON), `classification_rationale`.
   - `ComplianceAssessment`: Primary key UUID, `document_id` (FK), `project_id` (FK), `standard_version_ids` (JSON), `assessment_status`, `completeness_score` (Float), `coverage_summary` (JSON), `executive_summary`, `assessed_by_id` (FK), `reviewed_by_id` (FK), `approved_by_id` (FK).
   - `ComplianceFinding`: Primary key UUID, `assessment_id` (FK), `clause_id` (FK), `status`, `confidence`, `evaluation_notes`, `gap_description`, `remediation_recommendation`, `severity`, `is_accepted`, `converted_to_risk_id`, `converted_to_deviation_id`.
   - `ComplianceEvidence`: Primary key UUID, `finding_id` (FK), `page_number`, `section_number`, `paragraph_number`, `cell_reference`, `quoted_text`, `anchor_coordinates` (JSON).
3. **`backend/app/models/risk.py` Extensions**:
   - Added `methodology`: String(64) default `"fmea"`.
   - Added `methodology_data`: JSON structure for methodology-specific trees, nodes, guide words, or barrier tables.
   - Added `category`: String(64) (e.g., `GAMP_SW`, `DATA_INTEGRITY`, `PATIENT_SAFETY`, `CYBERSECURITY`, `AI_ETHICS_BIAS`).
   - Added `source_finding_id`: UUID nullable link to `ComplianceFinding`.
   - Added `normalized_risk_level`: String(32) (`Low`, `Medium`, `High`, `Critical`).
   - Added `gamp_category`: Integer nullable (1, 3, 4, 5).
   - Added `lifecycle_phase`: String(64) nullable (`Concept`, `Project`, `Operation`, `Retirement`).
   - `RiskMitigation`: Model for specific mitigation actions with target dates, completion status, and QA effectiveness verification.
   - `RiskReview`: Model for ICH Q9(R1) periodic reviews and electronic signatures.
   - `RiskMethodologyRecommendation`: Model storing AI recommendation audits.

### 3.2 MongoDB Beanie Models
- Mirror collections added to `backend/app/models/mongo_documents.py`:
  - `RegulatoryStandardDocument`, `RegulatoryClauseDocument`
  - `DocumentClassificationDocument`, `ComplianceAssessmentDocument`, `ComplianceFindingDocument`
  - Extended `RiskDocument` with `methodology`, `methodology_data`, `normalized_risk_level`, `mitigations`.

---

## 4. API Endpoints Design

### 4.1 Document Compliance Intelligence (`/api/v1/document-intelligence`)
- `GET /api/v1/regulatory/standards`: List all regulatory standards with versions and clause counts.
- `GET /api/v1/regulatory/standards/{code}/clauses`: Get clauses for a specific standard.
- `POST /api/v1/regulatory/clauses`: Admin endpoint to create/update regulatory clauses.
- `POST /api/v1/projects/{project_id}/documents/{document_id}/classify`: Trigger or retrieve document classification.
- `PATCH /api/v1/projects/{project_id}/documents/{document_id}/classification`: User manual correction of document type.
- `GET /api/v1/projects/{project_id}/documents/{document_id}/applicable-standards`: Recommends applicable standards.
- `POST /api/v1/projects/{project_id}/documents/{document_id}/assess`: Trigger asynchronous compliance assessment against selected standards.
- `GET /api/v1/projects/{project_id}/documents/{document_id}/assessment`: Retrieve assessment report with findings, exact citations, and deterministic completeness score.
- `POST /api/v1/projects/{project_id}/compliance-findings/{finding_id}/convert-to-risk`: Convert finding directly to a Risk item in any chosen methodology.
- `POST /api/v1/projects/{project_id}/compliance-findings/{finding_id}/convert-to-deviation`: Convert finding to a Deviation.

### 4.2 Multi-Methodology Risk Intelligence (`/api/v1/projects/{project_id}/risks`)
- `GET /api/v1/projects/{project_id}/risks/methodology/{methodology}`: Filter risks by methodology.
- `POST /api/v1/projects/{project_id}/risks/recommend-methodology`: AI recommendation with explainable rationale.
- `POST /api/v1/projects/{project_id}/risks/{risk_id}/mitigations`: Add mitigation action.
- `PATCH /api/v1/projects/{project_id}/risks/{risk_id}/mitigations/{mitigation_id}`: Update mitigation status & verify effectiveness.
- `GET /api/v1/projects/{project_id}/risks/register/consolidated`: Full ICH Q9(R1) unified risk register with normalized risk tiers and summary metrics.

---

## 5. Frontend Architecture & UI Components

### 5.1 Document Intelligence Workspace (`frontend/src/pages/DocumentIntelligence/`)
1. **Document Upload & Classification Stepper**:
   - Step 1: Upload (file drag-and-drop, SHA-256 fingerprint display, duplicate warning).
   - Step 2: Metadata (department, document ID, version, process).
   - Step 3: Classification confirmation with confidence badge and category override dropdown (35+ types).
   - Step 4: Regulatory applicability selector with pre-checked recommended standards.
   - Step 5: Assessment execution and progress indicator.
2. **Compliance Assessment Dashboard**:
   - Executive score card with deterministic completeness %, status distribution donut/bar chart, critical gap alert.
   - Requirement-by-requirement table with filter by status (`FULLY_ADDRESSED`, `PARTIALLY_ADDRESSED`, `NOT_ADDRESSED`, `NOT_APPLICABLE`, `UNABLE_TO_VERIFY`).
   - Finding Detail Drawer: Exact page/section citations, quoted excerpt, gap analysis, recommended remediation.
   - One-click "Convert to Risk" and "Convert to Deviation" actions.
3. **Regulatory Knowledge Base Explorer**:
   - Filter by standard (ICH Q9(R1), GAMP 5, 21 CFR Part 11, EU Annex 11, etc.), view verified clauses, official text, and guidance notes.

### 5.2 Multi-Methodology Risk Intelligence Workspace (`frontend/src/pages/Risks/`)
1. **Methodology Switcher & AI Advisor**:
   - Interactive recommendation modal suggesting optimal methodology based on system parameters.
2. **Dedicated Methodology Views**:
   - **FMEA**: Classic tabular view with 1-5 S/O/D sliders and RPN calculation.
   - **5x5 Matrix**: Interactive $5 \times 5$ heatmap grid.
   - **HAZOP**: Node $\rightarrow$ Parameter $\rightarrow$ Guide Word $\rightarrow$ Deviation worksheet.
   - **Fault Tree (FTA)**: Logic gate tree visualizer (AND/OR gates).
   - **HACCP**: Process step hazard and CCP table with critical limits.
   - **Bowtie**: Left-threat $\rightarrow$ Top Event $\rightarrow$ Right-consequence barrier visualization.
   - **Cybersecurity**: NIST CSF 2.0 6-function evaluation cards.
   - **AI Risk**: NIST AI RMF (GOVERN, MAP, MEASURE, MANAGE) cards with bias/drift/hallucination checks.
3. **Consolidated Risk Register & Mitigation Tracker**:
   - Unified tabular view across all 8 methodologies with normalized risk levels (`Low`, `Medium`, `High`, `Critical`).
   - Mitigation action management with verification of effectiveness.

---

## 6. Implementation Sequence & Execution Phasing

- **Phase 1: Database Models & Seed Data**:
  - Implement `regulatory.py` and `compliance.py` SQLAlchemy models.
  - Extend `risk.py` with multi-methodology columns, `RiskMitigation`, and `RiskReview`.
  - Update `mongo_documents.py` for Beanie compatibility.
  - Seed initial regulatory standards with authoritative clauses (ICH Q9(R1), GAMP 5, 21 CFR Part 11, EU Annex 11, ALCOA+, NIST CSF 2.0, NIST AI RMF).
- **Phase 2: Backend Engines & Services**:
  - Implement `document_classifier.py` (35+ types, metadata extraction).
  - Implement `applicability_engine.py` (standard matching rules).
  - Implement `compliance_assessment_engine.py` (clause-by-clause analysis, exact citations).
  - Implement `completeness_calculator.py` (deterministic mathematical formulas).
  - Implement `risk_engine/` (8 methodology evaluators, recommendation engine, finding-to-risk bridge).
- **Phase 3: API Endpoints & Route Registration**:
  - Implement `document_intelligence.py` router.
  - Update `risks.py` router with multi-methodology and mitigation endpoints.
  - Register all routers in `api/v1/router.py`.
- **Phase 4: Frontend Implementation**:
  - Create `DocumentIntelligencePage` and components.
  - Upgrade `RiskAssessmentPage` with methodology selector, dedicated methodology editors, and consolidated register.
  - Update `AppLayout.tsx` and `App.tsx` navigation.
- **Phase 5: Verification & Documentation Deliverables**:
  - Execute backend unit and integration test suites.
  - Run `npm run build` on frontend to verify TypeScript compliance.
  - Author all 9 required documentation deliverables.

---

## 7. Identified Risks & Backward Compatibility Safeguards

1. **Existing FMEA Risk Compatibility**: Existing risks in the database have `methodology=NULL` or default to `"fmea"`. The schema uses a default value of `"fmea"` and preserves the existing `pre_mitigation_scores` and `rpn` calculations without breaking existing projects.
2. **Dual-Database Parity**: Systems running either SQLite/PostgreSQL or MongoDB Atlas will both execute seamlessly via unified service adapters.
3. **Deterministic Score Integrity**: AI generates textual findings and citations; the backend explicitly executes the mathematical calculation for completeness and risk levels.
4. **Four-Eyes Segregation of Duties**: AI cannot sign or approve assessments or risk mitigations. Only authenticated human users with QA Reviewer or Administrator roles can approve records.

