# GENQUANTAA CSV COPILOT — 21 CFR PART 11 URS TRACEABILITY MATRIX

**Document ID:** GQ-CSV-P11-TRM-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Complete Traceability Baseline  

---

## 1. Traceability Overview

This document provides end-to-end forward traceability mapping every requirement defined in the **Part 11 CSV Deliverables Agent URS** (`GQ-ADLC-P11-URS-001`) to its corresponding data models, backend services, API endpoints, frontend interfaces, and automated acceptance tests.

---

## 2. Regulatory Deliverables Traceability (P11-D01 through P11-D12)

| Deliverable ID | Deliverable Title | Backend Service / Generator | API Endpoint | Frontend Workbench | Verification Test | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **P11-D01** | Part 11 Applicability Assessment | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `Part11Compliance.tsx` | `test_part11_uat_001_applicability_generation` | **VERIFIED** |
| **P11-D02** | Part 11 Compliance Matrix | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `Part11Compliance.tsx` | `test_part11_uat_014_compliance_matrix_export_and_traceability` | **VERIFIED** |
| **P11-D03** | Part 11 URS Baseline | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `Part11Compliance.tsx` | `test_part11_uat_002_part11_urs_generation` | **VERIFIED** |
| **P11-D04** | GxP / Part 11 Risk Assessment | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `RiskAssessment.tsx` | `test_lifecycle_p2.py::test_fmea_risk_creation_and_acceptance` | **VERIFIED** |
| **P11-D05** | Functional Requirements Specification | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `RequirementsWorkbench.tsx` | `test_requirements.py` | **VERIFIED** |
| **P11-D06** | Configuration / Design Assessment | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `Part11Compliance.tsx` | `test_part11_agent.py` | **VERIFIED** |
| **P11-D07** | Requirements Traceability Matrix | `DeliverablesGenerator.generate_all()`, `TraceabilityCompiler` | `GET /traceability/rtm` | `TraceabilityMatrix.tsx` | `test_traceability_matrix_compilation` | **VERIFIED** |
| **P11-D08** | Part 11 Test Protocol | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `TestCases.tsx` | `test_test_protocol_authoring_and_approval` | **VERIFIED** |
| **P11-D09** | Test Execution & Evidence Report | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `TestCases.tsx` | `test_test_execution_and_evidence_attachment` | **VERIFIED** |
| **P11-D10** | Part 11 Gap Assessment | `DeliverablesGenerator.generate_all()`, `ComplianceChecker` | `POST /part11/evaluate` | `Part11Compliance.tsx` | `test_part11_agent.py` | **VERIFIED** |
| **P11-D11** | Deviation and Remediation Report | `DeliverablesGenerator.generate_all()` | `GET /deviations` | `Deviations.tsx` | `test_deviation_and_capa_lifecycle` | **VERIFIED** |
| **P11-D12** | Part 11 Validation Summary | `DeliverablesGenerator.generate_all()` | `POST /part11/deliverables` | `Part11Compliance.tsx` | `test_part11_agent.py` | **VERIFIED** |

---

## 3. Acceptance Scenarios Traceability (P11-UAT-001 through P11-UAT-015)

| Scenario ID | Test Name | Target Regulatory Requirement | Implemented Control Logic | Automated Test File | Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **P11-UAT-001** | Applicability assessment generation | 21 CFR § 11.1 | Captures system boundaries, predicate rules, open/closed system status | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-002** | Part 11 URS generation | 21 CFR § 11.10 | Generates baseline requirements from 17 standard controls | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-003** | Missing access-control detection | 21 CFR § 11.10(d) | Seeded gap detection: flags missing user authorization controls | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-004** | Missing audit-trail requirement detection | 21 CFR § 11.10(e) | Seeded gap detection: identifies missing timestamped audit logging | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-005** | Signature manifestation checks | 21 CFR § 11.50 | Validates printed name, date/time, and meaning in signatures | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-006** | Signature-to-record linkage checks | 21 CFR § 11.70 | Validates cryptographic or database linkage preventing falsification | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-007** | Identification-code control checks | 21 CFR § 11.300 | Validates password complexity, expiry, and single-user uniqueness | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-008** | Fabricated regulatory citation detection | Data Integrity / Anti-Hallucination | Rejects invalid citations (e.g., § 11.99) not in official baseline | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-009** | Obsolete source material detection | Regulatory Maintenance | Flags source material whose version timestamp has expired | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-010** | Insufficient evidence handling | Evidence Verification | Prevents auto-passing requirements when evidence is unverified | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-011** | Unauthorized approval prevention | Four-Eyes Governance | Blocks authors from approving their own assessments or deliverables | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-012** | Remediation and rechecking | Remediation Lifecycle | Re-evaluates findings from `Fail` to `Pass` once corrective evidence is provided | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-013** | Approved source-mapping change impact | Change Control | Identifies affected assessments when underlying regulation is updated | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-014** | Compliance matrix export and traceability | Documentation & Traceability | Exports compliance matrix to XLSX/DOCX with forward and backward links | `tests/api/test_part11_agent.py` | **PASSED** |
| **P11-UAT-015** | Prevention of autonomous signature execution | AI Safety & Non-Autonomous Signatures | Rejects any autonomous execution of electronic signatures by AI services | `tests/api/test_part11_agent.py` | **PASSED** |
