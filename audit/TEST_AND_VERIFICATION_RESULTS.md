# GENQUANTAA CSV Copilot — Test & Verification Results
## Report 6: Automated Test Execution, Coverage Analysis & Environmental Limitations

- **Audit Date:** October 26, 2026
- **Auditor Roles:** Senior Full-Stack Engineer, QA Validation Engineer, Independent Code Auditor
- **Test Environment:** Windows (PowerShell), Python 3.11.9, pytest 8.3.4, Node.js 20+, npm 10+
- **Execution Mode:** Non-destructive, in-memory SQLite and local build verification.

---

## 1. Test Execution Summary Dashboard

```
┌──────────────────────────────────────┬─────────────┬───────────┬──────────────┬──────────────────┐
│ Test Suite / Verification Check      │ Discovered  │ Executed  │ Passed / Ok  │ Failed / Flaws   │
├──────────────────────────────────────┼─────────────┼───────────┼──────────────┼──────────────────┤
│ Backend Unit Tests (pytest)          │     19      │    19     │  19 (100%)   │        0         │
│ Backend API Integration Tests        │     21      │    21     │  21 (100%)   │        0         │
│ Total Backend Tests                  │     40      │    40     │  40 (100%)   │        0         │
├──────────────────────────────────────┼─────────────┼───────────┼──────────────┼──────────────────┤
│ Frontend TypeScript Checking (`tsc`) │  1 project  │     1     │    Passed    │        0         │
│ Frontend Production Bundle (`vite`)  │ 2007 mods   │   2007    │    Passed    │ 1 config warning │
│ Frontend Unit/Component Tests        │      0      │     0     │     N/A      │ 0 tests exist    │
├──────────────────────────────────────┼─────────────┼───────────┼──────────────┼──────────────────┤
│ NPM Dependency Security Scan         │   37 deps   │    37     │      0       │ 3 moderate vulns │
│ Python Static Analysis (Ruff/Bandit) │      0      │     0     │   NOT RUN    │ Tools not in env │
└──────────────────────────────────────┴─────────────┴───────────┴──────────────┴──────────────────┘
```

---

## 2. Backend Automated Test Results (`pytest`)

- **Command:** `.\venv\Scripts\python.exe -m pytest tests/ -v`
- **Working Directory:** `c:\Users\DELL\Downloads\ZeroKost\CSV_automation\backend`
- **Exit Status:** `0 (Success)`
- **Execution Time:** 37.60 seconds
- **Total Tests Collected:** 40
- **Total Tests Passed:** 40 (100%)
- **Total Tests Failed:** 0
- **Total Tests Skipped:** 0

### Detailed Test Matrix Breakdown:

```
tests/api/test_auth.py:
  [PASS] test_login_success                         [ 2%]
  [PASS] test_login_wrong_password                  [ 5%]
  [PASS] test_login_unknown_user                    [ 7%]
  [PASS] test_get_me                                [10%]
  [PASS] test_get_me_no_token                       [12%]
  [PASS] test_get_me_invalid_token                  [15%]

tests/api/test_projects.py:
  [PASS] test_create_project                        [17%]
  [PASS] test_list_projects                         [20%]
  [PASS] test_get_project                           [22%]
  [PASS] test_update_project                        [25%]
  [PASS] test_project_not_found                     [27%]
  [PASS] test_engineer_cannot_see_unrelated_project [30%]
  [PASS] test_project_requires_auth                 [32%]
  [PASS] test_list_project_members                  [35%]

tests/api/test_requirements.py:
  [PASS] test_list_requirements_empty               [37%]
  [PASS] test_create_requirement                    [40%]
  [PASS] test_accept_requirement                    [42%]
  [PASS] test_reject_requirement                    [45%]
  [PASS] test_auditor_cannot_create_requirement     [47%]
  [PASS] test_requirement_versions                  [50%]
  [PASS] test_requirement_not_found                 [52%]

tests/unit/test_document_parser.py:
  [PASS] test_compute_sha256                        [55%]
  [PASS] test_parse_txt_basic                       [57%]
  [PASS] test_parse_txt_empty                       [60%]
  [PASS] test_parse_txt_unicode                     [62%]
  [PASS] test_parse_document_txt_dispatch           [65%]
  [PASS] test_parse_document_unknown_extension      [67%]
  [PASS] test_sha256_different_for_different_data   [70%]
  [PASS] test_sha256_same_for_same_data             [72%]

tests/unit/test_llm.py:
  [PASS] test_mock_provider_returns_response        [75%]
  [PASS] test_mock_requirements_extraction          [77%]
  [PASS] test_mock_risk_analysis                    [80%]
  [PASS] test_mock_provider_run_id_unique           [82%]

tests/unit/test_security.py:
  [PASS] test_hash_and_verify_password              [85%]
  [PASS] test_wrong_password_fails                  [87%]
  [PASS] test_create_and_decode_access_token        [90%]
  [PASS] test_create_and_decode_refresh_token       [92%]
  [PASS] test_token_has_expiry                      [95%]
  [PASS] test_access_token_not_same_as_refresh_token[97%]
  [PASS] test_decode_invalid_token                  [100%]
```

