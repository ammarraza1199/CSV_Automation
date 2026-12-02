# GENQUANTAA CSV COPILOT — SECURITY CONTROLS & VULNERABILITY MITIGATION REPORT

**Document ID:** GQ-CSV-SEC-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Approved Security Baseline  

---

## 1. Executive Summary

This report documents the resolution of critical security, authorization, and data integrity vulnerabilities identified in the initial code audit (`audit/SECURITY_AND_CODE_QUALITY.md`). All P0 blockers have been corrected and verified with dedicated automated regression test suites.

---

## 2. Security Vulnerability Mitigations (P0-01 to P0-06)

### 2.1 TASK-P0-01: Database Schema & Migration Integrity
- **Initial Defect:** Application relied on unmanaged `create_all()` calls without versioned Alembic migrations.
- **Remediation:** Created authoritative Alembic migration revision `dcafc6de25d8` (`20261026_0735_dcafc6de25d8_initial_schema.py`) defining all 21 tables, foreign key constraints, and unique indices. Configured fail-fast database health check on startup in `app/main.py`.
- **Verification Evidence:** `tests/api/test_migrations.py` verifies both upgrade and downgrade SQL generation.

### 2.2 TASK-P0-02: Cross-Project and Cross-Tenant Data Leakage
- **Initial Defect:** Endpoints `GET /api/v1/jobs` and `GET /api/v1/audit` returned records across all projects and tenants if `project_id` was omitted by non-admin users.
- **Remediation:** Modified `app/api/v1/endpoints/admin.py` to enforce that non-administrators MUST supply a `project_id`, and verified caller's membership in `ProjectMembership` table before returning data.
- **Verification Evidence:** `tests/unit/test_security_p0.py::test_admin_audit_requires_project_id_or_admin` confirms HTTP 400 when missing `project_id` and HTTP 403 when user is not a member of the project.

### 2.3 TASK-P0-03: Project Mutation Authorization Bypass
- **Initial Defect:** In `app/api/v1/endpoints/projects.py`, `_require_project_write_access` contained a raw `pass` statement, permitting read-only auditors and non-members to modify project settings.
- **Remediation:** Implemented strict role validation verifying caller has `project_admin`, `csv_engineer`, or `administrator` role in the project. Read-only roles are rejected with HTTP 403.
- **Verification Evidence:** `tests/unit/test_security_p0.py::test_project_mutation_forbidden_for_auditor` passes.

### 2.4 TASK-P0-04: Segregation of Duties (Four-Eyes) Violation
- **Initial Defect:** Requirement authors could accept and approve their own requirements, violating GxP segregation of duties and 21 CFR Part 11 requirements.
- **Remediation:** Added `created_by_id` column to `Requirement` model and enforced checks in `app/api/v1/endpoints/requirements.py`:
  1. Only `qa_reviewer`, `system_owner`, or `administrator` can sign off.
  2. If `current_user.id == req.created_by_id`, an HTTP 400 Bad Request is raised.
  Applied identical Four-Eyes logic to FMEA risks (`risks.py`), test protocols (`test_cases.py`), and Part 11 assessments (`part11.py`).
- **Verification Evidence:** `test_self_approval_prevented_four_eyes` and `test_part11_uat_011_unauthorized_approval_prevention` pass.

### 2.5 TASK-P0-05: Insecure Default Secret Acceptance in Production
- **Initial Defect:** Production configurations fell back to a hardcoded insecure secret key.
- **Remediation:** Updated `app/core/config.py` with Pydantic `model_post_init` hook that inspects `ENVIRONMENT`. If `ENVIRONMENT` is `production` or `staging` and `SECRET_KEY` equals the known default or has fewer than 32 characters, application startup is aborted with a `RuntimeError`.
- **Verification Evidence:** `tests/unit/test_security_p0.py` validates that production rejects default and short secrets while accepting strong keys.

### 2.6 TASK-P0-06: File Storage Path Traversal
- **Initial Defect:** File upload, retrieval, and deletion operations used unsanitized relative paths, enabling `../` traversal outside the designated storage root.
- **Remediation:** Implemented canonical path normalization in `app/services/storage.py` using Python `pathlib.Path`:
```python
target_path = (self.base_dir / storage_key).resolve()
if not target_path.is_relative_to(self.base_dir.resolve()):
    raise ValueError(f"Path traversal detected: {storage_key}")
```
- **Verification Evidence:** `test_storage_path_traversal_double_dot_rejected` and `test_storage_path_traversal_nested_escape_rejected` pass.

---

## 3. Operational Security Controls Requiring Organizational SOPs

1. **Secret Management:** Secrets must be injected via secure environment variables or vault services (e.g., AWS Secrets Manager, HashiCorp Vault), never committed to Git.
2. **PostgreSQL Network Isolation:** PostgreSQL must be deployed in a private VPC subnet with TLS 1.3 enforced for all client connections.
3. **Audit Trail Archival:** PostgreSQL write-ahead logs (WAL) and `audit_events` table partitions should be mirrored to WORM (Write Once, Read Many) cloud storage for regulatory retention compliance.
