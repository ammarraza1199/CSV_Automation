"""
Comprehensive MongoDB GxP Validation Data Seeder for GENQUANTAA CSV Copilot (Option A - MongoDB).

Initializes Beanie ODM and populates enterprise GAMP 5 archetypes:
- GxP Users across all system roles
- Regulated Projects (GAMP 5 Cat 4/5 with EU AI Act Annex III classification)
- Requirements, FMEA Risks, IQ/OQ/PQ Test Protocols, Executions, Deviations, Traceability, and Audit Logs.
"""
from __future__ import annotations

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.core.config import settings
from app.core.security import hash_password
from app.db.mongo import init_beanie_db, close_mongo_connection
from app.models.mongo_documents import (
    UserDocument,
    ProjectDocument,
    RequirementDocument,
    RiskDocument,
    TestCaseDocument,
    TestExecutionDocument,
    DeviationDocument,
    TraceLinkDocument,
    AuditEventDocument,
    Part11AssessmentDocument,
    Part11FindingDocument,
    Part11DeliverableDocument,
)

NOW = datetime.now(timezone.utc)
PAST_7D = NOW - timedelta(days=7)
PAST_3D = NOW - timedelta(days=3)
PAST_1D = NOW - timedelta(days=1)


async def seed_mongodb():
    masked_url = settings.MONGODB_URL
    if "@" in masked_url and "://" in masked_url:
        prefix, rest = masked_url.split("://", 1)
        creds, host = rest.split("@", 1)
        masked_url = f"{prefix}://***:***@{host}"

    print("=" * 70, flush=True)
    print("GENQUANTAA CSV Copilot — MongoDB GxP Demo Seeder (Option A)", flush=True)
    print(f"Target Database: {settings.MONGODB_DB_NAME}", flush=True)
    print(f"Connection URI:  {masked_url}", flush=True)
    print("=" * 70, flush=True)

    try:
        await init_beanie_db()
        print("[OK] Connected to MongoDB and initialized Beanie document models", flush=True)
    except Exception as e:
        print(f"\n[FATAL] Unable to connect to MongoDB: {e}")
        print("Please verify that MONGODB_URL is correctly set in backend/.env or your environment.")
        return

    # 1. Seed Users
    print("\n[1/6] Seeding GxP Personas...")
    users_data = [
        {
            "email": "admin@test.com",
            "full_name": "Dr. Sarah Jenkins (Validation Admin)",
            "role": "administrator",
            "notes": "Global Head of Computerized Systems Compliance",
        },
        {
            "email": "engineer@test.com",
            "full_name": "Marcus Vance (Senior CSV Engineer)",
            "role": "csv_engineer",
            "notes": "Lead CSV Engineer, 21 CFR Part 11 Specialist",
        },
        {
            "email": "auditor@test.com",
            "full_name": "Elena Rostova (FDA / MHRA Auditor)",
            "role": "auditor",
            "notes": "Strictly read-only external auditor persona",
        },
        {
            "email": "qa@test.com",
            "full_name": "David Sterling (QA Validation Lead)",
            "role": "qa_reviewer",
            "notes": "Quality Assurance signatory for validation packages",
        },
        {
            "email": "system_owner@test.com",
            "full_name": "Dr. Patricia Gomez (System Business Owner)",
            "role": "system_owner",
            "notes": "Director of QC Laboratories & System Business Owner",
        },
    ]

    user_map = {}
    for u in users_data:
        doc = await UserDocument.find_one(UserDocument.email == u["email"])
        if not doc:
            doc = UserDocument(
                email=u["email"],
                full_name=u["full_name"],
                hashed_password=hash_password("TestPass123!"),
                role=u["role"],
                is_active=True,
                is_email_verified=True,
                notes=u["notes"],
            )
            await doc.insert()
            print(f"  + Created user: {u['email']} ({u['role']})")
        else:
            doc.full_name = u["full_name"]
            doc.role = u["role"]
            doc.hashed_password = hash_password("TestPass123!")
            await doc.save()
            print(f"  * Updated user: {u['email']} ({u['role']})")
        user_map[u["email"]] = doc

    admin = user_map["admin@test.com"]
    engineer = user_map["engineer@test.com"]
    qa = user_map["qa@test.com"]

    # 2. Seed Projects
    print("\n[2/6] Seeding GAMP 5 Regulated Projects...")
    projects_data = [
        {
            "name": "LIMS Enterprise v4.2 - BioPharma QC Automation",
            "organization": "BioGenix Global Solutions",
            "status": "active",
            "description": "Enterprise Laboratory Information Management System governing sample custody, HPLC test results, and batch release.",
            "system_name": "LabVantage LIMS Enterprise",
            "system_type": "GAMP Category 4 (Configured Package)",
            "system_vendor": "LabVantage Corp",
            "system_version": "4.2.1",
            "intended_use": "Direct batch release decision support and automated certificate of analysis generation.",
            "gxp_relevance": "gxp_critical",
            "gxp_rationale": "Directly impacts product quality, batch release decisions, and regulatory sample custody.",
            "ai_governance_tier": "high_risk_annex_iii",
            "created_by_id": admin.id,
        },
        {
            "name": "DeltaV Distributed Control System (DCS)",
            "organization": "BioGenix Global Solutions",
            "status": "active",
            "description": "Bioreactor automation controlling temperature, pH, dissolved oxygen, and automated CIP cycles.",
            "system_name": "Emerson DeltaV DCS",
            "system_type": "GAMP Category 3 (Standard Software)",
            "system_vendor": "Emerson Process Management",
            "system_version": "14.3",
            "intended_use": "Automated bioreactor process parameter control and electronic batch record telemetry.",
            "gxp_relevance": "gxp_critical",
            "gxp_rationale": "Automated bioreactor control directly affects active pharmaceutical ingredient critical process parameters.",
            "ai_governance_tier": "minimal_risk",
            "created_by_id": admin.id,
        },
    ]

    project_map = {}
    for p in projects_data:
        proj = await ProjectDocument.find_one(ProjectDocument.name == p["name"])
        if not proj:
            proj = ProjectDocument(**p)
            await proj.insert()
            print(f"  + Created project: {proj.name}")
        else:
            for k, v in p.items():
                setattr(proj, k, v)
            await proj.save()
            print(f"  * Updated project: {proj.name}")
        project_map[p["name"]] = proj

    lims_proj = project_map["LIMS Enterprise v4.2 - BioPharma QC Automation"]

    # 3. Seed Requirements
    print("\n[3/6] Seeding Regulated Requirements (Functional, Part 11, Security)...")
    reqs_data = [
        {
            "project_id": lims_proj.id,
            "req_id": "REQ-LIMS-001",
            "category": "functional",
            "statement": "The system shall automatically calculate sample potency from HPLC chromatogram peak areas using 5-point calibration curves.",
            "is_ai_generated": False,
            "status": "accepted",
            "created_by_id": engineer.id,
            "reviewed_by_id": qa.id,
            "review_notes": "Reviewed and verified against QC Laboratory Standard Operating Procedure SOP-QC-401.",
        },
        {
            "project_id": lims_proj.id,
            "req_id": "REQ-LIMS-002",
            "category": "regulatory",
            "statement": "The system shall enforce 21 CFR Part 11 compliant electronic signatures requiring two distinct identity components (username and password) for initial signing and re-authentication for subsequent signings within a continuous session.",
            "is_ai_generated": False,
            "status": "accepted",
            "created_by_id": engineer.id,
            "reviewed_by_id": qa.id,
            "review_notes": "Meets 21 CFR § 11.200(a)(1) dual-factor authentication requirements.",
        },
        {
            "project_id": lims_proj.id,
            "req_id": "REQ-LIMS-003",
            "category": "data_integrity",
            "statement": "The system shall maintain an immutable, automated, time-stamped audit trail recording operator identity, previous value, new value, date/time in UTC, and reason for change for all critical test parameters.",
            "is_ai_generated": False,
            "status": "accepted",
            "created_by_id": engineer.id,
            "reviewed_by_id": qa.id,
            "review_notes": "Complies with ALCOA+ principles and 21 CFR § 11.10(e).",
        },
        {
            "project_id": lims_proj.id,
            "req_id": "REQ-LIMS-004",
            "category": "functional",
            "statement": "The AI Copilot module shall provide automated preliminary anomaly detection on HPLC retention times and flag deviations exceeding 3 standard deviations for human chemist review.",
            "is_ai_generated": True,
            "ai_notes": "EU AI Act High-Risk Candidate (Article 14 Human-in-the-Loop required). Must enforce human sign-off before flagging takes regulatory effect.",
            "status": "draft",
            "created_by_id": engineer.id,
        },
    ]

    req_map = {}
    for r in reqs_data:
        req = await RequirementDocument.find_one(
            RequirementDocument.project_id == r["project_id"],
            RequirementDocument.req_id == r["req_id"],
        )
        if not req:
            req = RequirementDocument(**r)
            await req.insert()
            print(f"  + Created requirement: {req.req_id}")
        else:
            for k, v in r.items():
                setattr(req, k, v)
            await req.save()
            print(f"  * Updated requirement: {req.req_id}")
        req_map[r["req_id"]] = req

    # 4. Seed FMEA Risks
    print("\n[4/6] Seeding FMEA Risk Assessments...")
    risks_data = [
        {
            "project_id": lims_proj.id,
            "risk_id": "RSK-LIMS-001",
            "failure_mode": "HPLC calibration curve fit error leads to incorrect potency calculation and out-of-specification release.",
            "cause": "Algorithmic rounding discrepancy or non-linear baseline drift in detector integration.",
            "effect": "Sub-potent or super-potent drug product released into commercial distribution, posing patient safety hazard.",
            "pre_mitigation_scores": {"severity": 5, "occurrence": 3, "detectability": 3},
            "calculated_pre_risk_level": "High (RPN: 45, Critical Severity: 5)",
            "post_mitigation_scores": {"severity": 5, "occurrence": 1, "detectability": 1},
            "calculated_post_risk_level": "Low (RPN: 5)",
            "status": "accepted",
            "created_by_id": engineer.id,
            "reviewed_by_id": qa.id,
        },
        {
            "project_id": lims_proj.id,
            "risk_id": "RSK-LIMS-002",
            "failure_mode": "Unauthorized operator mutates completed chromatographic results without audit trail capture.",
            "cause": "Direct database access or deficiency in table-level row mutability locks.",
            "effect": "Data integrity breach, regulatory citation (FDA Form 483), inability to defend data authenticity.",
            "pre_mitigation_scores": {"severity": 5, "occurrence": 2, "detectability": 4},
            "calculated_pre_risk_level": "High (RPN: 40)",
            "post_mitigation_scores": {"severity": 5, "occurrence": 1, "detectability": 1},
            "calculated_post_risk_level": "Low (RPN: 5)",
            "status": "accepted",
            "created_by_id": engineer.id,
            "reviewed_by_id": qa.id,
        },
    ]

    risk_map = {}
    for r in risks_data:
        risk = await RiskDocument.find_one(
            RiskDocument.project_id == r["project_id"],
            RiskDocument.risk_id == r["risk_id"],
        )
        if not risk:
            risk = RiskDocument(**r)
            await risk.insert()
            print(f"  + Created risk: {risk.risk_id}")
        else:
            for k, v in r.items():
                setattr(risk, k, v)
            await risk.save()
            print(f"  * Updated risk: {risk.risk_id}")
        risk_map[r["risk_id"]] = risk

    # 5. Seed Test Cases (IQ / OQ / PQ)
    print("\n[5/6] Seeding Verification Protocols (IQ / OQ / PQ)...")
    tests_data = [
        {
            "project_id": lims_proj.id,
            "test_id": "TC-OQ-001",
            "test_type": "oq",
            "title": "Automated Potency Calculation Verification Across 5-Point Calibration Range",
            "status": "approved",
            "preconditions": "HPLC test dataset loaded into LIMS validation sandbox. Reference standard analytical weights verified.",
            "steps": [
                {
                    "step_num": 1,
                    "action": "Inject 5 calibration standards (50%, 75%, 100%, 125%, 150%) into HPLC system.",
                    "expected_result": "Linear regression coefficient R^2 >= 0.9990. Response factors within +/- 2.0% RSD.",
                },
                {
                    "step_num": 2,
                    "action": "Execute automated potency algorithm in LIMS.",
                    "expected_result": "Calculated concentration matches hand-calculated reference value to within +/- 0.05% margin.",
                },
            ],
            "created_by_id": engineer.id,
            "approved_by_id": qa.id,
        },
        {
            "project_id": lims_proj.id,
            "test_id": "TC-OQ-002",
            "test_type": "oq",
            "title": "21 CFR Part 11 Electronic Signature Re-Authentication & Manifestation Test",
            "status": "approved",
            "preconditions": "User logged in with valid session. Approved electronic batch test report ready for release signature.",
            "steps": [
                {
                    "step_num": 1,
                    "action": "Click 'Sign Batch Report' and observe modal credential prompt.",
                    "expected_result": "Modal displays full printed name, UTC timestamp, signature meaning ('Approval as QA Reviewer'), and prompts for password re-entry.",
                },
                {
                    "step_num": 2,
                    "action": "Submit valid credentials and verify signature block manifestation.",
                    "expected_result": "PDF report securely stamped with cryptographic hash, signer identity, role, timestamp, and meaning.",
                },
            ],
            "created_by_id": engineer.id,
            "approved_by_id": qa.id,
        },
    ]

    test_map = {}
    for t in tests_data:
        tc = await TestCaseDocument.find_one(
            TestCaseDocument.project_id == t["project_id"],
            TestCaseDocument.test_id == t["test_id"],
        )
        if not tc:
            tc = TestCaseDocument(**t)
            await tc.insert()
            print(f"  + Created test protocol: {tc.test_id}")
        else:
            for k, v in t.items():
                setattr(tc, k, v)
            await tc.save()
            print(f"  * Updated test protocol: {tc.test_id}")
        test_map[t["test_id"]] = tc

    # 6. Seed Trace Links & Audit Trail
    print("\n[6/6] Establishing Forward & Backward Traceability Matrix & Audit Trail...")
    links = [
        (req_map["REQ-LIMS-001"].id, "requirement", risk_map["RSK-LIMS-001"].id, "risk", "mitigates"),
        (risk_map["RSK-LIMS-001"].id, "risk", test_map["TC-OQ-001"].id, "test_case", "verifies"),
        (req_map["REQ-LIMS-002"].id, "requirement", risk_map["RSK-LIMS-002"].id, "risk", "mitigates"),
        (risk_map["RSK-LIMS-002"].id, "risk", test_map["TC-OQ-002"].id, "test_case", "verifies"),
    ]

    for src_id, src_type, tgt_id, tgt_type, rel in links:
        existing_link = await TraceLinkDocument.find_one(
            TraceLinkDocument.project_id == lims_proj.id,
            TraceLinkDocument.from_artifact_id == src_id,
            TraceLinkDocument.to_artifact_id == tgt_id,
        )
        if not existing_link:
            link = TraceLinkDocument(
                project_id=lims_proj.id,
                from_artifact_type=src_type,
                from_artifact_id=src_id,
                to_artifact_type=tgt_type,
                to_artifact_id=tgt_id,
                relationship_type=rel,
                created_by_id=engineer.id,
            )
            await link.insert()
            print(f"  + Created trace link: {src_type} -> {tgt_type} ({rel})")

    # Seed an Audit Event
    audit_event = AuditEventDocument(
        project_id=lims_proj.id,
        event_type="project.initial_seed",
        actor_id=admin.id,
        description="MongoDB GxP baseline initialization with GAMP 5 artifacts and EU AI Act classification.",
        ip_address="127.0.0.1",
        metadata={"seed_version": "1.0.0", "engine": "beanie_mongodb"},
    )
    await audit_event.insert()
    print("  + Seeded immutable audit event log")

    await close_mongo_connection()
    print("\n" + "=" * 70, flush=True)
    print("[SUCCESS] MongoDB GxP Demo Seeding Finished Successfully!", flush=True)
    print("=" * 70, flush=True)


if __name__ == "__main__":
    asyncio.run(seed_mongodb())