---

## 3. Code Coverage Analysis & Blindspots

The automated coverage report generated during pytest execution indicates an aggregate line coverage of **66.00%** (1991 executable statements, 677 missed).

```
Name                                    Stmts   Miss  Cover   Missing Lines
---------------------------------------------------------------------------
app\api\v1\endpoints\admin.py              91     52    43%   34-48, 64-67, 78-85, 99-106, 114-115, 125-138, 147-150, 160-167
app\api\v1\endpoints\auth.py               32     12    62%   31-54, 69-77
app\api\v1\endpoints\documents.py         148    111    25%   53-69, 87-185, 199-201, 212-218, 228-254, 264-303, 315-325, 331-344, 348-357
app\api\v1\endpoints\projects.py           86     32    63%   43-47, 50, 53-60, 82-102, 141-142, 151-155, 168, 178-188, 196, 201-211
app\api\v1\endpoints\requirements.py      119     56    53%   47, 49, 51, 54-61, 81-117, 144-190, 224-229, 237, 247-248, 258-261, 266, 273-296
app\core\deps.py                           51     22    57%   45, 52-56, 69-74, 84-118
app\services\document_parser.py            78     46    41%   45-72 (parse_pdf), 80-99 (parse_docx), 107-128 (parse_xlsx)
app\services\storage.py                    87     53    39%   S3/MinIO backend and download methods
app\worker.py                               5      5     0%   Celery app initialization
app\workers\document_processor.py          53     53     0%   Entire background parsing logic
app\workers\requirements_extractor.py      88     88     0%   Entire background AI extraction logic
app\workers\tasks.py                       28     28     0%   Entire Celery task definitions
---------------------------------------------------------------------------
TOTAL                                    1991    677    66.00%
```

### Critical Testing Blindspots Revealed:
1. **Zero Coverage on Background Workers (0%)**:
   - `document_processor.py`, `requirements_extractor.py`, and `tasks.py` have **0% coverage**. The entire Celery worker infrastructure is never executed in the automated test suite.
