# GENQUANTAA CSV COPILOT — DATABASE SCHEMA CHANGES
## Schema Alterations, Models, and Storage Specifications

**System**: GENQUANTAA CSV COPILOT  
**Release Version**: 2.0.0-GxP  
**Engines Supported**: PostgreSQL 16+, SQLite 3 (WAL mode), MongoDB Atlas (Beanie ODM)

---

## 1. Summary of Database Schema Changes

| Table / Collection | Engine | Change Type | Description |
|---|---|---|---|
| `regulatory_standards` | SQL / Mongo | **NEW** | Stores international standards (code, name, body, category, jurisdiction, binding flag). |
| `regulatory_versions` | SQL / Mongo | **NEW** | Stores version labels, publication/effective dates, official source URLs, and approvals. |
| `regulatory_clauses` | SQL / Mongo | **NEW** | Stores official clause text, guidance notes, mandatory flags, criticality, and weight. |
| `document_classifications` | SQL / Mongo | **NEW** | Stores detected category, confirmed type (35+ types), confidence, and extracted metadata. |
| `compliance_assessments` | SQL / Mongo | **NEW** | Master assessment records with deterministic completeness %, applied standards, summaries. |
| `compliance_findings` | SQL / Mongo | **NEW** | Requirement-level evaluations with 6 standardized statuses, gap descriptions, and remediation. |
| `compliance_evidence` | SQL / Mongo | **NEW** | Exact source citations (page, section, paragraph, quoted excerpt). |
| `risks` | SQL / Mongo | **EXTENDED** | Added `methodology`, `methodology_data`, `normalized_risk_level`, `source_finding_id`. |
| `risk_mitigations` | SQL / Mongo | **NEW** | Actionable risk mitigation items, due dates, assignees, and QA effectiveness verification. |
| `risk_reviews` | SQL / Mongo | **NEW** | Formal ICH Q9(R1) periodic reviews and electronic signature linkage. |
| `risk_methodology_recommendations` | SQL / Mongo | **NEW** | Audit log of AI methodology recommendations with explainable rationale. |

---

## 2. Table Specifications (SQLAlchemy / PostgreSQL / SQLite)

### 2.1 Regulatory Standards & Clauses

```sql
CREATE TABLE regulatory_standards (
    id UUID PRIMARY KEY,
    code VARCHAR(64) UNIQUE NOT NULL,
    name VARCHAR(256) NOT NULL,
    issuing_body VARCHAR(128) NOT NULL,
    category VARCHAR(64) NOT NULL,
    description TEXT,
    jurisdiction VARCHAR(64) NOT NULL DEFAULT 'GLOBAL',
    is_binding BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE',
    scope TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE TABLE regulatory_versions (
    id UUID PRIMARY KEY,
    standard_id UUID REFERENCES regulatory_standards(id) ON DELETE CASCADE NOT NULL,
    version_label VARCHAR(64) NOT NULL,
    publication_date TIMESTAMP WITH TIME ZONE,
    effective_date TIMESTAMP WITH TIME ZONE,
    official_source_url VARCHAR(1024),
    document_checksum VARCHAR(128),
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    approved_by_id UUID REFERENCES users(id),
    approved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE TABLE regulatory_clauses (
    id UUID PRIMARY KEY,
    version_id UUID REFERENCES regulatory_versions(id) ON DELETE CASCADE NOT NULL,
    clause_number VARCHAR(64) NOT NULL,
    title VARCHAR(256) NOT NULL,
    official_text TEXT NOT NULL,
    guidance_notes TEXT,
    is_mandatory BOOLEAN NOT NULL DEFAULT TRUE,
    verification_status VARCHAR(32) NOT NULL DEFAULT 'OFFICIAL_VERIFIED',
    criticality VARCHAR(32) NOT NULL DEFAULT 'MAJOR',
    weight FLOAT NOT NULL DEFAULT 1.0,
    applicability_criteria JSON,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_reg_clause_ver_num ON regulatory_clauses(version_id, clause_number);
```

### 2.2 Document Classification & Compliance Assessment

