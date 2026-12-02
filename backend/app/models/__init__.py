"""
SQLAlchemy models package.
Import all models here so Alembic autogenerate can find them.
"""
from app.db.session import Base  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.project import Project, ProjectMembership, ProjectConfiguration  # noqa: F401
from app.models.document import SourceDocument, SourceDocumentVersion, SourceAnchor  # noqa: F401
from app.models.requirement import Requirement, RequirementVersion  # noqa: F401
from app.models.risk import (  # noqa: F401
    Risk,
    RiskVersion,
    RiskMitigation,
    RiskReview,
    RiskMethodologyRecommendation,
)
from app.models.test_case import TestCase, TestCaseVersion  # noqa: F401
from app.models.execution import TestExecution, StepResult, Evidence  # noqa: F401
from app.models.traceability import TraceLink  # noqa: F401
from app.models.deviation import Deviation, CAPAAction  # noqa: F401
from app.models.review import Approval, ReviewComment  # noqa: F401
from app.models.audit import AuditEvent, ChangeRecord  # noqa: F401
from app.models.job import WorkflowJob, AgentRun  # noqa: F401
from app.models.quality import QualityFinding  # noqa: F401
from app.models.export import ExportRecord  # noqa: F401
from app.models.part11 import (  # noqa: F401
    RegulatorySource,
    Part11Control,
    Part11Assessment,
    Part11Finding,
    Part11Deliverable,
)
from app.models.regulatory import (  # noqa: F401
    RegulatoryStandard,
    RegulatoryVersion,
    RegulatoryClause,
)
from app.models.compliance import (  # noqa: F401
    DocumentClassification,
    ComplianceAssessment,
    ComplianceFinding,
    ComplianceEvidence,
)

__all__ = ["Base"]
