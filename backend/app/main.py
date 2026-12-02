"""
GENQUANTAA CSV Copilot — FastAPI Application Entry Point.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    configure_logging()
    logger.info(
        "GENQUANTAA CSV Copilot starting",
        env=settings.APP_ENV,
        ai_provider=settings.AI_PROVIDER,
        storage=settings.STORAGE_BACKEND,
    )

    # Initialize database backend
    if settings.DATABASE_TYPE == "mongodb":
        from app.db.mongo import init_beanie_db, check_mongo_health
        try:
            await init_beanie_db()
            health = await check_mongo_health()
            logger.info("MongoDB initialization completed", status=health)
        except Exception as e:
            logger.warning("MongoDB connection pending (configure MONGODB_URL in .env)", error=str(e))
    elif settings.DATABASE_URL.startswith("sqlite"):
        # Auto-create tables if using SQLite for instant local dev
        from app.db.session import engine, Base
        import app.models  # noqa: F401
        from sqlalchemy import inspect, text

        def _sync_sqlite_columns(sync_conn):
            inspector = inspect(sync_conn)
            for table_name, table in Base.metadata.tables.items():
                if inspector.has_table(table_name):
                    existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
                    for col in table.columns:
                        if col.name not in existing_cols:
                            col_type_str = str(col.type).upper()
                            if "VARCHAR" in col_type_str or "TEXT" in col_type_str or "UUID" in col_type_str:
                                sql_type = "TEXT"
                            elif "INT" in col_type_str:
                                sql_type = "INTEGER"
                            elif "FLOAT" in col_type_str or "NUMERIC" in col_type_str:
                                sql_type = "REAL"
                            elif "BOOL" in col_type_str:
                                sql_type = "INTEGER"
                            elif "JSON" in col_type_str:
                                sql_type = "JSON"
                            elif "DATETIME" in col_type_str:
                                sql_type = "TIMESTAMP"
                            else:
                                sql_type = "TEXT"

                            default_clause = ""
                            if col.default is not None and hasattr(col.default, "arg"):
                                arg = col.default.arg
                                if isinstance(arg, str):
                                    default_clause = f" DEFAULT '{arg}'"
                                elif isinstance(arg, (int, float)):
                                    default_clause = f" DEFAULT {arg}"
                                elif isinstance(arg, bool):
                                    default_clause = f" DEFAULT {1 if arg else 0}"

                            try:
                                sync_conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col.name} {sql_type}{default_clause}"))
                            except Exception:
                                pass

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(_sync_sqlite_columns)
    else:
        # For PostgreSQL: explicitly verify connectivity. Schema must be initialized via Alembic.
        from sqlalchemy import text
        from app.db.session import engine
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        except Exception as e:
            logger.error("Database connection failure at startup", error=str(e))
            if settings.APP_ENV in ("production", "staging"):
                raise RuntimeError(
                    f"FATAL STARTUP ERROR: Database connection failed in {settings.APP_ENV}: {e}. "
                    "Ensure PostgreSQL is running and migrations have been executed via 'alembic upgrade head'."
                )

    # Seed demo users & regulatory knowledge if needed (for SQL engines)
    if settings.DATABASE_TYPE != "mongodb":
        await _seed_demo_users()
        await _seed_regulatory_knowledge()

    yield

    if settings.DATABASE_TYPE == "mongodb":
        from app.db.mongo import close_mongo_connection
        await close_mongo_connection()

    logger.info("GENQUANTAA CSV Copilot shutting down")


async def _seed_demo_users():
    """Seed initial demo users (admin, csv engineer, qa reviewer, auditor) for local testing."""
    from sqlalchemy import select
    from app.db.session import AsyncSessionLocal
    from app.models.user import User
    from app.core.security import hash_password

    demo_users = [
        {
            "email": "admin@test.com",
            "full_name": "System Administrator",
            "password": "TestPass123!",
            "role": "administrator",
        },
        {
            "email": settings.FIRST_ADMIN_EMAIL.lower(),
            "full_name": settings.FIRST_ADMIN_NAME,
            "password": "TestPass123!",
            "role": "administrator",
        },
        {
            "email": "engineer@test.com",
            "full_name": "CSV Validation Engineer",
            "password": "TestPass123!",
            "role": "csv_engineer",
        },
        {
            "email": "qa@test.com",
            "full_name": "QA Reviewer",
            "password": "TestPass123!",
            "role": "qa_reviewer",
        },
        {
            "email": "auditor@test.com",
            "full_name": "Independent Auditor",
            "password": "TestPass123!",
            "role": "auditor",
        },
    ]

    async with AsyncSessionLocal() as db:
        try:
            for u in demo_users:
                res = await db.execute(select(User).where(User.email == u["email"]))
                existing_user = res.scalar_one_or_none()
                if existing_user is None:
                    user = User(
                        email=u["email"],
                        full_name=u["full_name"],
                        hashed_password=hash_password(u["password"]),
                        role=u["role"],
                        is_active=True,
                        is_email_verified=True,
                    )
                    db.add(user)
                else:
                    existing_user.hashed_password = hash_password(u["password"])
                    existing_user.is_active = True
                    db.add(existing_user)
            await db.commit()
            logger.info("Demo users seeded successfully")
        except Exception as e:
            logger.warning("Could not seed demo users (DB may not be ready)", error=str(e))


async def _seed_regulatory_knowledge():
    """Seed initial authoritative regulatory standards & clauses."""
    from app.db.session import AsyncSessionLocal
    from app.services.regulatory_seed import seed_regulatory_knowledge_base

    async with AsyncSessionLocal() as db:
        try:
            count = await seed_regulatory_knowledge_base(db)
            logger.info("Regulatory Knowledge Base seeded / verified", new_standards=count)
        except Exception as e:
            logger.warning("Could not seed regulatory knowledge base", error=str(e))


app = FastAPI(
    title="GENQUANTAA CSV Copilot",
    description=(
        "AI-powered Computerized System Validation automation platform "
        "for pharmaceutical, biotechnology, and medical device organizations."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ─── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Rate limiting ────────────────────────────────────────────────────────────
if settings.RATE_LIMIT_ENABLED:
    try:
        from slowapi import Limiter, _rate_limit_exceeded_handler
        from slowapi.errors import RateLimitExceeded
        from slowapi.util import get_remote_address

        limiter = Limiter(key_func=get_remote_address, default_limits=[settings.RATE_LIMIT_DEFAULT])
        app.state.limiter = limiter
        app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    except ImportError:
        logger.warning("slowapi not installed, rate limiting disabled")


# ─── Exception handlers ───────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "code": "INTERNAL_ERROR"},
    )


# ─── Routes ──────────────────────────────────────────────────────────────────
app.include_router(api_router)


@app.get("/", include_in_schema=False)
async def root():
    return {
        "product": "GENQUANTAA CSV Copilot",
        "version": "1.0.0",
        "docs": "/api/docs",
        "health": "/api/v1/health",
    }