```sql
CREATE TABLE document_classifications (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES source_documents(id) ON DELETE CASCADE NOT NULL,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE NOT NULL,
    detected_category VARCHAR(64) NOT NULL,
    detected_doc_type VARCHAR(64) NOT NULL,
    confirmed_doc_type VARCHAR(64) NOT NULL,
    confidence_score FLOAT NOT NULL DEFAULT 0.0,
    extracted_doc_id VARCHAR(128),
    extracted_version VARCHAR(64),
    department VARCHAR(128),
    organization VARCHAR(128),
    process_name VARCHAR(256),
    intended_purpose TEXT,
    jurisdiction VARCHAR(64),
    main_sections JSON,
    referenced_standards JSON,
    key_topics JSON,
    classification_rationale TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_doc_class_doc_proj ON document_classifications(document_id, project_id);

CREATE TABLE compliance_assessments (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE NOT NULL,
    document_id UUID REFERENCES source_documents(id) ON DELETE CASCADE NOT NULL,
    assessment_version INT NOT NULL DEFAULT 1,
    status VARCHAR(32) NOT NULL DEFAULT 'QUEUED',
    applied_standards JSON NOT NULL,
    completeness_score FLOAT NOT NULL DEFAULT 0.0,
    coverage_summary JSON NOT NULL,
    executive_summary TEXT,
    gap_summary TEXT,
    overall_recommendations JSON,
    assessed_by_id UUID REFERENCES users(id),
    reviewed_by_id UUID REFERENCES users(id),
    approved_by_id UUID REFERENCES users(id),
    approved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_comp_assess_proj_doc ON compliance_assessments(project_id, document_id);

CREATE TABLE compliance_findings (
    id UUID PRIMARY KEY,
    assessment_id UUID REFERENCES compliance_assessments(id) ON DELETE CASCADE NOT NULL,
    clause_id UUID REFERENCES regulatory_clauses(id) ON DELETE CASCADE NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'PENDING_REVIEW',
    confidence FLOAT NOT NULL DEFAULT 1.0,
    evaluation_notes TEXT NOT NULL,
    gap_description TEXT,
    remediation_recommendation TEXT,
    severity VARCHAR(32) NOT NULL DEFAULT 'MAJOR',
    is_accepted BOOLEAN NOT NULL DEFAULT FALSE,
    user_override_status VARCHAR(32),
    user_comment TEXT,
    converted_to_risk_id UUID,
    converted_to_deviation_id UUID,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_comp_finding_assess_clause ON compliance_findings(assessment_id, clause_id);
CREATE INDEX ix_comp_finding_status ON compliance_findings(status);

CREATE TABLE compliance_evidence (
    id UUID PRIMARY KEY,
    finding_id UUID REFERENCES compliance_findings(id) ON DELETE CASCADE NOT NULL,
    page_number INT,
    section_number VARCHAR(64),
    paragraph_number INT,
    cell_reference VARCHAR(64),
    quoted_text TEXT NOT NULL,
    anchor_coordinates JSON,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
```

### 2.3 Multi-Methodology Risk & Mitigation Extensions

```sql
ALTER TABLE risks ADD COLUMN methodology VARCHAR(64) NOT NULL DEFAULT 'fmea';
ALTER TABLE risks ADD COLUMN methodology_data JSON;
ALTER TABLE risks ADD COLUMN normalized_risk_level VARCHAR(32);
ALTER TABLE risks ADD COLUMN category VARCHAR(64);
ALTER TABLE risks ADD COLUMN gamp_category INT;
ALTER TABLE risks ADD COLUMN lifecycle_phase VARCHAR(64);
ALTER TABLE risks ADD COLUMN source_finding_id UUID;

CREATE INDEX ix_risk_project_methodology ON risks(project_id, methodology);

CREATE TABLE risk_mitigations (
    id UUID PRIMARY KEY,
    risk_id UUID REFERENCES risks(id) ON DELETE CASCADE NOT NULL,
    action_title VARCHAR(256) NOT NULL,
    description TEXT NOT NULL,
    mitigation_type VARCHAR(32) NOT NULL DEFAULT 'PREVENTIVE',
    status VARCHAR(32) NOT NULL DEFAULT 'OPEN',
    assigned_to_id UUID REFERENCES users(id),
    target_completion_date TIMESTAMP WITH TIME ZONE,
    actual_completion_date TIMESTAMP WITH TIME ZONE,
    verification_notes TEXT,
    verified_by_id UUID REFERENCES users(id),
    verified_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE TABLE risk_reviews (
    id UUID PRIMARY KEY,
    risk_id UUID REFERENCES risks(id) ON DELETE CASCADE NOT NULL,
    review_type VARCHAR(64) NOT NULL DEFAULT 'PERIODIC_REVIEW',
    review_status VARCHAR(32) NOT NULL DEFAULT 'APPROVED',
    reviewer_id UUID REFERENCES users(id) NOT NULL,
    comments TEXT,
    electronic_signature_id UUID,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE TABLE risk_methodology_recommendations (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE NOT NULL,
    system_name VARCHAR(256) NOT NULL,
    system_type VARCHAR(128),
    gamp_category INT,
    intended_use TEXT,
    recommended_methodology VARCHAR(64) NOT NULL,
    secondary_methodologies JSON,
    rationale TEXT NOT NULL,
    risk_factors JSON,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);
```

