# GENQUANTAA CSV COPILOT — API REFERENCE

**Document ID:** GQ-CSV-API-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Complete API Reference Specification  

---

## 1. Authentication & Security Headers

All requests to `/api/v1/*` (except `/auth/login` and `/auth/register`) require an HTTP `Authorization` header containing a valid JSON Web Token (JWT):
```http
Authorization: Bearer <access_token>
```

Role-based access control (RBAC) enforces granular permissions across roles:
- `administrator`
- `qa_reviewer`
- `csv_engineer`
- `system_owner`
- `auditor` (read-only)

---

## 2. Admin & Governance Endpoints

### `GET /api/v1/jobs`
- **Description:** Retrieve asynchronous workflow jobs scoped to the caller's project.
- **Permissions:** Admin role or project member.
- **Query Parameters:** `project_id` (required for non-admins), `skip`, `limit`.
- **Errors:** `400 Bad Request` if `project_id` is omitted by non-admin; `403 Forbidden` if caller is not a member of the requested project.

### `GET /api/v1/audit`
- **Description:** Retrieve electronic audit trail events.
- **Permissions:** Admin or authorized project member.
- **Query Parameters:** `project_id` (required for non-admins), `event_type`, `skip`, `limit`.
- **Errors:** `400 Bad Request` if project scoping is omitted; `403 Forbidden` if caller lacks membership.

---

## 3. Project Management Endpoints

### `PATCH /api/v1/projects/{project_id}`
- **Description:** Mutate project metadata or configuration.
- **Permissions:** `project_admin`, `csv_engineer`, or `administrator`.
- **Errors:** `403 Forbidden` for read-only roles (`auditor`, unauthorized members). Replaced insecure `pass` stub.

---

## 4. Requirements Management Endpoints

### `POST /api/v1/projects/{project_id}/requirements/{req_id}/accept`
- **Description:** Four-eyes formal sign-off on a requirement.
- **Permissions:** `qa_reviewer`, `system_owner`, or `administrator`.
- **Payload:** `{"review_notes": "QA approved requirement statement."}`
- **Errors:** `400 Bad Request` if the author of the requirement attempts to approve their own requirement (Segregation of Duties).

### `POST /api/v1/projects/{project_id}/requirements/{req_id}/reject`
- **Description:** Formally reject a requirement baseline with required review notes.
- **Permissions:** `qa_reviewer`, `system_owner`, or `administrator`.

---

## 5. FMEA Risk Assessment Endpoints

### `GET /api/v1/projects/{project_id}/risks`
- **Description:** List all FMEA risk items recorded for the project.
- **Response:** Array of `RiskItemRead`.

### `POST /api/v1/projects/{project_id}/risks`
- **Description:** Create an FMEA failure mode record.
- **Payload:**
```json
{
  "failure_mode": "Audit trail timestamp clock drift",
  "cause": "Loss of NTP synchronization",
  "effect": "Inconsistent sequencing in GxP batch records",
  "current_controls": "Automated hourly NTP check daemon",
  "calculated_pre_risk_level": "HIGH (RPN: 75)"
}
```

### `POST /api/v1/projects/{project_id}/risks/{risk_id}/accept`
- **Description:** QA four-eyes acceptance of an FMEA risk classification.
- **Payload:** `{"review_notes": "QA review confirmed risk mitigation."}`
- **Errors:** `400 Bad Request` if author attempts self-approval.

---

## 6. Test Protocols & Controlled Executions

### `GET /api/v1/projects/{project_id}/test-cases`
- **Description:** List all authoring test protocols (IQ, OQ, PQ).

### `POST /api/v1/projects/{project_id}/test-cases`
- **Description:** Author a new test protocol with structured steps.
- **Payload:**
```json
{
  "title": "Electronic Signature Manifestation Verification",
  "test_type": "oq",
  "objective": "Verify § 11.50 signature manifestation fields",
  "preconditions": "System initialized and test user seeded",
  "steps": [
    {
      "step_num": 1,
      "action": "Sign electronic record",
      "expected_result": "Signature record is created",
      "evidence_required": "Database audit record"
    }
  ]
}
```

### `POST /api/v1/projects/{project_id}/test-cases/{test_id}/approve`
- **Description:** Four-eyes QA protocol approval.
- **Errors:** `400 Bad Request` if author attempts self-approval.

### `POST /api/v1/projects/{project_id}/executions`
- **Description:** Initiate a controlled execution run against an approved protocol.
- **Payload:**
```json
{
  "test_case_id": "<test_case_uuid>",
  "execution_environment": "Validation Staging v1.0",
  "system_version_tested": "v1.0.0-rc2"
}
```

