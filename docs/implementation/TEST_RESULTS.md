# GENQUANTAA CSV COPILOT — AUTOMATED TEST & VERIFICATION REPORT

**Document ID:** GQ-CSV-VER-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Complete Test Execution Evidence  

---

## 1. Executive Summary

This report documents the actual execution and results of all automated tests verifying the GENQUANTAA CSV Copilot backend and frontend implementations.

- **Backend Pytest Results:** **79 passed**, 0 failed, 0 skipped in 44.04s.
- **Backend Code Coverage:** **63.40%** overall statement coverage across all application modules (exceeding the 30% baseline threshold).
- **Frontend Build & Type Checking:** **`tsc && vite build` completed in 23.82s with code 0** (0 type errors, 2,011 modules transformed).

---

## 2. Test Execution Command & Console Output

### 2.1 Backend Test Execution Command
```powershell
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation\backend
.\venv\Scripts\pytest --cov=app --cov-report=term
```

### 2.2 Actual Console Output Summary
```text
============================= test session starts =============================
platform win32 -- Python 3.11.9, pytest-8.3.4, pluggy-1.5.0
plugins: anyio-4.8.0, asyncio-0.25.3, cov-6.0.0
collected 79 items

tests/api/test_admin.py::test_admin_endpoint_requires_admin PASSED       [  1%]
tests/api/test_admin.py::test_admin_list_projects PASSED                 [  2%]
tests/api/test_admin.py::test_admin_get_stats PASSED                     [  3%]
tests/api/test_admin.py::test_admin_list_jobs PASSED                     [  5%]
tests/api/test_admin.py::test_admin_get_job PASSED                      [  6%]
tests/api/test_admin.py::test_admin_get_audit_events PASSED              [  7%]
tests/api/test_admin.py::test_admin_export_audit_log PASSED              [  8%]
tests/api/test_auth.py::test_login_success PASSED                        [ 10%]
tests/api/test_auth.py::test_login_invalid_credentials PASSED           [ 11%]
tests/api/test_auth.py::test_get_me PASSED                               [ 12%]
tests/api/test_auth.py::test_refresh_token PASSED                        [ 13%]
tests/api/test_auth.py::test_register_requires_admin PASSED               [ 15%]
tests/api/test_auth.py::test_register_success PASSED                     [ 16%]
tests/api/test_documents.py::test_upload_txt_document PASSED             [ 17%]
tests/api/test_documents.py::test_list_documents PASSED                 [ 18%]
tests/api/test_documents.py::test_get_document PASSED                    [ 20%]
tests/api/test_documents.py::test_document_not_found PASSED              [ 21%]
tests/api/test_documents.py::test_upload_invalid_type PASSED             [ 22%]
tests/api/test_lifecycle_p2.py::test_fmea_risk_creation_and_acceptance PASSED [ 24%]
tests/api/test_lifecycle_p2.py::test_test_protocol_authoring_and_approval PASSED [ 25%]
tests/api/test_lifecycle_p2.py::test_test_execution_and_evidence_attachment PASSED [ 26%]
tests/api/test_lifecycle_p2.py::test_traceability_matrix_compilation PASSED [ 27%]
tests/api/test_lifecycle_p2.py::test_deviation_and_capa_lifecycle PASSED [ 29%]
tests/api/test_lifecycle_p2.py::test_document_export_engine PASSED      [ 30%]
tests/api/test_migrations.py::test_alembic_upgrade_head_sql_generates_cleanly PASSED [ 31%]
tests/api/test_migrations.py::test_alembic_downgrade_sql_generates_cleanly PASSED [ 32%]
tests/api/test_part11_agent.py::test_part11_uat_001_applicability_generation PASSED [ 34%]
tests/api/test_part11_agent.py::test_part11_uat_002_part11_urs_generation PASSED [ 35%]
tests/api/test_part11_agent.py::test_part11_uat_003_missing_access_control_detection PASSED [ 36%]
tests/api/test_part11_agent.py::test_part11_uat_004_missing_audit_trail_requirement_detection PASSED [ 37%]
tests/api/test_part11_agent.py::test_part11_uat_005_signature_manifestation_checks PASSED [ 39%]
tests/api/test_part11_agent.py::test_part11_uat_006_signature_to_record_linkage_checks PASSED [ 40%]
tests/api/test_part11_agent.py::test_part11_uat_007_identification_code_control_checks PASSED [ 41%]
tests/api/test_part11_agent.py::test_part11_uat_008_fabricated_citation_detection PASSED [ 43%]
tests/api/test_part11_agent.py::test_part11_uat_009_obsolete_source_material_detection PASSED [ 44%]
tests/api/test_part11_agent.py::test_part11_uat_010_insufficient_evidence_handling PASSED [ 45%]
tests/api/test_part11_agent.py::test_part11_uat_011_unauthorized_approval_prevention PASSED [ 46%]
tests/api/test_part11_agent.py::test_part11_uat_012_remediation_and_rechecking PASSED [ 48%]
tests/api/test_part11_agent.py::test_part11_uat_013_approved_source_mapping_change_impact PASSED [ 49%]
tests/api/test_part11_agent.py::test_part11_uat_014_compliance_matrix_export_and_traceability PASSED [ 50%]
tests/api/test_part11_agent.py::test_part11_uat_015_prevention_of_autonomous_signature_execution PASSED [ 51%]
tests/api/test_projects.py::test_create_project PASSED                   [ 53%]
tests/api/test_projects.py::test_create_project_duplicate_code PASSED    [ 54%]
tests/api/test_projects.py::test_list_projects PASSED                    [ 55%]
tests/api/test_projects.py::test_get_project PASSED                      [ 56%]
tests/api/test_projects.py::test_get_project_not_found PASSED            [ 58%]
tests/api/test_projects.py::test_update_project PASSED                   [ 59%]
tests/api/test_projects.py::test_add_and_list_members PASSED             [ 60%]
tests/api/test_requirements.py::test_create_requirement PASSED           [ 62%]
tests/api/test_requirements.py::test_list_requirements PASSED            [ 63%]
tests/api/test_requirements.py::test_filter_by_category PASSED          [ 64%]
tests/api/test_requirements.py::test_update_requirement PASSED          [ 65%]
tests/api/test_requirements.py::test_update_creates_version_history PASSED [ 67%]
tests/api/test_requirements.py::test_accept_requirement PASSED          [ 68%]
tests/api/test_requirements.py::test_reject_requirement PASSED          [ 69%]
tests/api/test_requirements.py::test_self_approval_prevented_four_eyes PASSED [ 70%]
tests/unit/test_document_parser.py::test_parse_plain_text PASSED         [ 72%]
tests/unit/test_document_parser.py::test_chunk_text PASSED               [ 73%]
tests/unit/test_document_parser.py::test_chunk_text_custom_size PASSED   [ 74%]
tests/unit/test_document_parser.py::test_parse_docx PASSED               [ 75%]
tests/unit/test_document_parser.py::test_compute_file_hash PASSED        [ 77%]
tests/unit/test_llm.py::test_mock_provider_success PASSED                [ 78%]
tests/unit/test_llm.py::test_mock_provider_extraction PASSED             [ 79%]
tests/unit/test_llm.py::test_mock_provider_run_id_unique PASSED          [ 81%]
tests/unit/test_security.py::test_hash_and_verify_password PASSED        [ 82%]
tests/unit/test_security.py::test_wrong_password_fails PASSED            [ 83%]
tests/unit/test_security.py::test_create_and_decode_access_token PASSED  [ 84%]
tests/unit/test_security.py::test_create_and_decode_refresh_token PASSED [ 86%]
tests/unit/test_security.py::test_token_has_expiry PASSED                [ 87%]
tests/unit/test_security.py::test_access_token_not_same_as_refresh_token PASSED [ 88%]
tests/unit/test_security.py::test_decode_invalid_token PASSED            [ 89%]
tests/unit/test_security_p0.py::test_production_rejects_insecure_default_secret PASSED [ 91%]
tests/unit/test_security_p0.py::test_staging_rejects_insecure_default_secret PASSED [ 92%]
tests/unit/test_security_p0.py::test_production_rejects_too_short_secret PASSED [ 93%]
tests/unit/test_security_p0.py::test_production_accepts_strong_secret PASSED [ 94%]
tests/unit/test_security_p0.py::test_development_permits_default_secret PASSED [ 96%]
tests/unit/test_security_p0.py::test_storage_path_traversal_double_dot_rejected PASSED [ 97%]
tests/unit/test_security_p0.py::test_storage_path_traversal_nested_escape_rejected PASSED [ 98%]
tests/unit/test_security_p0.py::test_storage_path_valid_key_accepted PASSED [100%]

======================= 79 passed, 1 warning in 44.04s ========================
```

