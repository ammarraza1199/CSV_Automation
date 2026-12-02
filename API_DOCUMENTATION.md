# GENQUANTAA CSV COPILOT — API DOCUMENTATION
## REST API Reference for Document Compliance Intelligence & Multi-Methodology Risk Intelligence

**Base URL**: `/api/v1`  
**Authentication**: Bearer JWT (`Authorization: Bearer <access_token>`)  
**Data Format**: JSON (`Content-Type: application/json`)

---

## 1. Document Compliance Intelligence Endpoints

### 1.1 List Regulatory Standards
- **Endpoint**: `GET /api/v1/regulatory/standards`
- **Query Params**: `category` (optional)
- **Response**:
```json
{
  "items": [
    {
      "id": "e4b6c318-7b81-4e4b-9c60-84cbf9b48b11",
      "code": "GAMP_5_ED2",
      "name": "GAMP 5 Second Edition",
      "issuing_body": "ISPE",
      "category": "COMPUTERIZED_SYSTEMS",
      "description": "A Risk-Based Approach to Compliant GxP Computerized Systems...",
      "jurisdiction": "GLOBAL",
      "is_binding": false,
      "status": "ACTIVE",
      "current_version": "Second Edition (2022)",
      "clause_count": 4
    }
  ],
  "total": 8
}
```

### 1.2 Get Standard Clauses
- **Endpoint**: `GET /api/v1/regulatory/standards/{code}/clauses`
- **Response**:
```json
{
  "standard_code": "CFR_21_PART_11",
  "standard_name": "21 CFR Part 11: Electronic Records; Electronic Signatures",
  "version": "Title 21 Chapter I Subchapter A Part 11",
  "clauses": [
    {
      "id": "76d165f1-3316-4fb4-8179-1bf91295b9d7",
      "clause_number": "§ 11.10(e)",
      "title": "Computer-Generated, Time-Stamped Audit Trails",
      "official_text": "Use of secure, computer-generated, time-stamped audit trails...",
      "guidance_notes": "Immutable, append-only audit trail capturing actor, timestamp, old value, and new value.",
      "is_mandatory": true,
      "criticality": "CRITICAL",
      "weight": 2.0,
      "applicability_criteria": {"doc_types": ["URS", "FRS", "DATA_INTEGRITY"]}
    }
  ]
}
```

### 1.3 List Supported Document Types
- **Endpoint**: `GET /api/v1/document-types`
- **Response**: Returns definitions for 35+ GxP types categorized into `CSV_VALIDATION`, `PHARMA_QUALITY`, `SECURITY_AI`, and `OTHER`.

### 1.4 Trigger AI Document Classification
- **Endpoint**: `POST /api/v1/projects/{project_id}/documents/{document_id}/classify`
- **Response**:
```json
{
  "id": "01bcf5a2-9721-4f9e-9d21-f09c73ba93f2",
  "detected_category": "CSV_VALIDATION",
  "detected_doc_type": "URS",
  "confirmed_doc_type": "URS",
  "confidence_score": 0.92,
  "extracted_metadata": {
    "doc_id": "URS-CHROMA-001",
    "version": "2.1",
    "department": "Quality Control & Validation",
    "process_name": "Chromatography Data System User Requirements",
    "main_sections": ["1. Purpose", "2. Scope", "3. Data Integrity & Part 11 Controls", "4. Acceptance Criteria"],
    "referenced_standards": ["GAMP 5", "21 CFR Part 11", "ALCOA+"]
  },
  "classification_rationale": "Classified as URS based on explicit user requirement statements, verification criteria, and Part 11 references."
}
```

### 1.5 Update / Confirm Document Classification
- **Endpoint**: `PATCH /api/v1/projects/{project_id}/documents/{document_id}/classification`
- **Payload**:
```json
{
  "confirmed_doc_type": "URS",
  "department": "Validation Engineering",
  "organization": "Regulated Life Sciences"
}
```

### 1.6 Get Applicable Regulatory Standards
- **Endpoint**: `GET /api/v1/projects/{project_id}/documents/{document_id}/applicable-standards`
- **Response**:
```json
{
  "recommended_standards": [
    {
      "standard_code": "GAMP_5_ED2",
      "standard_name": "GAMP 5 Second Edition",
      "is_mandatory_for_scope": false,
      "is_recommended": true,
      "relevance_level": "HIGH",
      "rationale": "Applies to GxP computerized system validation lifecycle..."
    },
    {
      "standard_code": "CFR_21_PART_11",
      "standard_name": "21 CFR Part 11 (Electronic Records & Signatures)",
      "is_mandatory_for_scope": true,
      "is_recommended": true,
      "relevance_level": "CRITICAL",
      "rationale": "Mandatory for electronic records and signatures subject to FDA regulations..."
    }
  ]
}
```