### `POST /api/v1/projects/{project_id}/executions/{execution_id}/steps`
- **Description:** Record actual execution result for a protocol step.
- **Payload:**
```json
{
  "step_number": 1,
  "result": "pass",
  "actual_result": "Signature manifestation displayed name, date/time, and meaning",
  "notes": "Step verified by tester"
}
```

### `POST /api/v1/projects/{project_id}/executions/{execution_id}/evidence`
- **Description:** Attach cryptographic SHA-256 hashed evidence artifact.
- **Content-Type:** `multipart/form-data`
- **Form Fields:** `file` (binary), `step_number` (optional integer), `description` (optional string).
- **Response:** `EvidenceRead` containing generated `sha256_hash`, `file_size_bytes`, `storage_key`.

### `POST /api/v1/projects/{project_id}/executions/{execution_id}/complete`
- **Description:** Finalize execution run with final status (`passed`, `failed`).

---

## 7. Traceability Matrix Endpoints

### `GET /api/v1/projects/{project_id}/traceability/rtm`
- **Description:** Compile authentic bidirectional RTM from database relationships.
- **Response Schema:**
```json
{
  "project_id": "<uuid>",
  "total_requirements": 12,
  "covered_requirements": 10,
  "coverage_percentage": 83.3,
  "total_risks": 14,
  "total_test_cases": 12,
  "total_executions": 8,
  "entries": [
    {
      "requirement_id": "<uuid>",
      "req_id": "REQ-001",
      "statement": "The system shall maintain an immutable audit trail.",
      "category": "compliance",
      "requirement_status": "accepted",
      "risks": [{"id": "<uuid>", "risk_id": "RSK-001", "status": "accepted", "failure_mode": "Audit log loss"}],
      "test_cases": [{"id": "<uuid>", "test_id": "OQ-001", "title": "Audit verification", "status": "approved"}],
      "executions": [{"id": "<uuid>", "test_id": "OQ-001", "status": "passed"}],
      "evidence": [{"id": "<uuid>", "filename": "audit.png", "sha256": "abcdef..."}],
      "deviations": [],
      "is_fully_covered": true
    }
  ]
}
```

---

## 8. Deviations & CAPA Endpoints

### `GET /api/v1/projects/{project_id}/deviations`
- **Description:** List all non-conformances and CAPA records.

### `POST /api/v1/projects/{project_id}/deviations`
- **Description:** Log a qualification deviation with root-cause and impact analysis.

### `POST /api/v1/projects/{project_id}/deviations/{dev_id}/capa`
- **Description:** Attach corrective/preventive action to a deviation.

### `POST /api/v1/projects/{project_id}/deviations/{dev_id}/close`
- **Description:** QA quality closure of a deviation.

---

## 9. Document Export Endpoints

### `POST /api/v1/projects/{project_id}/exports`
- **Description:** Trigger synchronous compilation of authentic validation deliverables.
- **Payload:**
```json
{
  "export_type": "rtm",
  "format": "xlsx"
}
```
- **Supported `export_type` values:** `urs`, `fmea`, `test_protocol`, `rtm`, `audit_trail`, `part11_matrix`.
- **Supported `format` values:** `docx`, `xlsx`, `csv`, `pdf`.

### `GET /api/v1/projects/{project_id}/exports/{export_id}/download`
- **Description:** Download authentic binary document artifact.
- **Response:** Binary stream with `Content-Disposition: attachment; filename="..."`.

---

## 10. 21 CFR Part 11 Agent Endpoints

### `GET /api/v1/projects/{project_id}/part11/controls`
- **Description:** Retrieve the 17 authoritative Part 11 controls (§ 11.10 - § 11.300).

### `GET /api/v1/projects/{project_id}/part11/assessment`
- **Description:** Retrieve active project intake applicability assessment.

### `POST /api/v1/projects/{project_id}/part11/assessment`
- **Description:** Record or update project intake assessment.

### `POST /api/v1/projects/{project_id}/part11/evaluate`
- **Description:** Execute deterministic Part 11 compliance evaluation across project requirements, audit models, and security controls.
- **Response:** `{"status": "completed", "findings_generated": 17}`.

### `GET /api/v1/projects/{project_id}/part11/findings`
- **Description:** List structured compliance findings with severity, status, and remediation.

### `POST /api/v1/projects/{project_id}/part11/deliverables`
- **Description:** Generate all 12 formal Part 11 validation deliverables (P11-D01 through P11-D12).

### `GET /api/v1/projects/{project_id}/part11/deliverables`
- **Description:** Retrieve the 12 generated Part 11 deliverables.

### `POST /api/v1/projects/{project_id}/part11/assessment/approve`
- **Description:** Four-eyes QA approval on Part 11 compliance assessment.
- **Errors:** `400 Bad Request` if author attempts self-approval.
