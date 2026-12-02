"""
Pytest fixtures for the test suite.
"""
from __future__ import annotations

import asyncio
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

# Database URL for test suite (defaults to SQLite in-memory for local dev)
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite+aiosqlite:///:memory:")

# Override settings before imports
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("STORAGE_BACKEND", "local")
os.environ.setdefault("LOCAL_STORAGE_PATH", "/tmp/csvcopilot_test")
os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-do-not-use-in-production")
os.environ.setdefault("FIRST_ADMIN_EMAIL", "admin@test.com")
os.environ.setdefault("FIRST_ADMIN_PASSWORD", "TestPass123!")


@pytest_asyncio.fixture
async def test_engine():
    engine_kwargs = {"echo": False}
    if TEST_DATABASE_URL.startswith("sqlite"):
        engine_kwargs["poolclass"] = StaticPool
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs["pool_size"] = 10
        engine_kwargs["max_overflow"] = 20
    engine = create_async_engine(TEST_DATABASE_URL, **engine_kwargs)

    # Create tables
    from app.db.session import Base
    import app.models  # noqa: F401  — ensures all models are loaded

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    TestSessionLocal = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db) -> AsyncGenerator[AsyncClient, None]:
    from app.main import app
    from app.db.session import get_db

    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_user(db):
    from sqlalchemy import select
    from app.models.user import User
    from app.core.security import hash_password

    res = await db.execute(select(User).where(User.email == "admin@test.com"))
    existing = res.scalar_one_or_none()
    if existing:
        return existing

    user = User(
        email="admin@test.com",
        full_name="Test Admin",
        hashed_password=hash_password("TestPass123!"),
        role="administrator",
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def csv_engineer(db):
    from sqlalchemy import select
    from app.models.user import User
    from app.core.security import hash_password

    res = await db.execute(select(User).where(User.email == "engineer@test.com"))
    existing = res.scalar_one_or_none()
    if existing:
        return existing

    user = User(
        email="engineer@test.com",
        full_name="CSV Engineer",
        hashed_password=hash_password("TestPass123!"),
        role="csv_engineer",
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def auditor_user(db):
    from sqlalchemy import select
    from app.models.user import User
    from app.core.security import hash_password

    res = await db.execute(select(User).where(User.email == "auditor@test.com"))
    existing = res.scalar_one_or_none()
    if existing:
        return existing

    user = User(
        email="auditor@test.com",
        full_name="Auditor",
        hashed_password=hash_password("TestPass123!"),
        role="auditor",
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user



@pytest_asyncio.fixture
async def admin_token(client, admin_user):
    response = await client.post("/api/v1/auth/login", json={
        "email": "admin@test.com",
        "password": "TestPass123!",
    })
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def engineer_token(client, csv_engineer):
    response = await client.post("/api/v1/auth/login", json={
        "email": "engineer@test.com",
        "password": "TestPass123!",
    })
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def auditor_token(client, auditor_user):
    response = await client.post("/api/v1/auth/login", json={
        "email": "auditor@test.com",
        "password": "TestPass123!",
    })
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def qa_user(db):
    from sqlalchemy import select
    from app.models.user import User
    from app.core.security import hash_password

    res = await db.execute(select(User).where(User.email == "qa@test.com"))
    existing = res.scalar_one_or_none()
    if existing:
        return existing

    user = User(
        email="qa@test.com",
        full_name="QA Reviewer",
        hashed_password=hash_password("TestPass123!"),
        role="qa_reviewer",
        is_active=True,
        is_email_verified=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def qa_token(client, qa_user):
    response = await client.post("/api/v1/auth/login", json={
        "email": "qa@test.com",
        "password": "TestPass123!",
    })
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def test_project(db, admin_user, csv_engineer, qa_user):
    from app.models.project import Project, ProjectMembership

    project = Project(
        name="Test Validation Project",
        organization="Test Pharma Inc.",
        gxp_relevance="gxp_critical",
        created_by_id=admin_user.id,
    )
    db.add(project)
    await db.flush()

    membership = ProjectMembership(
        project_id=project.id,
        user_id=admin_user.id,
        project_role="project_admin",
        invited_by_id=admin_user.id,
    )
    db.add(membership)

    eng_membership = ProjectMembership(
        project_id=project.id,
        user_id=csv_engineer.id,
        project_role="csv_engineer",
        invited_by_id=admin_user.id,
    )
    db.add(eng_membership)

    qa_membership = ProjectMembership(
        project_id=project.id,
        user_id=qa_user.id,
        project_role="qa_reviewer",
        invited_by_id=admin_user.id,
    )
    db.add(qa_membership)

    await db.commit()
    await db.refresh(project)
    return project