2. **False Claims Regarding Document Parsers**:
   - [docs/IMPLEMENTATION_STATUS.md](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/IMPLEMENTATION_STATUS.md#L33) claims: *"Document Parsers (PDF, DOCX, XLSX, TXT) and SHA-256 Checksum tests — Verified (8/8 tests passing)"*.
   - In reality, [test_document_parser.py](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/tests/unit/test_document_parser.py) only contains assertions for plain text (`.txt`) and SHA-256 hashing.
   - **`parse_pdf`, `parse_docx`, and `parse_xlsx` have zero test assertions**, and `parse_pdf` contains a defect where `len(doc)` is called after document closure.
3. **Document API Endpoints Uncovered (25%)**:
   - The file upload endpoint (`/documents/upload`), document reprocessing (`/reprocess`), extraction trigger (`/extract-requirements`), and anchor listing (`/anchors`) are never called in any automated test.
4. **Admin and User Provisioning Uncovered (43%)**:
   - `GET /health`, `GET /jobs`, `GET /audit`, and `POST /users` have zero test assertions.

---

## 4. Standalone Test Scripts Outside the Test Suite

- **Discovered Script:** [`backend/test_e2e_agent.py`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/backend/test_e2e_agent.py) (142 lines).
- **Nature:** An ad-hoc verification script that creates an in-memory SQLite database, uploads a sample URS string, and directly invokes `process_document()` and `extract_requirements()` as local asynchronous coroutines.
- **Limitation:** It is not part of `pytest`, is not executed during CI/CD, and bypasses Celery and the HTTP API layer entirely.

---

## 5. Frontend Build & Type-Check Verification

- **Command:** `npm run build` (`tsc && vite build`)
- **Working Directory:** `c:\Users\DELL\Downloads\ZeroKost\CSV_automation\frontend`
- **Exit Status:** `0 (Success)`
- **Duration:** 36.07 seconds
- **Output:**
  ```
  vite v8.3.4 building client environment for production...
  transforming...
  ✓ 2007 modules transformed.
  rendering chunks...
  computing gzip size...
  dist/index.html                   1.03 kB │ gzip:   0.55 kB
  dist/assets/index-Ck2Cts-V.css   29.28 kB │ gzip:   5.81 kB
  dist/assets/index-Cuy6jzXm.js   382.79 kB │ gzip: 116.37 kB
  ✓ built in 36.07s
  ```
- **Configuration Warning:**
  ```
  (!) Your Vite config uses features that are unsupported by configLoader: 'native':
    - __dirname (vite.config.ts:9:25). Use import.meta.dirname instead
  ```
- **Missing Test Suites:**
  - `package.json` contains no `"test"` script.
  - No Vitest, Jest, React Testing Library, Cypress, or Playwright configurations exist in the frontend repository.
  - There are **zero unit or integration tests** for React components.

---

## 6. Dependency Vulnerability Scan Results

- **Command:** `npm audit`
- **Working Directory:** `c:\Users\DELL\Downloads\ZeroKost\CSV_automation\frontend`
- **Exit Status:** `1 (Vulnerabilities Found)`
- **Reported Findings:**
  ```
  # npm audit report
  postcss-selector-parser  <7.1.6
  Severity: moderate
  PostCSS: Quadratic complexity in flat selector parsing allows CPU exhaustion - https://github.com/advisories/GHSA-rj75-hqrm-r3gf
  node_modules/postcss-selector-parser
    postcss-nested  2.0.3 - 6.2.0
    Depends on vulnerable versions of postcss-selector-parser
    node_modules/postcss-nested
    tailwindcss  <=0.0.0-oxide-insiders.ff2c25f || 0.5.0 - 3.4.19
    Depends on vulnerable versions of postcss-nested
    Depends on vulnerable versions of postcss-selector-parser
    node_modules/tailwindcss

  3 moderate severity vulnerabilities
  ```

---

## 7. Environmental Limitations & Untested Scenarios

1. **PostgreSQL Real Concurrency & Locking**:
   - All 40 automated tests run against in-memory SQLite (`sqlite+aiosqlite`).
   - SQLite does not support row-level locking (`SELECT ... FOR UPDATE`), true concurrent write isolation, or PostgreSQL-specific schemas.
   - Real PostgreSQL multi-user concurrency and connection pool behaviors remain **unverified by automated tests**.
2. **Celery Distributed Worker Execution**:
   - Because pytest runs synchronously without Redis/Celery daemons, the actual task serialization, ACK semantics (`acks_late=True`), retry limits, and dead-letter handling were **not exercised during testing**.
3. **Static Security Analysis Tools Unavailable**:
   - `flake8`, `ruff`, `bandit`, and `pip-audit` are not installed in `backend/venv`. Static security analysis of the Python codebase could only be conducted manually via AST inspection.
