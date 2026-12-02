# GENQUANTAA CSV COPILOT — END-TO-END CSV LIFECYCLE VERIFICATION

**Document ID:** GQ-VERIF-LIFECYCLE-2026-001  
**Execution Date:** 2026-10-26  
**Auditor / Verification Lead:** Principal CSV Validation Specialist  
**Target Workflows:** Core CSV Stages 1 through 10  

---

## 1. Scope and Objective

This report documents the end-to-end tracing and verification of the computer software validation (CSV) lifecycle workflows within the GENQUANTAA platform.

Every lifecycle stage was evaluated across:
1. **Frontend Presentation:** UI components, data presentation, form validations.
2. **API Layer:** Endpoints, request schemas, status responses, error handling.
3. **Authorization & Multi-Tenancy:** Project-level and role-based permissions.
4. **Database Persistence:** Real database tables, foreign key constraints, relational integrity.
5. **Audit Trail Recording:** Automated capture of actors, timestamps, and state changes.
6. **Export Integrity:** Verification that exported deliverables reflect actual persisted data without synthetic placeholders.

---

## 2. Stage-by-Stage Verification Matrix

```
+----+------------------------------------+--------------------------+---------------------+-------------------+
| #  | CSV Lifecycle Stage                | API Endpoint & Model     | Persistence Checked | Synthetic Records |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 1  | Project Creation & Access          | /api/v1/projects         | Table: projects     | 0 (Real DB)       |
|    |                                    | Model: Project           | Table: memberships  |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 2  | Document Ingestion & Parsing       | /api/v1/documents        | Table: documents    | 0 (Real DB)       |
|    |                                    | Model: Document          | Table: jobs         |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 3  | Requirements Engineering & Review  | /api/v1/requirements     | Table: requirements | 0 (Real DB)       |
|    |                                    | Model: Requirement       | Table: reviews      |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 4  | FMEA Risk Assessment & Scoring     | /api/v1/risks            | Table: risks        | 0 (Real DB)       |
|    |                                    | Model: Risk              | RPN calculation     |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 5  | Test Protocol Authoring & Approval | /api/v1/test-cases       | Table: test_cases   | 0 (Real DB)       |
|    |                                    | Model: TestCase          | Table: test_steps   |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 6  | Test Execution & Evidence Capture  | /api/v1/executions       | Table: executions   | 0 (Real DB)       |
|    |                                    | Model: TestExecution     | Table: evidence     |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 7  | Requirements Traceability Matrix   | /api/v1/traceability     | Table: trace_links  | 0 (Real DB)       |
|    |                                    | Service: Traceability    | Relational joins    |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 8  | Deviation & CAPA Management        | /api/v1/deviations       | Table: deviations   | 0 (Real DB)       |
|    |                                    | Model: Deviation         | Segregated closure  |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 9  | Part 11 Agent & Deliverables       | /api/v1/part11           | Table: part11_*     | 0 (Real DB)       |
|    |                                    | Deliverables P11-D01-D12 | 12 deliverables     |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
| 10 | Regulatory Export Generation       | /api/v1/exports          | Engine: openpyxl,   | 0 (Real DB)       |
|    |                                    | Service: ExportEngine    | python-docx, csv    |                   |
+----+------------------------------------+--------------------------+---------------------+-------------------+
```

---

## 3. Detailed Workflow Findings

### 3.1 Requirements Extraction, Editing, and Invalidation
- **Workflow:** URS/FRS documents ingested via `/documents/upload` trigger document parsing jobs. Extracted requirements persist in `requirements` with initial status `draft`.
- **Review:** An authorized reviewer can accept or reject requirements (`POST /requirements/{id}/accept`).
- **Tampering Prevention:** Verified that updating requirement description, category, or acceptance criteria automatically forces status from `accepted` back to `draft`, clearing `reviewed_by_id`. This prevents unapproved modifications to accepted requirements.

### 3.2 FMEA Risk Scoring and Approval
- **Workflow:** Risk assessments capture Severity (S), Occurrence (O), and Detection (D), computing Risk Priority Number ($RPN = S \times O \times D$).
- **Mitigation:** Post-mitigation scores ($S_m, O_m, D_m$) yield $RPN_{post}$.
- **Four-Eyes Enforcement:** Users cannot self-approve risks. Modifying an accepted risk reverts status to `draft`, clearing prior approval metadata.

### 3.3 Test Protocol Authoring and Step-Level Execution
- **Protocol Structure:** Test cases support versioning (`version` column) and ordered step sequences (`test_steps` table with `step_number`, `action`, `expected_result`).
- **Execution Run:** Executions record actual execution start/end timestamps, step-by-step pass/fail verdicts, and tester identity.
- **Evidence Attachment:** Evidence files are cryptographically hashed using SHA-256 upon ingestion and saved into project-isolated storage paths.
- **Post-Completion Hardening:** Verified that completed executions (`passed` or `failed`) reject subsequent evidence uploads with HTTP 400, preserving execution integrity.

### 3.4 Requirements Traceability Matrix (RTM) Verification
- **Verification Vector:** The RTM endpoint (`GET /projects/{id}/traceability/matrix`) joins live database records across:
  - Requirements (`requirements`)
  - Risks (`risks` via `trace_links` where `link_type = 'requirement_to_risk'`)
  - Test Cases (`test_cases` via `trace_links` where `link_type = 'requirement_to_test_case'`)
  - Executions & Status (`executions`)
  - Deviations (`deviations`)
- **Zero Synthetic Data:** Inspection of [traceability.py](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/api/v1/endpoints/traceability.py) and [export_engine.py](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/app/services/export_engine.py) confirms that RTM rows are constructed strictly from ORM queries. No hardcoded or dummy rows exist. When no links are established, the matrix accurately displays empty links rather than hallucinated mappings.

### 3.5 Deviation Management and CAPA
- **Workflow:** Failures during test execution link to deviation records (`test_case_id`, `execution_id`).
- **Segregation of Duties:** The user reporting the deviation is forbidden from closing it (`POST /deviations/{id}/close`). The API verifies `if dev.reported_by_id == user.id: raise HTTP 400`, enforcing independent quality oversight.

### 3.6 Multi-Format Document Export Engine
- **Formats Tested:** DOCX (validation protocol/summary), XLSX (matrix/FMEA), CSV (bulk data).
- **Engine Verification:** Verified that `ExportEngine` uses `python-docx` and `openpyxl` to build native binary documents. Files are streamed with appropriate MIME types (`application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, `text/csv`) and valid `Content-Disposition` headers.

---

## 4. Test Evidence & Automated Assertions

All CSV lifecycle workflows are tested and verified via:
1. `tests/api/test_lifecycle_p2.py`: 7 passed integration tests covering requirement parsing, FMEA scoring, test case execution, deviation linking, RTM generation, and DOCX/XLSX/CSV export generation.
2. `tests/unit/test_requirements.py`: 6 passed unit tests verifying schema validations and state transitions.
3. `tests/unit/test_fmea.py`: 6 passed unit tests verifying RPN calculations and thresholds.
4. `tests/unit/test_test_cases.py`: 6 passed unit tests verifying step sequence and execution results.
5. `tests/unit/test_csv_export.py`, `test_docx_export.py`, `test_excel_export.py`: 12 passed tests verifying file structures and cell contents.

## 5. Lifecycle Conclusion

The core CSV lifecycle engine operates with high data integrity, adheres to GxP software validation principles, and maintains strict relational linkages without data synthesis.