### 1.7 Execute Compliance Assessment
- **Endpoint**: `POST /api/v1/projects/{project_id}/documents/{document_id}/assess`
- **Payload**:
```json
{
  "standard_codes": ["GAMP_5_ED2", "CFR_21_PART_11", "ICH_Q9_R1", "ALCOA_PLUS"]
}
```
- **Response**:
```json
{
  "assessment_id": "89b78a9c-07e1-4561-bd80-d2c67fe9bb31",
  "status": "COMPLETED",
  "completeness_score": 87.5,
  "coverage_summary": {
    "total_clauses": 16,
    "total_applicable": 15,
    "fully_addressed": 13,
    "partially_addressed": 1,
    "not_addressed": 1,
    "not_applicable": 1,
    "critical_gaps": 1,
    "completeness_score": 87.5
  },
  "executive_summary": "Compliance assessment of URS evaluated 15 applicable regulatory requirements...",
  "recommendations": [
    "Address all CRITICAL findings before issuing the Validation Summary Report.",
    "Link identified gaps into the Project Risk Register as mitigation action items."
  ]
}
```

### 1.8 Get Latest Assessment with Findings and Exact Citations
- **Endpoint**: `GET /api/v1/projects/{project_id}/documents/{document_id}/assessment`
- **Response**: Returns complete assessment, all clause findings with statuses (`FULLY_ADDRESSED`, `PARTIALLY_ADDRESSED`, `NOT_ADDRESSED`, `NOT_APPLICABLE`), exact page citations, and gap descriptions.

### 1.9 Convert Finding to Risk
- **Endpoint**: `POST /api/v1/projects/{project_id}/compliance-findings/{finding_id}/convert-to-risk`
- **Payload**:
```json
{
  "methodology": "fmea" // or matrix_5x5, hazop, fta, haccp, bowtie, cybersecurity_nist, ai_risk_rmf
}
```

### 1.10 Convert Finding to Deviation
- **Endpoint**: `POST /api/v1/projects/{project_id}/compliance-findings/{finding_id}/convert-to-deviation`
- **Payload**:
```json
{
  "title": "Non-conformance with § 11.10(e) audit trail retention",
  "impact_assessment": "Critical risk to electronic record reconstructibility"
}
```

---

## 2. Multi-Methodology Risk Intelligence Endpoints

### 2.1 AI Methodology Recommendation
- **Endpoint**: `POST /api/v1/projects/{project_id}/risks/recommend-methodology`
- **Payload**:
```json
{
  "system_name": "Online Chromatography Ingestion Pipeline",
  "system_type": "Automated Laboratory Pipeline",
  "gamp_category": 4,
  "intended_use": "Automates raw peak integration and data transfer",
  "has_ai_components": false,
  "is_continuous_process": true
}
```
- **Response**:
```json
{
  "recommended_methodology": "hazop",
  "secondary_methodologies": ["fmea", "bowtie"],
  "rationale": "The system governs automated continuous processing...",
  "risk_factors": {
    "process_dynamics": "Continuous",
    "safeguards_criticality": "Critical"
  }
}
```

### 2.2 List Risks by Methodology
- **Endpoint**: `GET /api/v1/projects/{project_id}/risks`
- **Query Params**: `methodology` (`fmea`, `matrix_5x5`, `hazop`, `fta`, `haccp`, `bowtie`, `cybersecurity_nist`, `ai_risk_rmf`), `status`, `page`, `page_size`

### 2.3 Create Multi-Methodology Risk
- **Endpoint**: `POST /api/v1/projects/{project_id}/risks`
- **Payload**:
```json
{
  "methodology": "hazop",
  "failure_mode": "NO / NOT Flow on Buffer Addition Line",
  "cause": "Air pocket in peristaltic pump tubing",
  "effect": "Incomplete chemical buffer conditioning; batch sterility hazard",
  "current_controls": "Pressure transducer alarm and low flow sensor",
  "pre_mitigation_scores": {
    "consequence_severity": 4,
    "likelihood": 3
  },
  "methodology_data": {
    "node": "Buffer Addition Line",
    "parameter": "Flow",
    "guide_word": "NO / NOT",
    "deviation": "No flow during conditioning step",
    "safeguards": "High/low pressure interlocking sensor"
  }
}
```

### 2.4 Add Mitigation Action Item
- **Endpoint**: `POST /api/v1/projects/{project_id}/risks/{risk_id}/mitigations`
- **Payload**:
```json
{
  "action_title": "Install redundant flow sensor with automated cutoff valve",
  "description": "Dual pressure transducer feedback loop preventing unmetered addition",
  "mitigation_type": "PREVENTIVE",
  "target_completion_date": "2026-12-15T00:00:00Z"
}
```

### 2.5 Update Mitigation & QA Verification
- **Endpoint**: `PATCH /api/v1/projects/{project_id}/risks/{risk_id}/mitigations/{mitigation_id}`
- **Payload**:
```json
{
  "status": "VERIFIED_EFFECTIVE",
  "verification_notes": "Qualification execution protocol OQ-004 verified dual transducer interlock cutoff."
}
```

### 2.6 Unified Consolidated Pharmaceutical Risk Register
- **Endpoint**: `GET /api/v1/projects/{project_id}/risks/register/consolidated`
- **Query Params**: `methodology` (optional), `status` (optional)
- **Response**: Returns cross-methodology consolidated risk items with normalized risk levels (`Critical`, `High`, `Medium`, `Low`), summary metric counts, and mitigation status.