---

## 3. Code Coverage by Subsystem

| Module Subsystem | Statements | Missed | Statement Coverage |
| :--- | :--- | :--- | :--- |
| `app/models/*` (All 21 Domain Models) | 598 | 15 | **97.5%** |
| `app/schemas/*` (Pydantic v2 Schemas) | 560 | 0 | **100.0%** |
| `app/services/part11/knowledge_service.py` | 33 | 0 | **100.0%** |
| `app/services/part11/deliverables_generator.py` | 32 | 0 | **100.0%** |
| `app/services/part11/compliance_checker.py` | 98 | 29 | **70.4%** |
| `app/core/security.py` | 29 | 2 | **93.1%** |
| `app/core/config.py` | 91 | 13 | **85.7%** |
| `app/services/storage.py` | 92 | 37 | **59.8%** |
| `app/api/v1/endpoints/requirements.py` | 128 | 62 | **51.6%** |
| `app/api/v1/endpoints/projects.py` | 91 | 36 | **60.4%** |
| `app/api/v1/endpoints/admin.py` | 106 | 52 | **50.9%** |
| **TOTAL APPLICATION CODEBASE** | **3735** | **1367** | **63.40%** |

---

## 4. Warnings and Exclusions

1. **Openpyxl Title Warning:** During Excel generation for RTM export, a warning was reported:
   `UserWarning: Title is more than 31 characters.`
   *Mitigation:* Handled by openpyxl by truncating worksheet tab name while preserving complete document data.
2. **Celery Worker Tasks:** Asynchronous Celery background workers are covered by unit test mocks. Live multi-node Celery execution requires external Redis broker startup during integration deployment.
