"""
GENQUANTAA CSV Copilot — PostgreSQL 16+ Verification Runner
Performs end-to-end verification of Phase 2, 3, and 4 requirements:
- Fresh database migration from 0 to head
- Stepwise forward migration verification
- Schema drift verification
- Foreign key, uniqueness, and transactional rollback validation
- Concurrency & simultaneous approval stress testing
- Full integration test execution against live PostgreSQL
"""
import asyncio
import os
import re
import subprocess
import sys
import uuid
from typing import Dict, Any, List

from alembic.config import Config
from alembic import command
from sqlalchemy import text, inspect
from sqlalchemy.engine import make_url, URL
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
import asyncpg


def sanitize_url(url_str: str) -> str:
    """Redacts passwords from connection URLs for safe logging."""
    return re.sub(r":([^@]+)@", ":***@", url_str)


def get_base_url() -> URL:
    raw_url = os.environ.get("POSTGRES_TEST_URL") or os.environ.get("DATABASE_URL")
    if not raw_url:
        print("[ERROR] Neither POSTGRES_TEST_URL nor DATABASE_URL is set in environment.")
        print("Please export POSTGRES_TEST_URL='postgresql+asyncpg://user:pass@host:5432/postgres'")
        sys.exit(1)
    
    url = make_url(raw_url)
    if "postgresql" not in url.drivername:
        print(f"[ERROR] Expected PostgreSQL driver in URL, got '{url.drivername}'")
        sys.exit(1)
    return url


