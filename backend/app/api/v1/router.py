"""
API v1 router assembly — integrates all CSV lifecycle and Part 11 agent endpoints.
"""
from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.projects import router as projects_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.requirements import router as requirements_router
from app.api.v1.endpoints.risks import router as risks_router
from app.api.v1.endpoints.test_cases import router as test_cases_router
from app.api.v1.endpoints.executions import router as executions_router
from app.api.v1.endpoints.traceability import router as traceability_router
from app.api.v1.endpoints.deviations import router as deviations_router
from app.api.v1.endpoints.exports import router as exports_router
from app.api.v1.endpoints.part11 import router as part11_router
from app.api.v1.endpoints.document_intelligence import router as document_intelligence_router
from app.api.v1.endpoints.admin import (
    health_router,
    jobs_router,
    audit_router,
    admin_router,
    users_router,
)

api_router = APIRouter(prefix="/api/v1")

# Core Identity & Workspace
api_router.include_router(auth_router)
api_router.include_router(projects_router)
api_router.include_router(documents_router)

# CSV Lifecycle Engine
api_router.include_router(requirements_router)
api_router.include_router(risks_router)
api_router.include_router(test_cases_router)
api_router.include_router(executions_router)
api_router.include_router(traceability_router)
api_router.include_router(deviations_router)
api_router.include_router(exports_router)

# 21 CFR Part 11 Compliance Agent
api_router.include_router(part11_router)

# Document Compliance Intelligence & Regulatory Knowledge Base
api_router.include_router(document_intelligence_router)

# Platform Governance & Operations
api_router.include_router(health_router)
api_router.include_router(jobs_router)
api_router.include_router(audit_router)
api_router.include_router(admin_router)
api_router.include_router(users_router)
