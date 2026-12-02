# GENQUANTAA CSV COPILOT — DATABASE SCHEMA & MIGRATIONS

**Document ID:** GQ-CSV-DB-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Approved Database Specification  

---

## 1. Migration Architecture & Strategy

All database schemas are version-controlled and deterministically applied via **Alembic**.
- **Current Revision:** `dcafc6de25d8` (`20261026_0735_dcafc6de25d8_initial_schema.py`)
- **Down Revision:** None (Initial base migration)
- **Metadata Source:** `app.models` (SQLAlchemy 2.0 DeclarativeBase)

> [!IMPORTANT]
> The application uses Alembic migrations as the single authoritative schema mechanism. The application startup logic does not execute `Base.metadata.create_all()` in production, preventing schema drift.

---

## 2. Table Catalog (21 Tables)

| Table Name | Description | Key Foreign Keys & Indexes |
| :--- | :--- | :--- |
| `users` | User accounts, credentials, and RBAC roles | `ix_users_email` (unique) |
| `projects` | Validation projects and regulatory scopes | `ix_projects_code` (unique) |
| `project_memberships` | User project memberships and project-specific roles | `fk_project`, `fk_user`, `ix_proj_user` (unique) |
| `source_documents` | Ingested specifications and user requirements files | `project_id`, `uploaded_by_id` |
| `requirements` | Functional & regulatory requirements | `project_id`, `created_by_id`, `document_id` |
| `requirement_versions` | Versioned history of requirement changes | `requirement_id`, `changed_by_id` |
| `risks` | FMEA failure modes, causes, effects, controls, RPN | `project_id`, `created_by_id` |
| `risk_history` | Audit history of FMEA risk modifications | `risk_id`, `changed_by_id` |
| `test_cases` | IQ/OQ/PQ test protocol specifications | `project_id`, `created_by_id` |
| `test_case_history` | Version snapshots of test protocols | `test_case_id`, `changed_by_id` |
| `test_executions` | Controlled test execution records | `test_case_id`, `tester_id` |
| `step_results` | Step-by-step verification results (pass/fail/blocked) | `execution_id` |
| `evidence_items` | Attached SHA-256 hashed evidence files | `execution_id`, `step_result_id` |
| `trace_links` | Relational links connecting CSV lifecycle entities | `project_id`, `source_id`, `target_id` |
| `deviations` | Non-conformances and qualification failures | `project_id`, `reported_by_id`, `test_execution_id` |
| `capa_actions` | Corrective and preventive actions | `deviation_id`, `owner_id` |
| `export_records` | Generated binary document packages | `project_id`, `generated_by_id` |
| `regulatory_sources` | Ingested official regulatory texts (21 CFR Part 11) | `ix_regulatory_sources_source_id` (unique) |
| `part11_controls` | Standard Part 11 regulatory control specifications | `source_id`, `ix_part11_controls_control_id` |
| `part11_assessments` | Project intake and applicability assessments | `project_id`, `assessed_by_id`, `approved_by_id` |
| `part11_findings` | Deterministic compliance checker findings | `project_id`, `assessment_id`, `control_id` |
| `part11_deliverables` | Compiled 12 Part 11 validation deliverables | `project_id`, `assessment_id` |
| `audit_events` | Immutable electronic audit trail events | `project_id`, `actor_id`, `ix_audit_created_at` |
| `workflow_jobs` | Asynchronous Celery / orchestration task states | `project_id`, `ix_jobs_status` |

---

## 3. Database Initialization & Upgrade Commands

### 3.1 Fresh PostgreSQL Production Initialization
To apply migrations on a clean PostgreSQL instance:
```bash
cd backend
alembic upgrade head
```

### 3.2 Offline SQL Script Generation (Air-Gapped Validation)
To generate raw SQL DDL without database connectivity:
```bash
cd backend
alembic upgrade head --sql > init_schema.sql
```

### 3.3 Downgrade Verification (Rollback Test)
To verify reverse migration rollback scripts:
```bash
cd backend
alembic downgrade dcafc6de25d8:base --sql > rollback.sql
```

### 3.4 Local SQLite Testing
SQLite is fully supported for local development and pytest suites:
```bash
export DATABASE_URL="sqlite:///./test.db"
alembic upgrade head
```
All foreign key constraints and index declarations are verified to be portable between SQLite and PostgreSQL.
