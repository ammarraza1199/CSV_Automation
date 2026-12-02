# GENQUANTAA CSV COPILOT — ARCHITECTURE UPDATES
## System Architecture Specification & Information Flows

**System**: GENQUANTAA CSV COPILOT  
**Document Version**: 2.0.0-GxP  
**Classification**: System Architecture Specification  

---

## 1. System Topology Overview

GENQUANTAA CSV Copilot follows an asynchronous, tiered enterprise architecture designed for GxP computerized validation automation:

```
┌────────────────────────────────────────────────────────────────────────┐
│                          PRESENTATION TIER                             │
│       React 19 + TypeScript + Vite + Tailwind CSS + Lucide Icons       │
├──────────────────────────────────┬─────────────────────────────────────┤
│  Document Intelligence Workspace │  Risk Intelligence Workspace (8 M)  │
│  - 5-Step Ingestion & Classifier │  - Methodology Switcher & Heatmap   │
│  - Completeness Dashboard        │  - AI Methodology Advisor           │
│  - Finding Citations & Actions   │  - Unified Risk Register            │
│  - Regulatory KB Explorer        │  - Mitigation Control Tracker       │
└──────────────────────────────────┴─────────────────────────────────────┘
                                   │
                                   ▼ (REST API / HTTPS / JWT)
┌────────────────────────────────────────────────────────────────────────┐
│                            APPLICATION TIER                            │
│                 FastAPI (Python 3.11) + Async Routers                  │
├──────────────────────────────────┬─────────────────────────────────────┤
│  Document Intelligence Engine    │  Multi-Methodology Risk Engine      │
│  - DocumentClassifier            │  - FMEA / 5x5 Matrix Engine         │
│  - ApplicabilityEngine           │  - HAZOP / FTA / HACCP Engine       │
│  - ComplianceAssessor            │  - Bowtie / Cybersecurity / AI RMF  │
│  - CompletenessCalculator        │  - MethodologyRecommender           │
│    (Deterministic Mathematical)  │  - FindingToRiskBridge              │
├──────────────────────────────────┴─────────────────────────────────────┤
│  Core Foundation: Auth (RBAC), AuditTrail, Four-Eyes Segregation       │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         ▼                         ▼                         ▼
┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
│   DATABASE TIER  │      │   AI GATEWAY     │      │   STORAGE TIER   │
│ Dual Engine:     │      │ Provider Abstr:  │      │ Pluggable:       │
│ - SQLite (WAL)   │      │ - Google Gemini  │      │ - Local Storage  │
│ - PostgreSQL 16+ │      │ - OpenAI GPT-4o  │      │ - S3 / MinIO     │
│ - MongoDB Beanie │      │ - Mock Determin. │      │ - SHA-256 Digest │
└──────────────────┘      └──────────────────┘      └──────────────────┘
```

---

## 2. Document Compliance Intelligence Information Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Validation Engineer / QA
    participant UI as Frontend Workspace
    participant API as FastAPI Router
    participant Parser as DocumentParser
    participant Classify as DocumentClassifier
    participant AppEngine as ApplicabilityEngine
    participant Assess as ComplianceAssessor
    participant Calc as CompletenessCalculator (Deterministic)
    participant KB as RegulatoryKnowledgeBase
    participant DB as Relational / Document DB

    User->>UI: Selects / Uploads GxP Document (PDF/DOCX/XLSX)
    UI->>API: POST /documents/{id}/classify
    API->>Parser: Extract structural text & SourceAnchors
    API->>Classify: Analyze title, headers & content
    Classify-->>API: Returns detected doc type (35+ types) & confidence
    API->>DB: Store DocumentClassification
    API-->>UI: Display classification + extracted metadata

    User->>UI: Reviews & confirms document type
    UI->>API: GET /documents/{id}/applicable-standards
    API->>AppEngine: Match document type, GAMP category, jurisdiction
    AppEngine-->>UI: Returns recommended standards (ICH, GAMP, 21 CFR, EU Annex, ALCOA+)

    User->>UI: Triggers Compliance Assessment
    UI->>API: POST /documents/{id}/assess (selected standards)
    API->>KB: Retrieve verified regulatory clauses
    API->>Assess: Evaluate each clause against document anchors
    Assess->>Assess: Classify status (Fully, Partially, Not Addressed, etc.)
    Assess->>Assess: Extract exact page/section citations & quotes
    Assess->>Calc: Submit clause findings for score calculation
    Calc->>Calc: Compute completeness % = (sum(W * Factor) / sum(W_applicable)) * 100
    Calc-->>Assess: Deterministic score + coverage breakdown
    Assess->>DB: Save ComplianceAssessment, Findings & Evidence
    API-->>UI: Display Executive Completeness Dashboard & Findings Drawer
```

---

## 3. Multi-Methodology Risk Intelligence Information Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as CSV Engineer / QA
    participant UI as Risk Intelligence UI
    participant API as Risks API Router
    participant Engine as Risk Engine (8 Methodologies)
    participant Recommender as MethodologyRecommender
    participant Bridge as FindingToRiskBridge
    participant DB as Database

    alt Methodology Recommendation
        User->>UI: Clicks "AI Methodology Advisor"
        UI->>API: POST /risks/recommend-methodology (GAMP cat, process, AI flags)
        API->>Recommender: Evaluate risk characteristics conforming to ICH Q9(R1)
        Recommender-->>UI: Primary & secondary methodology recommendations with rationale
    end

    alt Direct Risk Authoring
        User->>UI: Creates risk entry in chosen methodology (e.g. HAZOP, 5x5, Bowtie)
        UI->>API: POST /risks (methodology payload)
        API->>Engine: Calculate deterministic risk level & normalize
        API->>DB: Store Risk + RiskVersion snapshot
        API-->>UI: Render in Unified Risk Register
    end

    alt Finding-to-Risk Conversion
        User->>UI: Clicks "Convert to Risk" on Document Intelligence Finding
        UI->>API: POST /compliance-findings/{id}/convert-to-risk (methodology)
        API->>Bridge: Transform compliance gap into methodology structure
        Bridge->>DB: Create Risk with source_finding_id link
        Bridge->>DB: Create bidirectional TraceLink
        Bridge->>DB: Record Audit Event
        API-->>UI: Return created Risk item
    end

    alt Mitigation & Four-Eyes Acceptance
        User->>UI: Adds Mitigation Action Item
        UI->>API: POST /risks/{id}/mitigations
        API->>DB: Save RiskMitigation (OPEN)
        actor QA as QA Reviewer
        QA->>UI: Verifies mitigation effectiveness
        UI->>API: PATCH /risks/{id}/mitigations/{id} (VERIFIED_EFFECTIVE)
        API->>DB: Apply electronic timestamp & QA user ID
        QA->>UI: Formally accepts risk
        UI->>API: POST /risks/{id}/accept
        API->>DB: Update risk status to 'accepted' with audit trail
    end
```