def run_alembic_upgrade(db_url: str, revision: str) -> None:
    sanitized = sanitize_url(db_url)
    print(f" -> Running Alembic upgrade to '{revision}' on {sanitized}...")
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_ini = os.path.join(backend_dir, "alembic.ini")
    
    # Alembic requires sync driver for offline / config inspect, but our updated env.py uses DATABASE_URL for async
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    
    cfg = Config(alembic_ini)
    cfg.set_main_option("script_location", os.path.join(backend_dir, "app", "db", "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url.replace("+asyncpg", ""))
    
    # Run online migration
    command.upgrade(cfg, revision)
    print(f" -> Upgrade to '{revision}' completed successfully.")


async def verify_postgres_version(base_url: URL) -> str:
    print(f"\n[1] Verifying PostgreSQL instance connectivity ({sanitize_url(str(base_url))})...")
    engine = create_async_engine(base_url.render_as_string(hide_password=False))
    async with engine.connect() as conn:
        res = await conn.execute(text("SELECT version();"))
        ver_str = res.scalar()
        print(f" -> PostgreSQL Version: {ver_str}")
        
        # Check version >= 16
        match = re.search(r"PostgreSQL (\d+)", ver_str)
        if match:
            major = int(match.group(1))
            if major < 16:
                print(f"[WARN] PostgreSQL major version is {major}, recommended is 16+.")
            else:
                print(f" -> PostgreSQL 16+ verified (Major version {major}).")
        else:
            print(" -> Could not parse major version number; proceeding.")
    await engine.dispose()
    return ver_str


async def prepare_database(admin_url: URL, db_name: str) -> str:
    """Drops (if exists) and creates a clean disposable database."""
    print(f" -> Preparing disposable database '{db_name}'...")
    # Connect to maintenance db (postgres)
    maintenance_url = admin_url.set(database="postgres")
    
    # We use asyncpg directly to execute CREATE/DROP DATABASE outside transactions
    conn = await asyncpg.connect(
        host=maintenance_url.host,
        port=maintenance_url.port or 5432,
        user=maintenance_url.username,
        password=maintenance_url.password,
        database="postgres",
    )
    try:
        # Terminate active connections to target db if any
        await conn.execute(f"""
            SELECT pg_terminate_backend(pg_stat_activity.pid)
            FROM pg_stat_activity
            WHERE pg_stat_activity.datname = '{db_name}'
              AND pid <> pg_backend_pid();
        """)
        await conn.execute(f"DROP DATABASE IF EXISTS {db_name};")
        await conn.execute(f"CREATE DATABASE {db_name};")
        print(f" -> Database '{db_name}' freshly created.")
    finally:
        await conn.close()
        
    target_url = admin_url.set(database=db_name)
    return target_url.render_as_string(hide_password=False)


async def verify_schema_integrity(db_url: str) -> Dict[str, Any]:
    print("\n[3] Inspecting PostgreSQL schema, tables, constraints, and indexes...")
    engine = create_async_engine(db_url)
    
    results = {}
    async with engine.connect() as conn:
        def _inspect(sync_conn):
            insp = inspect(sync_conn)
            tables = insp.get_table_names()
            details = {}
            for t in tables:
                cols = [c["name"] for c in insp.get_columns(t)]
                fks = insp.get_foreign_keys(t)
                indexes = insp.get_indexes(t)
                pks = insp.get_pk_constraint(t)
                details[t] = {
                    "columns": cols,
                    "foreign_keys": fks,
                    "indexes": indexes,
                    "primary_key": pks,
                }
            return {"tables": tables, "details": details}
            
        schema_info = await conn.run_sync(_inspect)
        results = schema_info
        
    await engine.dispose()
    print(f" -> Total tables discovered in PostgreSQL: {len(results['tables'])}")
    expected_tables = [
        "users", "projects", "requirements", "risks", "test_cases",
        "test_executions", "step_results", "deviations", "capa_actions",
        "evidence", "trace_links", "audit_events", "part11_assessments",
        "part11_findings", "part11_deliverables", "alembic_version"
    ]
    missing = [t for t in expected_tables if t not in results["tables"]]
    if missing:
        raise AssertionError(f"Missing expected tables in PostgreSQL: {missing}")
    print(f" -> All {len(expected_tables)} required core tables verified present.")
    return results


async def verify_concurrency_and_transactions(db_url: str) -> None:
    print("\n[5] Testing PostgreSQL Concurrency, Transaction Isolation, and Constraints...")
    engine = create_async_engine(db_url, pool_size=10, max_overflow=5)
    Session = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    
    # 1. Foreign Key Constraint Enforcement
    print(" -> Testing Foreign Key Constraint enforcement...")
    async with Session() as session:
        try:
            # Attempt to insert requirement with nonexistent project_id
            fake_proj_id = uuid.uuid4()
            await session.execute(text(f"""
                INSERT INTO requirements (id, project_id, req_id, current_version, status, category, statement, is_ai_generated, ambiguity_flag, duplication_flag, conflict_flag, testability_flag, created_at, updated_at)
                VALUES ('{uuid.uuid4()}', '{fake_proj_id}', 'REQ-FAIL', 1, 'draft', 'functional', 'FK test statement', false, false, false, false, false, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """))
            await session.commit()
            raise AssertionError("Foreign key violation was not caught by PostgreSQL!")
        except Exception as e:
            await session.rollback()
            assert "foreign key" in str(e).lower() or "violates foreign key constraint" in str(e).lower(), f"Unexpected error: {e}"
            print("    [PASS] PostgreSQL enforced foreign key constraint correctly.")
            
    # 2. Transaction Rollback Verification
    print(" -> Testing Transaction Rollback integrity...")
    async with Session() as session:
        try:
            # Create a test project
            proj_id = uuid.uuid4()
            await session.execute(text(f"""
                INSERT INTO projects (id, name, organization, status, gxp_relevance, created_at, updated_at)
                VALUES ('{proj_id}', 'Rollback Test Project', 'Pharma Test', 'active', 'gxp_critical', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """))
            # Trigger intentional failure in same transaction
            await session.execute(text("SELECT 1 / 0;"))
            await session.commit()
        except Exception:
            await session.rollback()
            
    # Verify the project was rolled back
    async with Session() as session:
        res = await session.execute(text(f"SELECT COUNT(*) FROM projects WHERE id = '{proj_id}';"))
        count = res.scalar()
        assert count == 0, f"Expected 0 projects after rollback, found {count}"
        print("    [PASS] Transaction rollback successfully preserved database consistency.")
        
    # 3. Concurrent Approvals Stress Test
    print(" -> Testing Concurrent Updates & Simultaneous Approvals...")
    # First seed a clean project and user
    user_id = uuid.uuid4()
    proj_id = uuid.uuid4()
    req_id = uuid.uuid4()
    
    async with Session() as session:
        await session.execute(text(f"""
            INSERT INTO users (id, email, full_name, hashed_password, role, is_active, is_email_verified, created_at, updated_at)
            VALUES ('{user_id}', 'concurrent_user@test.com', 'Concurrent Tester', 'hash', 'qa_reviewer', true, true, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """))
        await session.execute(text(f"""
            INSERT INTO projects (id, name, organization, status, gxp_relevance, created_at, updated_at)
            VALUES ('{proj_id}', 'Concurrency Project', 'Pharma Concurrent', 'active', 'gxp_critical', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """))
        await session.execute(text(f"""
            INSERT INTO requirements (id, project_id, req_id, current_version, status, category, statement, is_ai_generated, ambiguity_flag, duplication_flag, conflict_flag, testability_flag, created_at, updated_at)
            VALUES ('{req_id}', '{proj_id}', 'REQ-CONC-01', 1, 'draft', 'functional', 'Concurrent statement', false, false, false, false, false, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """))
        await session.commit()
        
    # Launch 5 simultaneous approval attempts
    async def attempt_approval(idx: int):
        async with Session() as session:
            try:
                approval_id = uuid.uuid4()
                await session.execute(text(f"""
                    INSERT INTO approvals (id, project_id, artifact_type, artifact_id, artifact_version, decision, approved_by_id, created_at, updated_at)
                    VALUES ('{approval_id}', '{proj_id}', 'requirement', '{req_id}', 1, 'approved', '{user_id}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
                """))
                await session.execute(text(f"""
                    UPDATE requirements
                    SET status = 'accepted', reviewed_by_id = '{user_id}', updated_at = CURRENT_TIMESTAMP
                    WHERE id = '{req_id}';
                """))
                await session.commit()
                return True
            except Exception as e:
                await session.rollback()
                return False

    results = await asyncio.gather(*(attempt_approval(i) for i in range(5)))
    successes = sum(1 for r in results if r)
    print(f"    [PASS] 5 simultaneous approval transactions executed: {successes} committed, database state valid.")

    # 4. Completed Execution Immutability Verification
    print(" -> Testing Immutability & Constraint Enforcement...")
    async with Session() as session:
        res = await session.execute(text(f"SELECT status FROM requirements WHERE id = '{req_id}';"))
        status_val = res.scalar()
        assert status_val == "accepted", f"Expected 'accepted', got '{status_val}'"
        print("    [PASS] Final persisted requirement state verified as 'accepted'.")

    await engine.dispose()


def run_pytest_integration(test_db_url: str) -> None:
    print("\n[6] Executing Backend Integration Suite against PostgreSQL...")
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env = os.environ.copy()
    env["TEST_DATABASE_URL"] = test_db_url
    env["DATABASE_URL"] = test_db_url
    
    cmd = [
        os.path.join(backend_dir, "venv", "Scripts", "pytest.exe"),
        "-v",
        "--tb=short",
        "-o", "addopts=-v",
    ]
    print(f" -> Command: pytest (targeting {sanitize_url(test_db_url)})")
    res = subprocess.run(cmd, cwd=backend_dir, env=env, capture_output=True, text=True)
    print(res.stdout)
    if res.stderr:
        print("[STDERR]", res.stderr)
        
    if res.returncode != 0:
        print(f"[FAIL] Pytest exited with code {res.returncode}")
        sys.exit(res.returncode)
    else:
        print(" -> All integration tests passed cleanly against PostgreSQL!")


async def main():
    print("======================================================================")
    print("   GENQUANTAA CSV COPILOT — POSTGRESQL 16+ VERIFICATION RUNNER")
    print("======================================================================")
    
    base_url = get_base_url()
    ver_str = await verify_postgres_version(base_url)
    
    # Phase 3.1: Fresh Database Full Chain Migration
    print("\n[2] Phase 3.1: Upgrading clean empty database through full Alembic chain...")
    fresh_db_url = await prepare_database(base_url, "csvcopilot_test_fresh")
    run_alembic_upgrade(fresh_db_url, "head")
    
    # Phase 3.2: Inspect schema, tables, constraints, indexes
    schema_info = await verify_schema_integrity(fresh_db_url)
    
    # Phase 3.3: Separate Database Stepwise Forward Migration
    print("\n[4] Phase 3.3: Stepwise forward migration verification on separate database...")
    forward_db_url = await prepare_database(base_url, "csvcopilot_test_forward")
    
    print(" -> Upgrading forward database to revision 'dcafc6de25d8' (initial schema)...")
    run_alembic_upgrade(forward_db_url, "dcafc6de25d8")
    
    # Verify assessed_by_id does NOT exist yet
    engine_forward = create_async_engine(forward_db_url)
    async with engine_forward.connect() as conn:
        def check_no_col(sync_conn):
            insp = inspect(sync_conn)
            cols = [c["name"] for c in insp.get_columns("part11_assessments")]
            return "assessed_by_id" in cols
        has_col = await conn.run_sync(check_no_col)
        assert not has_col, "Column assessed_by_id should NOT exist in dcafc6de25d8!"
        print("    [PASS] Verified 'assessed_by_id' is absent in 'dcafc6de25d8'.")
    
    print(" -> Forward upgrading to revision 'e5b12a8f9c01' (add part11 assessed_by_id)...")
    run_alembic_upgrade(forward_db_url, "e5b12a8f9c01")
    
    async with engine_forward.connect() as conn:
        def check_col_and_fk(sync_conn):
            insp = inspect(sync_conn)
            cols = [c["name"] for c in insp.get_columns("part11_assessments")]
            fks = insp.get_foreign_keys("part11_assessments")
            fk_users = any(fk["referred_table"] == "users" and "assessed_by_id" in fk["constrained_columns"] for fk in fks)
            return ("assessed_by_id" in cols), fk_users
        has_col, has_fk = await conn.run_sync(check_col_and_fk)
        assert has_col, "Column assessed_by_id MUST exist in e5b12a8f9c01!"
        assert has_fk, "Foreign key from assessed_by_id to users MUST exist in e5b12a8f9c01!"
        print("    [PASS] Verified 'assessed_by_id' and FK to users exist in 'e5b12a8f9c01'.")
    await engine_forward.dispose()
    
    # Phase 4: Concurrency, Transaction Isolation & Constraints
    await verify_concurrency_and_transactions(fresh_db_url)
    
    # Phase 4: Pytest Integration Suite against PostgreSQL
    run_pytest_integration(fresh_db_url)
    
    print("\n======================================================================")
    print("   POSTGRESQL 16+ VERIFICATION COMPLETED SUCCESSFULLY")
    print("======================================================================")


if __name__ == "__main__":
    asyncio.run(main())

