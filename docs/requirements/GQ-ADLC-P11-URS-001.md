# GENQUANTAA ADLC — 21 CFR PART 11 COMPLIANCE AGENT
## USER REQUIREMENTS SPECIFICATION (URS)

**Document ID:** `GQ-ADLC-P11-URS-001`  
**Document Title:** User Requirements Specification for 21 CFR Part 11 Compliance Agent  
**Version:** 1.0.0-DRAFT  
**Effective Date:** Pending Approval  
**Approval Status:** **DRAFT — PENDING REGULATED SPONSOR APPROVAL**  
**System Name:** GENQUANTAA CSV Copilot — Automated Deliverables Lifecycle Agent  
**Target Environment:** GxP Life Sciences Validation & Regulatory Compliance  

---

> [!WARNING]
> **Regulatory Notice on Document Governance & Approval:**  
> This specification documents the functional and regulatory requirements governing the Part 11 Compliance Agent. In accordance with 21 CFR § 11.10(a) and GAMP 5 principles, **this document is marked as DRAFT until formally approved, signed, and dated by designated Quality Assurance and System Owner delegates of the regulated sponsor organization**. Full URS compliance cannot be claimed without physical/electronic signature approval from the regulated entity.

---

## 1. Scope, Purpose & Predicate Rules

### 1.1 Purpose
The GENQUANTAA ADLC Part 11 Compliance Agent is designed to assist CSV engineers, validation specialists, and quality managers in assessing, verifying, and generating documentation required to demonstrate compliance of computerized systems with:
* **21 CFR Part 11:** Electronic Records; Electronic Signatures (Subparts A, B, and C).
* **FDA Guidance for Industry:** Part 11, Electronic Records; Electronic Signatures — Scope and Application (August 2003).
* **GAMP 5 (Second Edition):** A Risk-Based Approach to Compliant GxP Computerized Systems.

### 1.2 Predicate Rule Applicability
The agent assesses computerized systems subject to FDA predicate rules, including:
* **21 CFR Part 211:** Current Good Manufacturing Practice for Finished Pharmaceuticals (§§ 211.68, 211.180, 211.194).
* **21 CFR Part 820:** Quality System Regulation for Medical Devices (§§ 820.40, 820.70).
* **21 CFR Part 58:** Good Laboratory Practice for Nonclinical Laboratory Studies.
* **21 CFR Part 312 / 812:** Investigational New Drug / Device Regulations.

---

## 2. User Requirements Specification (P11-URS-01 through P11-URS-10)

```
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| Req ID     | Requirement Title                        | Functional Requirement Statement                                                                   |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-01 | Electronic Records & Signature Intake    | The system shall capture project metadata, predicate rules, electronic record types, open/closed   |
|            |                                          | system architecture, and generate the Part 11 Applicability Intake Assessment (P11-D01).           |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-02 | Regulatory Knowledge Base Integrity      | The system shall retrieve official, uncorrupted regulatory baseline controls from authoritative   |
|            |                                          | FDA sources across all 17 canonical clauses (§§ 11.10(a)-(k), 11.30, 11.50, 11.70, 11.100-300).   |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-03 | Compliance Evaluation & Gap Detection    | The system shall evaluate project requirements, test executions, and evidence against Part 11      |
|            |                                          | controls without granting automated 'Pass' when operational execution evidence is absent.          |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-04 | Append-Only Audit Trail Recording        | The system shall automatically record time-stamped, actor-attributed, tamper-evident audit records|
|            |                                          | for every assessment creation, compliance check, review decision, and deliverable compilation.     |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-05 | Segregation of Duties & Four-Eyes Rule   | The system shall enforce Four-Eyes governance preventing assessment authors and deviation          |
|            |                                          | reporters from approving or closing their own controlled records.                                  |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-06 | Human Review & Remediation Lifecycle     | The system shall allow authorized engineers and QA reviewers to record remediation dispositions,   |
|            |                                          | update finding status, and re-evaluate compliance following corrective actions.                    |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-07 | 12 Regulatory Deliverables Generation    | The system shall compile structured JSON deliverables for P11-D01 through P11-D12 and persist      |
|            |                                          | them into the relational database with versioning and project linkage.                             |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-08 | Compliance Matrix & Multi-Format Export  | The system shall export the Part 11 compliance matrix and deliverables into native XLSX, DOCX,     |
|            |                                          | and CSV formats reflecting actual database records without synthetic placeholders.                |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-09 | Non-Autonomous Electronic Signatures     | The system shall strictly prohibit AI agents from executing electronic signatures or approvals.    |
|            |                                          | Signatures must require human interactive re-authentication and explicit signature meaning.       |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
| P11-URS-10 | Data Immutability & Upload Integrity     | The system shall prevent modification or evidence attachment to finalized test executions,         |
|            |                                          | compute SHA-256 hashes of all uploads, and enforce maximum file size constraints.                  |
+------------+------------------------------------------+----------------------------------------------------------------------------------------------------+
```

---

## 3. Requirement-by-Requirement Traceability Matrix

The table below provides full forward and backward traceability for each requirement defined in `GQ-ADLC-P11-URS-001`:

```
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| Req ID     | Target 21 CFR Ref   | Technical Components          | Verification Test Case            | Observed Test Evidence                      | Compliance Status   |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-01 | 21 CFR § 11.1       | API: POST /part11/assessment  | test_part11_agent.py:             | HTTP 201 Created; assessment_version=1;     | IMPLEMENTED &       |
|            | 21 CFR § 11.10      | Model: Part11Assessment       | test_p11_uat_001_applicability... | persists to part11_assessments table.       | VERIFIED            |
|            | Predicate Rules     | UI: Part11Compliance.tsx      |                                   |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-02 | 21 CFR §§ 11.10(a)- | Service: KnowledgeService     | test_part11_agent.py:             | Exactly 17 canonical clauses retrieved;    | IMPLEMENTED &       |
|            | (k), 11.30, 11.50,  | API: GET /part11/controls     | test_p11_uat_013_approved_...     | checksums and official URLs verified.       | VERIFIED            |
|            | 11.70, 11.100-300   | Data: OFFICIAL_SOURCES        |                                   |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-03 | 21 CFR § 11.10(a)   | Service: ComplianceChecker    | test_part11_agent.py:             | Missing test execution evidence yields      | IMPLEMENTED &       |
|            | 21 CFR § 11.10(e)   | API: POST /part11/evaluate    | test_p11_uat_010_insufficient_... | 'Gap' or 'Partial'; no auto-pass allowed.   | VERIFIED            |
|            | Evidence Baseline   | Model: Part11Finding          |                                   |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-04 | 21 CFR § 11.10(e)   | Service: AuditService         | test_part11_agent.py:             | Audit events queued with event_type,        | IMPLEMENTED &       |
|            | Timestamp Integrity | Table: audit_logs             | test_p11_uat_008_audit_trail_...  | actor_id, timestamp, and artifact_id.       | VERIFIED            |
|            |                     | Helper: record_event          |                                   |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-05 | 21 CFR § 11.10(d)   | API: POST /assessment/approve | test_adversarial_security.py:     | HTTP 400 Bad Request returned when creator  | IMPLEMENTED &       |
|            | Four-Eyes Governance| API: POST /deviations/close   | test_adversarial_four_eyes_...    | attempts self-approval or self-closure.     | VERIFIED            |
|            | Segregation of Duty | Column: assessed_by_id        |                                   |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-06 | 21 CFR § 11.10(k)   | API: PATCH /part11/findings   | test_part11_agent.py:             | Remediation recorded; auditor denied (403); | IMPLEMENTED &       |
|            | Change Control &    | Column: reviewer_decision     | test_p11_uat_012_remediation_...  | finding status updated in database.         | VERIFIED            |
|            | Remediation         | Column: remediation_status    | test_adversarial_auditor_...      |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-07 | GAMP 5 Deliverables | Service: DeliverablesGenerator| test_part11_agent.py:             | 12 distinct JSON deliverables compiled and  | IMPLEMENTED &       |
|            | P11-D01 to P11-D12  | API: POST /part11/deliverables| test_p11_uat_006_deliverables_... | persisted into part11_deliverables table.   | VERIFIED            |
|            | Lifecycle Docs      | Model: Part11Deliverable      | test_p11_uat_007_deliverables_... |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-08 | 21 CFR § 11.10(b)   | Service: ExportEngine         | test_part11_agent.py:             | Binary XLSX workbook generated; correct     | IMPLEMENTED &       |
|            | Accurate & Complete | API: POST /projects/{id}/ex...| test_p11_uat_014_compliance_...   | MIME types; zero synthetic records.         | VERIFIED            |
|            | Copy Generation     | Format: XLSX, DOCX, CSV       | test_lifecycle_p2.py              |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-09 | 21 CFR § 11.100     | Method: assert_no_autonomous_ | test_part11_agent.py:             | PermissionError raised with Part 11         | IMPLEMENTED &       |
|            | AI Signature Safety | signature in ComplianceChecker| test_p11_uat_015_prevention_of_...| violation notice when AI role attempts sign.| VERIFIED            |
|            | Human Exclusivity   | API: POST /auth/login         |                                   |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
| P11-URS-10 | 21 CFR § 11.10(c)   | API: POST /executions/evidence| test_adversarial_security.py:     | HTTP 400 when attaching to completed exec;  | IMPLEMENTED &       |
|            | Record Integrity    | Setting: max_upload_bytes     | test_adversarial_cannot_upload_...| HTTP 413 on oversized upload; SHA-256 hash. | VERIFIED            |
|            | Storage Protection  | Service: StorageService       | test_security_p0.py               |                                             |                     |
+------------+---------------------+-------------------------------+-----------------------------------+---------------------------------------------+---------------------+
```

---

## 4. Outstanding Operational Gaps & Prerequisites for Complete URS Compliance

While all 10 user requirements have been fully coded, integrated, and verified against automated tests, the following operational requirements remain prerequisites for formal GxP compliance:

1. **Physical URS Document Sign-off:**  
   Regulated sponsor delegates (System Owner, Quality Assurance) must sign and date a formal version of this specification to transition it from `1.0.0-DRAFT` to `1.0.0-APPROVED`.
2. **Operational Qualification (OQ/PQ) on Live Infrastructure:**  
   User Acceptance Testing must be conducted against the sponsor's live deployment environment (managed PostgreSQL 16+ instance) rather than the local SQLite test runner.
3. **Regulatory Letter Submission (§ 11.100(c)):**  
   The regulated entity must execute and submit their paper certification letter to the FDA Office of Regional Operations prior to using electronic signatures in formal GxP submissions.
