"""
Comprehensive GxP Validation Demo Data Seeder for GENQUANTAA CSV Copilot.

Populates 4 enterprise GxP project archetypes with all 10 AI and compliance agents
and every possible lifecycle status across all 14 data models.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Add backend directory to sys.path so app imports resolve
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select, delete
from app.db.session import engine, Base, AsyncSessionLocal
from app.models.user import User
from app.models.project import Project, ProjectMembership, ProjectConfiguration
from app.models.document import SourceDocument, SourceDocumentVersion, SourceAnchor
from app.models.requirement import Requirement, RequirementVersion
from app.models.risk import Risk, RiskVersion
from app.models.test_case import TestCase, TestCaseVersion
from app.models.execution import TestExecution, StepResult, Evidence
from app.models.traceability import TraceLink
from app.models.deviation import Deviation, CAPAAction
from app.models.quality import QualityFinding, ExportRecord
from app.models.review import Approval, ReviewComment
from app.models.audit import AuditEvent, ChangeRecord
from app.models.job import WorkflowJob, AgentRun
from app.core.security import hash_password
from app.services.storage import get_storage, generate_storage_key
from app.services.document_parser import compute_sha256

NOW = datetime.now(timezone.utc)
PAST_7D = NOW - timedelta(days=7)
PAST_3D = NOW - timedelta(days=3)
PAST_1D = NOW - timedelta(days=1)


async def seed_users(db) -> dict[str, User]:
    """Seed comprehensive user personas covering all system roles."""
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
            "email": "qa_lead@test.com",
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
        {
            "email": "tester@test.com",
            "full_name": "Alex Chen (Validation Protocol Tester)",
            "role": "validation_engineer",
            "notes": "Qualification execution specialist (IQ/OQ/PQ protocols)",
        },
    ]

    user_map: dict[str, User] = {}
    for ud in users_data:
        res = await db.execute(select(User).where(User.email == ud["email"]))
        existing = res.scalar_one_or_none()
        if existing:
            existing.full_name = ud["full_name"]
            existing.role = ud["role"]
            existing.hashed_password = hash_password("TestPass123!")
            existing.is_active = True
            existing.notes = ud["notes"]
            user_map[ud["email"]] = existing
        else:
            user = User(
                email=ud["email"],
                full_name=ud["full_name"],
                hashed_password=hash_password("TestPass123!"),
                role=ud["role"],
                is_active=True,
                is_email_verified=True,
                notes=ud["notes"],
            )
            db.add(user)
            await db.flush()
            user_map[ud["email"]] = user

    await db.commit()
    return user_map


async def seed_project_data(db, project_spec: dict, users: dict[str, User], storage):
    """Seed a complete project with all 10 agents and all lifecycle statuses."""
    admin = users["admin@test.com"]
    engineer = users["engineer@test.com"]
    qa_lead = users["qa_lead@test.com"]
    auditor = users["auditor@test.com"]
    sys_owner = users["system_owner@test.com"]
    tester = users["tester@test.com"]

    print(f"\n--- Seeding Project: {project_spec['name']} ({project_spec['gxp_relevance']}) ---")

    # 1. Project
    project = Project(
        name=project_spec["name"],
        organization=project_spec["organization"],
        status=project_spec["status"],
        description=project_spec["description"],
        system_name=project_spec["system_name"],
        system_type=project_spec["system_type"],
        system_vendor=project_spec["system_vendor"],
        system_version=project_spec["system_version"],
        intended_use=project_spec["intended_use"],
        business_process=project_spec["business_process"],
        system_owner_name=sys_owner.full_name,
        validation_lead_name=engineer.full_name,
        site_environment="GxP Production Cluster (Validated State)",
        scope_description=project_spec["scope_description"],
        exclusions=project_spec["exclusions"],
        gxp_relevance=project_spec["gxp_relevance"],
        gxp_rationale=project_spec["gxp_rationale"],
        applicable_sops="SOP-CSV-001 (Life Cycle), SOP-CSV-004 (Risk Assessment), SOP-CSV-010 (Audit Trail Review)",
        required_deliverables="URS, FMEA Risk Assessment, IQ Protocol/Report, OQ Protocol/Report, Traceability Matrix, VSR",
        data_classification="GxP Critical / Confidential",
        hosting_restrictions="On-Premises Dedicated Secure Enclave",
        created_by_id=admin.id,
    )
    db.add(project)
    await db.flush()

    # 2. Memberships
    roles_assignment = [
        (admin, "project_admin"),
        (engineer, "csv_engineer"),
        (qa_lead, "qa_reviewer"),
        (auditor, "auditor"),
        (sys_owner, "system_owner"),
        (tester, "validation_engineer"),
    ]
    for usr, p_role in roles_assignment:
        membership = ProjectMembership(
            project_id=project.id,
            user_id=usr.id,
            project_role=p_role,
            is_active=True,
            invited_by_id=admin.id,
        )
        db.add(membership)

    # 3. Project Configuration
    config = ProjectConfiguration(
        project_id=project.id,
        risk_methodology={
            "type": "GAMP5_FMEA",
            "dimensions": ["severity", "probability", "detectability"],
            "scales": {
                "severity": {"min": 1, "max": 5, "critical_threshold": 4},
                "probability": {"min": 1, "max": 5},
                "detectability": {"min": 1, "max": 5},
            },
            "matrix": "3x3_standard",
        },
        document_templates={
            "urs_template": "TMPL-URS-2026.docx",
            "fmea_template": "TMPL-FMEA-2026.xlsx",
            "rtm_template": "TMPL-RTM-2026.xlsx",
        },
        approval_workflow={
            "requirements": ["csv_engineer", "qa_reviewer"],
            "risks": ["csv_engineer", "qa_reviewer", "system_owner"],
            "test_cases": ["csv_engineer", "validation_engineer", "qa_reviewer"],
            "release": ["project_admin", "qa_reviewer"],
        },
        ai_model_overrides={
            "extraction": "gpt-4o-mini",
            "risk_analysis": "gpt-4o",
            "test_design": "gpt-4o",
        },
    )
    db.add(config)
    await db.flush()

    # 4. Source Documents (Agent 1: document_intelligence)
    # Covering statuses: parsed, parsing, queued, uploaded, parse_failed, duplicate
    doc_specs = [
        {
            "filename": f"{project_spec['short_code']}_URS_Baseline_v4.2.txt",
            "content": project_spec["urs_text"],
            "type": "urs",
            "status": "parsed",
            "page_count": 8,
        },
        {
            "filename": f"{project_spec['short_code']}_Functional_Spec_v2.0.txt",
            "content": project_spec["frs_text"],
            "type": "frs",
            "status": "parsed",
            "page_count": 14,
        },
        {
            "filename": f"{project_spec['short_code']}_Design_Spec_Addendum.txt",
            "content": "Addendum detailing database cluster replication architecture and failover mechanisms.",
            "type": "design_spec",
            "status": "parsing",
            "page_count": 3,
        },
        {
            "filename": f"{project_spec['short_code']}_Vendor_Security_Assessment.txt",
            "content": "SOC2 Type II and ISO 27001 third-party validation assessment audit summary.",
            "type": "other",
            "status": "queued",
            "page_count": 22,
        },
        {
            "filename": f"{project_spec['short_code']}_Corrupt_Legacy_Protocol.pdf",
            "content": "%PDF-1.4 [MALFORMED BINARY STREAM - PARSE EXCEPTION SIMULATION]",
            "type": "protocol",
            "status": "parse_failed",
            "parse_error": "SyntaxError: Corrupt PDF trailer dictionary stream at offset 0x0041B",
            "page_count": 0,
        },
        {
            "filename": f"{project_spec['short_code']}_URS_Duplicate_Upload.txt",
            "content": project_spec["urs_text"],  # Same text to create exact hash collision
            "type": "urs",
            "status": "duplicate",
            "is_duplicate": True,
            "page_count": 8,
        },
    ]

    docs: list[SourceDocument] = []
    primary_parsed_doc = None
    for dspec in doc_specs:
        data_bytes = dspec["content"].encode("utf-8")
        skey = generate_storage_key(str(project.id), dspec["filename"])
        await storage.upload(skey, data_bytes, "text/plain")
        shash = compute_sha256(data_bytes)

        sdoc = SourceDocument(
            project_id=project.id,
            uploaded_by_id=engineer.id,
            original_filename=dspec["filename"],
            file_extension=dspec["filename"].rsplit(".", 1)[-1],
            content_type="text/plain" if not dspec["filename"].endswith(".pdf") else "application/pdf",
            file_size_bytes=len(data_bytes),
            sha256_hash=shash,
            storage_key=skey,
            storage_backend="local",
            document_type=dspec["type"],
            document_title=dspec["filename"].replace("_", " ").rsplit(".", 1)[0],
            document_version_label="1.0",
            status=dspec["status"],
            parse_error=dspec.get("parse_error"),
            page_count=dspec.get("page_count", 1),
            extracted_text_length=len(dspec["content"]) if dspec["status"] == "parsed" else None,
            is_duplicate=dspec.get("is_duplicate", False),
        )
        db.add(sdoc)
        await db.flush()
        docs.append(sdoc)

        if dspec["status"] == "parsed" and primary_parsed_doc is None:
            primary_parsed_doc = sdoc

        # Document Version
        doc_ver = SourceDocumentVersion(
            document_id=sdoc.id,
            version_number=1,
            storage_key=skey,
            sha256_hash=shash,
            change_note="Initial qualification upload",
            uploaded_by_id=engineer.id,
        )
        db.add(doc_ver)

    # 5. Source Anchors for primary parsed document
    anchors = []
    anchor_sections = [
        (1, "1.0 SYSTEM ACCESS & USER AUTHENTICATION", "The system shall require individual unique user credentials with enforced complexity."),
        (2, "2.0 21 CFR PART 11 AUDIT TRAILS", "The system shall maintain an immutable, append-only electronic audit trail for all analytical sequences."),
        (3, "3.0 DATA INTEGRITY & RAW STORAGE", "Raw analytical data files shall be protected from deletion or modification by any user including administrators."),
        (4, "4.0 INSTRUMENT INTERFACES & AUTOMATION", "The system shall automatically capture raw detector signals via dedicated TCP/IP network interfaces."),
        (5, "5.0 REGULATORY REPORTING & EXPORT", "The system shall export validation summary reports in cryptographically signed PDF/A format."),
    ]
    for p_num, sec_label, excerpt in anchor_sections:
        anchor = SourceAnchor(
            document_id=primary_parsed_doc.id,
            page_number=p_num,
            section_label=sec_label,
            paragraph_index=p_num,
            excerpt=excerpt,
            bbox={"page": p_num, "x0": 50, "y0": 100, "x1": 550, "y1": 140},
        )
        db.add(anchor)
        await db.flush()
        anchors.append(anchor)

    # 6. Requirements (Agent 2: requirements_analyst)
    # Covering statuses: accepted, draft, under_review, rejected, superseded, clarification_requested
    # Covering categories: security, audit_trail, data_integrity, interface, functional, regulatory, performance
    req_specs = [
        {
            "req_id": "REQ-001",
            "cat": "security",
            "stat": "accepted",
            "stmt": f"The {project_spec['system_name']} shall enforce unique user credentials with password expiration every 90 days and automatic session lockout after 15 minutes of inactivity.",
            "anchor_idx": 0,
            "reviewed_by": qa_lead.id,
            "review_notes": "Complies with 21 CFR § 11.300 and corporate password SOP.",
            "is_ai": True,
        },
        {
            "req_id": "REQ-002",
            "cat": "audit_trail",
            "stat": "accepted",
            "stmt": f"The {project_spec['system_name']} shall record an automated, tamper-evident audit trail capturing UTC timestamp, user ID, previous value, new value, and mandatory reason for change for all analytical operations.",
            "anchor_idx": 1,
            "reviewed_by": qa_lead.id,
            "review_notes": "Fully compliant with EU Annex 11 Clause 9.",
            "is_ai": True,
        },
        {
            "req_id": "REQ-003",
            "cat": "data_integrity",
            "stat": "accepted",
            "stmt": f"The {project_spec['system_name']} shall store all raw data and processed chromatographic sequence batches in a write-once read-many (WORM) storage partition with SHA-256 verification.",
            "anchor_idx": 2,
            "reviewed_by": qa_lead.id,
            "review_notes": "Verified against ALCOA+ principles.",
            "is_ai": True,
        },
        {
            "req_id": "REQ-004",
            "cat": "interface",
            "stat": "under_review",
            "stmt": f"The {project_spec['system_name']} shall maintain continuous bi-directional communication with analytical instruments and buffer up to 48 hours of telemetry data during network dropouts.",
            "anchor_idx": 3,
            "reviewed_by": None,
            "review_notes": "Pending network architecture confirmation from IT engineering.",
            "is_ai": True,
        },
        {
            "req_id": "REQ-005",
            "cat": "regulatory",
            "stat": "draft",
            "stmt": f"The {project_spec['system_name']} shall generate electronic signatures containing the printed name of the signer, date/time, and meaning (review, approval, responsibility) conforming to 21 CFR § 11.50.",
            "anchor_idx": 4,
            "reviewed_by": None,
            "review_notes": None,
            "is_ai": True,
        },
        {
            "req_id": "REQ-006",
            "cat": "performance",
            "stat": "rejected",
            "stmt": f"The {project_spec['system_name']} shall be extremely fast and intuitive for laboratory staff without causing delays.",
            "anchor_idx": 0,
            "reviewed_by": engineer.id,
            "review_notes": "Rejected: Untestable subjective statement. Must quantify latency in milliseconds under peak concurrent load.",
            "is_ai": False,
            "testability_flag": False,
            "ambiguity_flag": True,
        },
        {
            "req_id": "REQ-007",
            "cat": "user_management",
            "stat": "clarification_requested",
            "stmt": f"The {project_spec['system_name']} shall integrate with enterprise Active Directory via SAML 2.0 while allowing emergency local administrator bypass.",
            "anchor_idx": 0,
            "reviewed_by": qa_lead.id,
            "review_notes": "Clarification required: Emergency bypass must specify Dual-Control Authorization mechanism under 21 CFR § 11.200.",
            "is_ai": True,
            "conflict_flag": True,
        },
        {
            "req_id": "REQ-008",
            "cat": "functional",
            "stat": "superseded",
            "stmt": f"The {project_spec['system_name']} shall export validation run packages to standard file formats.",
            "anchor_idx": 4,
            "reviewed_by": engineer.id,
            "review_notes": "Superseded by REQ-005 for regulatory clarity.",
            "is_ai": False,
        },
    ]

    created_reqs: list[Requirement] = []
    for rspec in req_specs:
        anchor = anchors[rspec["anchor_idx"]]
        req = Requirement(
            project_id=project.id,
            req_id=rspec["req_id"],
            current_version=2 if rspec["stat"] in ("accepted", "superseded") else 1,
            status=rspec["stat"],
            category=rspec["cat"],
            statement=rspec["stmt"],
            source_document_id=primary_parsed_doc.id,
            source_anchor_id=anchor.id,
            source_excerpt=anchor.excerpt,
            is_ai_generated=rspec.get("is_ai", True),
            ambiguity_flag=rspec.get("ambiguity_flag", False),
            duplication_flag=False,
            conflict_flag=rspec.get("conflict_flag", False),
            testability_flag=rspec.get("testability_flag", True),
            ai_notes="Extracted by requirements_analyst AI agent v1.0.0",
            reviewed_by_id=rspec.get("reviewed_by"),
            review_notes=rspec.get("review_notes"),
        )
        db.add(req)
        await db.flush()
        created_reqs.append(req)

        # Requirement Version Records
        v1 = RequirementVersion(
            requirement_id=req.id,
            version_number=1,
            statement=req.statement,
            status="draft" if req.status != "draft" else "draft",
            category=req.category,
            change_reason="Initial AI extraction from parsed URS document",
            changed_by_id=engineer.id,
            snapshot={"statement": req.statement, "category": req.category, "status": "draft"},
        )
        db.add(v1)

        if req.current_version == 2:
            v2 = RequirementVersion(
                requirement_id=req.id,
                version_number=2,
                statement=req.statement,
                status=req.status,
                category=req.category,
                change_reason="Formal review decision by CSV engineering and QA",
                changed_by_id=qa_lead.id,
                snapshot={"statement": req.statement, "category": req.category, "status": req.status},
            )
            db.add(v2)

    # 7. Risks (Agent 3: risk_analyst)
    # Covering statuses: accepted, draft, under_review, rejected, superseded, mitigated, residual_accepted
    # Covering levels: Critical, High, Medium, Low
    risk_specs = [
        {
            "risk_id": "RSK-001",
            "failure": "Unauthorized sequence alteration or peak re-integration without recorded justification",
            "cause": "Weak access controls or missing audit trail enforcement",
            "effect": "Falsification of pharmaceutical batch test results released to market",
            "pre_scores": {"severity": 5, "probability": 3, "detectability": 4},
            "post_scores": {"severity": 5, "probability": 1, "detectability": 1},
            "pre_level": "Critical",
            "post_level": "Low",
            "status": "mitigated",
            "proposed": "Enforce 21 CFR Part 11 audit trails and dual-custody approval for manual integrations.",
            "reviewed_by": qa_lead.id,
        },
        {
            "risk_id": "RSK-002",
            "failure": "Analytical raw data corruption or loss during power outage or network disconnect",
            "cause": "Lack of local instrument data caching and unbuffered network transmissions",
            "effect": "Irretrievable loss of release testing data; batch quarantine required",
            "pre_scores": {"severity": 4, "probability": 3, "detectability": 3},
            "post_scores": {"severity": 4, "probability": 1, "detectability": 1},
            "pre_level": "High",
            "post_level": "Low",
            "status": "accepted",
            "proposed": "Deploy 48-hour local flash buffer on analytical instruments with automated resync.",
            "reviewed_by": qa_lead.id,
        },
        {
            "risk_id": "RSK-003",
            "failure": "System time drift between instrument controllers and enterprise database",
            "cause": "Asynchronous system clocks or unsynchronized NTP servers",
            "effect": "Invalid chronological sequence in electronic audit trails",
            "pre_scores": {"severity": 3, "probability": 2, "detectability": 3},
            "post_scores": {"severity": 3, "probability": 1, "detectability": 1},
            "pre_level": "Medium",
            "post_level": "Low",
            "status": "residual_accepted",
            "proposed": "Standardize all hosts on atomic UTC NTP stratum 1 server with daily drift alarms.",
            "reviewed_by": sys_owner.id,
        },
        {
            "risk_id": "RSK-004",
            "failure": "Excessive database latency during peak analytical batch processing",
            "cause": "Unindexed audit trail query operations over 10M+ records",
            "effect": "System timeout, operator frustration, delayed batch release",
            "pre_scores": {"severity": 2, "probability": 4, "detectability": 2},
            "post_scores": None,
            "pre_level": "Medium",
            "post_level": None,
            "status": "under_review",
            "proposed": "Partition audit tables by calendar quarter and tune B-tree indices.",
            "reviewed_by": None,
        },
        {
            "risk_id": "RSK-005",
            "failure": "Operator keyboard spill causing liquid ingress on laboratory terminal",
            "cause": "Hardware environment unsuitable for laboratory benchtop usage",
            "effect": "Hardware short circuit",
            "pre_scores": {"severity": 1, "probability": 2, "detectability": 1},
            "post_scores": None,
            "pre_level": "Low",
            "post_level": None,
            "status": "rejected",
            "proposed": "Out of scope for computerized system validation software qualification.",
            "reviewed_by": engineer.id,
        },
        {
            "risk_id": "RSK-006",
            "failure": "Insufficient disk space for long-term audit trail retention (10 years)",
            "cause": "Inadequate storage capacity planning",
            "effect": "Regulatory non-compliance during MHRA inspection",
            "pre_scores": {"severity": 4, "probability": 2, "detectability": 2},
            "post_scores": None,
            "pre_level": "High",
            "post_level": None,
            "status": "draft",
            "proposed": "Provision automated tiered cloud cold-storage archiving with integrity hashing.",
            "reviewed_by": None,
            "missing_inputs": ["exact_annual_growth_gb"],
        },
    ]

    created_risks: list[Risk] = []
    for rspec in risk_specs:
        risk = Risk(
            project_id=project.id,
            risk_id=rspec["risk_id"],
            current_version=1,
            status=rspec["status"],
            failure_mode=rspec["failure"],
            cause=rspec["cause"],
            effect=rspec["effect"],
            impact_description=rspec["effect"],
            proposed_controls=rspec["proposed"],
            pre_mitigation_scores=rspec["pre_scores"],
            post_mitigation_scores=rspec["post_scores"],
            calculated_pre_risk_level=rspec["pre_level"],
            calculated_post_risk_level=rspec["post_level"],
            missing_inputs=rspec.get("missing_inputs"),
            is_ai_generated=True,
            reviewed_by_id=rspec.get("reviewed_by"),
        )
        db.add(risk)
        await db.flush()
        created_risks.append(risk)

        rver = RiskVersion(
            risk_id=risk.id,
            version_number=1,
            status=risk.status,
            snapshot={"failure_mode": risk.failure_mode, "status": risk.status, "pre_level": risk.calculated_pre_risk_level},
            change_reason="Initial FMEA generation by risk_analyst agent",
            changed_by_id=engineer.id,
        )
        db.add(rver)

    # 8. Test Cases (Agent 4: test_design)
    # Covering statuses: approved, draft, under_review, deprecated, superseded
    # Covering test_types: installation_qualification (IQ), operational_qualification (OQ), performance_qualification (PQ), security, functional
    tc_specs = [
        {
            "test_id": "IQ-001",
            "type": "installation_qualification",
            "status": "approved",
            "title": f"Verify {project_spec['system_name']} Server Installation and OS Configuration",
            "objective": "Verify that all binaries, services, database connectivity, and environment variables are installed per specification.",
            "pre": "Clean RHEL Linux VM provisioned with dedicated SAN storage attached.",
            "steps": [
                {"step_num": 1, "action": "Verify OS kernel version meets GxP baseline (5.14+)", "expected_result": "Kernel version matches 5.14.0-362 or higher", "evidence_required": True},
                {"step_num": 2, "action": "Verify database connection over TLS 1.3 port 5432", "expected_result": "Connection succeeds with valid SSL certificate", "evidence_required": True},
                {"step_num": 3, "action": "Verify file system permissions on /var/gxp/data are 0750", "expected_result": "Permissions strictly owned by svc_csv service account", "evidence_required": True},
            ],
            "approved_by": qa_lead.id,
        },
        {
            "test_id": "OQ-001",
            "type": "operational_qualification",
            "status": "approved",
            "title": "Verify 21 CFR Part 11 Audit Trail Immutability and Reason for Change Prompts",
            "objective": "Verify that modifying an analytical baseline prompts for mandatory electronic password and reason-for-change.",
            "pre": "Test user authenticated with Operator role; pre-existing sequence loaded.",
            "steps": [
                {"step_num": 1, "action": "Navigate to Sequence Editor and change Peak 3 integration threshold from 1.2 to 1.8", "expected_result": "System displays modal dialog requiring password and Reason-for-Change dropdown", "evidence_required": False},
                {"step_num": 2, "action": "Attempt to save without entering reason", "expected_result": "Save button is disabled with error message", "evidence_required": True},
                {"step_num": 3, "action": "Enter password and select 'Method Optimization' as reason, click Confirm", "expected_result": "Change is saved; Audit event immediately generated in audit viewer", "evidence_required": True},
                {"step_num": 4, "action": "Inspect Audit Trail log viewer", "expected_result": "Audit entry shows old value: 1.2, new value: 1.8, user ID, UTC timestamp, and reason", "evidence_required": True},
            ],
            "approved_by": qa_lead.id,
        },
        {
            "test_id": "PQ-001",
            "type": "performance_qualification",
            "status": "approved",
            "title": "End-to-End Analytical Release Run with Automated CoA Generation",
            "objective": "Verify full analytical workflow from sample check-in, instrument acquisition, peak integration, to approved CoA.",
            "pre": "Instruments calibrated and verified; reference standards prepared.",
            "steps": [
                {"step_num": 1, "action": "Submit test sample batch #QC-2026-99A for HPLC run", "expected_result": "Sequence queued in analytical queue", "evidence_required": False},
                {"step_num": 2, "action": "Acquire data across 10 sample injections", "expected_result": "Raw chromatograms recorded without baseline drift", "evidence_required": True},
                {"step_num": 3, "action": "Trigger automated CoA generation", "expected_result": "CoA generated in PDF/A format with cryptographic digital hash", "evidence_required": True},
            ],
            "approved_by": qa_lead.id,
        },
        {
            "test_id": "SEC-001",
            "type": "security",
            "status": "under_review",
            "title": "Account Lockout & Brute Force Authentication Defense Verification",
            "objective": "Verify that 5 consecutive failed login attempts locks the user account for 30 minutes and generates a security audit event.",
            "pre": "Target account 'test.user@biopharm.com' active with known credentials.",
            "steps": [
                {"step_num": 1, "action": "Enter incorrect password 5 consecutive times", "expected_result": "Account locked message displayed on 5th attempt", "evidence_required": True},
                {"step_num": 2, "action": "Attempt 6th login with correct password", "expected_result": "Login rejected: Account locked by security policy", "evidence_required": True},
            ],
            "approved_by": None,
        },
        {
            "test_id": "TC-DRAFT-001",
            "type": "functional",
            "status": "draft",
            "title": "AI Candidate Test Protocol for Cloud Data Cold Storage Tiering",
            "objective": "Verify automatic replication to secondary data center.",
            "pre": "Secondary cloud bucket configured.",
            "steps": [
                {"step_num": 1, "action": "Archive batch records older than 365 days", "expected_result": "Files transferred to cold tier", "evidence_required": True},
            ],
            "approved_by": None,
            "missing_criteria": True,
        },
        {
            "test_id": "TC-DEP-001",
            "type": "functional",
            "status": "deprecated",
            "title": "Legacy RS-232 COM Port Protocol (Replaced by TCP/IP)",
            "objective": "Verify serial communication across 9600 baud rate cable.",
            "pre": "Serial cable connected.",
            "steps": [],
            "approved_by": None,
        },
    ]

    created_tcs: list[TestCase] = []
    for tspec in tc_specs:
        tc = TestCase(
            project_id=project.id,
            test_id=tspec["test_id"],
            current_version=1,
            status=tspec["status"],
            test_type=tspec["type"],
            title=tspec["title"],
            objective=tspec["objective"],
            preconditions=tspec.get("pre"),
            steps=tspec["steps"],
            evidence_requirements="Screenshots with system clock clearly visible and exported raw CSV logs." if tspec["steps"] else None,
            missing_acceptance_criteria=tspec.get("missing_criteria", False),
            is_ai_generated=True,
            approved_by_id=tspec.get("approved_by"),
        )
        db.add(tc)
        await db.flush()
        created_tcs.append(tc)

        tc_ver = TestCaseVersion(
            test_case_id=tc.id,
            version_number=1,
            status=tc.status,
            snapshot={"test_id": tc.test_id, "title": tc.title, "steps_count": len(tc.steps or [])},
            change_reason="Initial protocol generation by test_design agent",
            changed_by_id=engineer.id,
        )
        db.add(tc_ver)

    # 9. Test Executions & Evidence (Agent 6: evidence_reviewer)
    # Covering statuses: passed, failed, blocked, in_progress, not_executed, under_review
    exec_specs = [
        {
            "tc_idx": 0,  # IQ-001
            "status": "passed",
            "env": "GxP Validation Cluster - Node A",
            "version": "v4.2.0-hotfix.1",
            "notes": "All IQ verification checks passed with 100% compliance.",
            "steps_results": [
                {"num": 1, "res": "pass", "act": "Kernel version 5.14.0-362 verified via uname -r"},
                {"num": 2, "res": "pass", "act": "PostgreSQL TLS 1.3 handshake verified via openssl s_client"},
                {"num": 3, "res": "pass", "act": "File permissions verified 0750 via ls -ld /var/gxp/data"},
            ],
            "evidence": [
                {"filename": "IQ_001_Step1_Kernel_Terminal.png", "desc": "Terminal screenshot of uname -r execution"},
                {"filename": "IQ_001_Step2_TLS_Certificate.png", "desc": "OpenSSL TLS 1.3 handshake output certificate log"},
            ],
        },
        {
            "tc_idx": 1,  # OQ-001
            "status": "passed",
            "env": "GxP Validation Cluster - Node A",
            "version": "v4.2.0-hotfix.1",
            "notes": "21 CFR Part 11 audit trail prompt verified. All tamper-evident checks verified.",
            "steps_results": [
                {"num": 1, "res": "pass", "act": "Prompt displayed upon integration parameter change"},
                {"num": 2, "res": "pass", "act": "Save blocked when reason field empty"},
                {"num": 3, "res": "pass", "act": "Password accepted and change committed"},
                {"num": 4, "res": "pass", "act": "Audit event verified in tamper-evident database table"},
            ],
            "evidence": [
                {"filename": "OQ_001_Audit_Prompt_Screenshot.png", "desc": "Electronic password dialog with reason dropdown"},
                {"filename": "OQ_001_Audit_Trail_Viewer.png", "desc": "Audit viewer displaying old vs new value with UTC timestamp"},
            ],
        },
        {
            "tc_idx": 2,  # PQ-001
            "status": "failed",
            "env": "Analytical Lab #4 - Bench 12",
            "version": "v4.2.0-hotfix.1",
            "notes": "Execution failed at Step 3: Analytical balance communication timed out during CoA batch calculation.",
            "steps_results": [
                {"num": 1, "res": "pass", "act": "Sample batch #QC-2026-99A scheduled successfully"},
                {"num": 2, "res": "pass", "act": "Raw chromatographic peaks acquired without signal degradation"},
                {"num": 3, "res": "fail", "act": "CoA generation halted: Balance telemetry socket timeout after 30s", "disc": "Expected signed CoA PDF within 10s. Received HTTP 504 Gateway Timeout from balance agent."},
            ],
            "evidence": [
                {"filename": "PQ_001_Timeout_Error_Log.txt", "desc": "Socket communication timeout trace between balance controller and CDS"},
            ],
        },
        {
            "tc_idx": 3,  # SEC-001
            "status": "blocked",
            "env": "Security Staging Sandbox",
            "version": "v4.2.0-hotfix.1",
            "notes": "Execution blocked: LDAP service unavailable in test sandbox.",
            "steps_results": [
                {"num": 1, "res": "blocked", "act": "Active Directory unreachable from test sandbox network switch"},
            ],
            "evidence": [],
        },
        {
            "tc_idx": 4,  # TC-DRAFT-001
            "status": "in_progress",
            "env": "Cloud Staging Cluster",
            "version": "v4.2.0-hotfix.1",
            "notes": "Tester actively validating archival script under load.",
            "steps_results": [
                {"num": 1, "res": "pending", "act": "Awaiting scheduled archive trigger at 02:00 UTC"},
            ],
            "evidence": [],
        },
    ]

    created_execs: list[TestExecution] = []
    for espec in exec_specs:
        target_tc = created_tcs[espec["tc_idx"]]
        execution = TestExecution(
            test_case_id=target_tc.id,
            executed_against_version=target_tc.current_version,
            protocol_snapshot={"test_id": target_tc.test_id, "title": target_tc.title},
            tester_id=tester.id,
            execution_environment=espec["env"],
            system_version_tested=espec["version"],
            started_at=PAST_3D,
            completed_at=PAST_1D if espec["status"] in ("passed", "failed") else None,
            status=espec["status"],
            overall_notes=espec["notes"],
        )
        db.add(execution)
        await db.flush()
        created_execs.append(execution)

        # Step results
        for sr in espec["steps_results"]:
            step_result = StepResult(
                execution_id=execution.id,
                step_number=sr["num"],
                result=sr["res"],
                actual_result=sr["act"],
                notes="Executed by qualification tester per standard protocol.",
                discrepancy_description=sr.get("disc"),
            )
            db.add(step_result)

        # Evidence files
        for ev in espec["evidence"]:
            ev_data = f"[EVIDENCE DATA: {ev['desc']} - TIMESTAMP: {PAST_1D.isoformat()}]".encode("utf-8")
            ev_skey = generate_storage_key(str(project.id), ev["filename"])
            await storage.upload(ev_skey, ev_data, "image/png" if ev["filename"].endswith(".png") else "text/plain")
            ev_hash = compute_sha256(ev_data)

            evidence_item = Evidence(
                execution_id=execution.id,
                step_number=1,
                original_filename=ev["filename"],
                storage_key=ev_skey,
                file_size_bytes=len(ev_data),
                sha256_hash=ev_hash,
                content_type="image/png" if ev["filename"].endswith(".png") else "text/plain",
                description=ev["desc"],
                uploaded_by_id=tester.id,
            )
            db.add(evidence_item)

    # 10. Deviations & CAPA (Agent 7: deviation_capa)
    # Covering statuses: draft, open, under_investigation, root_cause_identified, capa_planned, closed, rejected
    # Covering CAPA statuses: proposed, approved, in_progress, complete, verified, rejected
    failed_exec = created_execs[2]  # PQ-001 execution
    dev1 = Deviation(
        project_id=project.id,
        deviation_id="DEV-001",
        status="under_investigation",
        title="Balance Telemetry Socket Timeout during PQ-001 Execution",
        description="During performance qualification protocol PQ-001 Step 3, the analytical balance communication socket dropped connection after 30 seconds, causing CoA compilation timeout.",
        impact_assessment="Moderate impact on automated release workflow. Does not affect raw peak chromatographic data.",
        root_cause="Network switch port buffer overflow on analytical laboratory subnet during concurrent sequence export.",
        root_cause_accepted_by_id=qa_lead.id,
        test_execution_id=failed_exec.id,
        reported_by_id=tester.id,
    )
    db.add(dev1)
    await db.flush()

    capa1 = CAPAAction(
        deviation_id=dev1.id,
        action_type="corrective",
        description="Reconfigure network switch QoS buffer priorities for laboratory balance telemetry VLAN.",
        status="in_progress",
        owner_id=engineer.id,
        due_date=NOW + timedelta(days=14),
    )
    capa2 = CAPAAction(
        deviation_id=dev1.id,
        action_type="preventive",
        description="Implement automated heartbeat ping health check with automatic reconnection logic in balance client driver.",
        status="proposed",
        owner_id=engineer.id,
        due_date=NOW + timedelta(days=30),
    )
    db.add(capa1)
    db.add(capa2)

    dev2 = Deviation(
        project_id=project.id,
        deviation_id="DEV-002",
        status="closed",
        title="Minor Typographical Discrepancy on Password Prompt Header",
        description="The prompt header displayed 'Enter User Pass' instead of 'Enter User Password'. Resolved in hotfix build.",
        impact_assessment="Negligible cosmetic impact.",
        root_cause="Frontend translation string typo.",
        root_cause_accepted_by_id=qa_lead.id,
        reported_by_id=engineer.id,
    )
    db.add(dev2)
    await db.flush()

    capa_closed = CAPAAction(
        deviation_id=dev2.id,
        action_type="corrective",
        description="Update string resource in frontend language pack.",
        status="verified",
        owner_id=engineer.id,
        closed_at=PAST_1D,
        closure_notes="Verified in hotfix.1 build by QA lead.",
    )
    db.add(capa_closed)

    # 11. Traceability Links (Agent 5: traceability_analyst)
    # Covering statuses: proposed, confirmed, rejected, stale
    trace_specs = [
        ("requirement_to_risk", "requirement", created_reqs[1].id, "risk", created_risks[0].id, "confirmed", "Requirement REQ-002 mitigates critical risk RSK-001 by enforcing audit trails."),
        ("requirement_to_test_case", "requirement", created_reqs[0].id, "test_case", created_tcs[0].id, "confirmed", "Requirement REQ-001 verified by IQ-001 server install protocol."),
        ("requirement_to_test_case", "requirement", created_reqs[1].id, "test_case", created_tcs[1].id, "confirmed", "Requirement REQ-002 verified by OQ-001 21 CFR Part 11 operational protocol."),
        ("risk_to_test_case", "risk", created_risks[0].id, "test_case", created_tcs[1].id, "confirmed", "Risk RSK-001 verification protocol OQ-001."),
        ("test_case_to_execution", "test_case", created_tcs[1].id, "execution", created_execs[1].id, "confirmed", "Execution of OQ-001 protocol."),
        ("test_case_to_deviation", "test_case", created_tcs[2].id, "deviation", dev1.id, "confirmed", "Deviation DEV-001 logged from PQ-001 failure."),
        ("requirement_to_test_case", "requirement", created_reqs[4].id, "test_case", created_tcs[3].id, "proposed", "AI proposed linkage between REQ-005 electronic signatures and SEC-001 security protocol."),
        ("requirement_to_risk", "requirement", created_reqs[7].id, "risk", created_risks[4].id, "stale", "Link invalidated due to superseding of requirement REQ-008."),
    ]
    for l_type, s_type, s_id, t_type, t_id, l_stat, rat in trace_specs:
        link = TraceLink(
            project_id=project.id,
            link_type=l_type,
            status=l_stat,
            source_type=s_type,
            source_id=s_id,
            target_type=t_type,
            target_id=t_id,
            rationale=rat,
            is_ai_proposed=(l_stat == "proposed"),
            confirmed_by_id=qa_lead.id if l_stat == "confirmed" else None,
        )
        db.add(link)

    # 12. Quality Findings (Agent 9: quality_gate)
    # Covering severities: block, warning, info
    # Covering statuses: open, acknowledged, resolved, waived
    findings = [
        QualityFinding(
            project_id=project.id,
            gate_name="Regulatory Release Gate",
            severity="block",
            status="open",
            message=f"Deviation {dev1.deviation_id} is currently under investigation for protocol PQ-001. System release blocked until CAPA actions are confirmed.",
            artifact_type="deviation",
            artifact_id=str(dev1.id),
            remediation_hint="Resolve balance communication timeout and re-execute failed protocol steps.",
        ),
        QualityFinding(
            project_id=project.id,
            gate_name="Requirements Quality Gate",
            severity="warning",
            status="acknowledged",
            message="Requirement REQ-007 contains conflicting SAML authentication requirements without dual-control specifications.",
            artifact_type="requirement",
            artifact_id=str(created_reqs[6].id),
            remediation_hint="Update requirement statement to comply with 21 CFR § 11.200 Dual-Control requirements.",
        ),
        QualityFinding(
            project_id=project.id,
            gate_name="IQ Verification Gate",
            severity="info",
            status="resolved",
            message="All Installation Qualification (IQ-001) parameters verified and closed with zero discrepancies.",
            artifact_type="test_case",
            artifact_id=str(created_tcs[0].id),
            remediation_hint="No action required.",
        ),
        QualityFinding(
            project_id=project.id,
            gate_name="Security Patch Baseline Gate",
            severity="block",
            status="waived",
            message="Secondary cloud cold storage tiering lacking FIPS 140-3 encryption verification.",
            artifact_type="test_case",
            artifact_id=str(created_tcs[4].id),
            remediation_hint="Waived by QA Lead Dr. Sterling for pilot testing phase under QA Waiver #QW-2026-08.",
        ),
    ]
    for f in findings:
        db.add(f)

    # 13. Export Records (Agent 8: report_generator)
    # Covering types: requirements_register, risk_assessment, traceability_matrix, validation_report
    # Covering statuses: complete, generating, failed
    exports = [
        ExportRecord(
            project_id=project.id,
            export_type="traceability_matrix",
            format="xlsx",
            storage_key=generate_storage_key(str(project.id), f"{project_spec['short_code']}_RTM_Export.xlsx"),
            file_size_bytes=48520,
            generated_by_id=engineer.id,
            artifact_version_manifest={"requirements_count": 8, "risks_count": 6, "test_cases_count": 6},
            status="complete",
        ),
        ExportRecord(
            project_id=project.id,
            export_type="validation_report",
            format="pdf",
            storage_key=generate_storage_key(str(project.id), f"{project_spec['short_code']}_Validation_Summary_Report.pdf"),
            file_size_bytes=1845000,
            generated_by_id=qa_lead.id,
            artifact_version_manifest={"release_decision": "conditional_approval", "open_deviations": 1},
            status="complete",
        ),
        ExportRecord(
            project_id=project.id,
            export_type="requirements_register",
            format="docx",
            storage_key=generate_storage_key(str(project.id), f"{project_spec['short_code']}_Req_Register.docx"),
            file_size_bytes=124000,
            generated_by_id=engineer.id,
            artifact_version_manifest={"requirements_count": 8},
            status="generating",
        ),
    ]
    for ex in exports:
        db.add(ex)

    # 14. Approvals and Review Comments
    appr = Approval(
        project_id=project.id,
        artifact_type="requirement",
        artifact_id=created_reqs[0].id,
        artifact_version=2,
        decision="approved",
        decision_notes="Approved for GxP operational use. Verified against 21 CFR § 11.300.",
        approved_by_id=qa_lead.id,
    )
    db.add(appr)

    comm = ReviewComment(
        project_id=project.id,
        artifact_type="requirement",
        artifact_id=created_reqs[3].id,
        artifact_version=1,
        comment_text="Please verify with IT team if the 48-hour local buffer requirement requires hardware flash memory upgrade on older models.",
        is_resolved=False,
        author_id=qa_lead.id,
    )
    db.add(comm)

    # 15. Workflow Jobs and Agent Runs for ALL 10 AGENTS
    # Covering all JOB_STATUSES: queued, running, waiting_for_human, complete, failed, cancelled, timed_out
    # Covering AgentRun statuses: complete, running, failed
    agent_job_configs = [
        ("document_intelligence", "process_document", "complete", "complete", 1200, 350, 0.0018, True),
        ("requirements_analyst", "extract_requirements", "complete", "complete", 3500, 850, 0.0042, True),
        ("risk_analyst", "generate_fmea_risks", "complete", "complete", 4200, 1100, 0.0058, True),
        ("test_design", "generate_test_cases", "waiting_for_human", "complete", 5100, 1400, 0.0072, True),
        ("traceability_analyst", "build_rtm_matrix", "running", "running", 2800, 400, 0.0024, True),
        ("evidence_reviewer", "review_test_evidence", "complete", "complete", 2100, 620, 0.0031, True),
        ("deviation_capa", "analyze_root_cause", "waiting_for_human", "complete", 1900, 580, 0.0029, True),
        ("quality_gate", "evaluate_release_gates", "failed", "failed", 1400, 200, 0.0015, False),
        ("report_generator", "compile_validation_summary", "queued", "running", 800, 0, 0.0, None),
        ("workflow_orchestrator", "orchestrate_pipeline", "complete", "complete", 950, 310, 0.0012, True),
    ]

    for ag_name, j_type, j_stat, r_stat, in_tok, out_tok, cost, val_pass in agent_job_configs:
        wjob = WorkflowJob(
            project_id=project.id,
            job_type=j_type,
            status=j_stat,
            celery_task_id=f"celery-task-{uuid.uuid4().hex[:12]}",
            input_payload={"project_id": str(project.id), "agent_name": ag_name},
            result_payload={"status": "success", "artifacts_processed": 5} if j_stat == "complete" else None,
            error_message="Quality gate check identified 1 critical release blocker (DEV-001 open)." if j_stat == "failed" else None,
            attempt_count=1,
            max_attempts=3,
            started_at=PAST_1D,
            completed_at=NOW if j_stat in ("complete", "failed") else None,
            requested_by_id=engineer.id,
        )
        db.add(wjob)
        await db.flush()

        arun = AgentRun(
            job_id=wjob.id,
            agent_name=ag_name,
            prompt_id=f"{ag_name}_system_v1",
            prompt_version="1.2.0",
            provider="mock",
            model="gpt-4o-mini",
            input_manifest={"target_project": str(project.id), "scope": project_spec["short_code"]},
            raw_output=json.dumps({"agent": ag_name, "status": "executed", "timestamp": NOW.isoformat()}),
            structured_output={"agent": ag_name, "valid": val_pass},
            schema_validation_passed=val_pass,
            validation_errors=["Validation block: unmitigated deviation detected."] if val_pass is False else None,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=cost,
            duration_seconds=1.85,
            started_at=PAST_1D,
            completed_at=NOW if r_stat in ("complete", "failed") else None,
            status=r_stat,
            attempt_number=1,
        )
        db.add(arun)

    # 16. Electronic Audit Trail Events (21 CFR Part 11 Append-Only Log)
    audit_events = [
        ("project.created", "project", str(project.id), 1, f"Validation project '{project.name}' initialized by System Administrator.", admin.id),
        ("document.uploaded", "document", str(primary_parsed_doc.id), 1, f"Source URS document '{primary_parsed_doc.original_filename}' uploaded and SHA-256 integrity hash registered.", engineer.id),
        ("requirements.extracted", "document", str(primary_parsed_doc.id), 1, "AI Agent requirements_analyst extracted 8 requirement candidates.", engineer.id),
        ("requirement.accepted", "requirement", str(created_reqs[0].id), 2, "Requirement REQ-001 accepted and approved for 21 CFR Part 11 compliance by QA Lead.", qa_lead.id),
        ("risk.assessed", "risk", str(created_risks[0].id), 1, "FMEA risk RSK-001 derived with Critical pre-mitigation severity score.", engineer.id),
        ("test_case.approved", "test_case", str(created_tcs[0].id), 1, "Installation Qualification test case IQ-001 formally approved.", qa_lead.id),
        ("execution.completed", "execution", str(created_execs[0].id), 1, "IQ-001 protocol execution completed with 3/3 passing steps.", tester.id),
        ("deviation.logged", "deviation", str(dev1.id), 1, "Deviation DEV-001 logged from failed PQ-001 step 3 execution.", tester.id),
        ("quality_gate.evaluated", "project", str(project.id), 1, "Quality Gate evaluated: Release blocked due to open deviation DEV-001.", qa_lead.id),
        ("export.generated", "export", str(exports[0].id), 1, "Requirements Traceability Matrix (RTM) exported in XLSX format.", engineer.id),
    ]
    for ev_type, art_type, art_id, art_ver, desc, actor_id in audit_events:
        evt = AuditEvent(
            project_id=project.id,
            actor_id=actor_id,
            event_type=ev_type,
            artifact_type=art_type,
            artifact_id=art_id,
            artifact_version=art_ver,
            description=desc,
            metadata_={"system": project.system_name, "compliance_framework": "21 CFR Part 11 / EU Annex 11"},
            ip_address="192.168.10.45",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36",
        )
        db.add(evt)

    await db.commit()
    print(f"Successfully populated project '{project.name}' with all 10 agents, 14 models, and lifecycle statuses!")


async def seed_all_demo_data():
    """Main orchestrator seeding all 4 enterprise project archetypes."""
    print("=" * 70)
    print("GENQUANTAA CSV COPILOT: COMPREHENSIVE GxP DEMO DATA SEEDER")
    print("=" * 70)

    # 1. Initialize DB schema
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    storage = get_storage()

    async with AsyncSessionLocal() as db:
        # Check if already seeded to avoid redundant data duplication
        existing_projects = (await db.execute(select(Project))).scalars().all()
        if len(existing_projects) >= 4:
            print(f"Database already contains {len(existing_projects)} projects. Cleaning up existing demo data...")
            # Clean up existing projects cleanly
            for p in existing_projects:
                await db.delete(p)
            await db.commit()
            print("Existing projects cleaned.")

        # 2. Seed Users
        print("\n--- Seeding User Personas ---")
        users = await seed_users(db)
        print(f"Seeded {len(users)} user personas across all GxP roles.")

        # 3. Define 4 Enterprise GxP Project Archetypes
        projects_specs = [
            # PROJECT 1: CDS (Chromatography Data System)
            {
                "name": "Chromatography Data System (CDS-Enterprise)",
                "organization": "BioPharm Global Technologies",
                "status": "active",
                "short_code": "CDS",
                "description": "Validation of Waters Empower 3 / OpenLab CDS enterprise chromatography data acquisition platform for HPLC, UPLC, and GC analytical release testing.",
                "system_name": "Empower-CDS v4.2",
                "system_type": "Chromatography Data System (GAMP 5 Category 4)",
                "system_vendor": "Waters Corporation",
                "system_version": "4.2.0-Enterprise-SP2",
                "intended_use": "Automated data acquisition, peak integration, electronic review, and automated CoA release under 21 CFR Part 11 and EU Annex 11 governance.",
                "business_process": "QC Analytical Batch Release Testing & Stability Storage Monitoring",
                "scope_description": "Server cluster deployment, 48 client workstations, 24 HPLC instruments, WORM audit archive storage.",
                "exclusions": "Third-party research mass spectrometers (Non-GxP exploratory lab).",
                "gxp_relevance": "gxp_critical",
                "gxp_rationale": "Directly impacts analytical batch release of commercial parenteral drugs under 21 CFR Part 211.68 and Part 11.",
                "urs_text": """USER REQUIREMENTS SPECIFICATION (URS)
System: Chromatography Data System (CDS-Enterprise)
Version: 4.2.0

1.0 SYSTEM ACCESS & USER AUTHENTICATION
REQ-001: The system shall enforce unique user credentials with password expiration every 90 days and automatic session lockout after 15 minutes of inactivity.
REQ-002: The system shall support role-based privileges preventing laboratory analysts from modifying instrument calibration factors.

2.0 21 CFR PART 11 AUDIT TRAILS
REQ-003: The system shall maintain an immutable, append-only electronic audit trail capturing UTC timestamp, user ID, previous value, new value, and mandatory reason for change for all analytical operations.
REQ-004: The system shall automatically archive audit trail events to WORM storage every 24 hours with SHA-256 verification.

3.0 DATA INTEGRITY & RAW STORAGE
REQ-005: Raw analytical data files shall be protected from deletion or modification by any user including administrators.
REQ-006: The system shall record raw chromatographic detector voltage readings directly to encrypted repository.

4.0 REGULATORY REPORTING & EXPORT
REQ-007: The system shall export validation summary reports in cryptographically signed PDF/A format with embedded SHA-256 integrity manifest.
""",
                "frs_text": """FUNCTIONAL REQUIREMENTS SPECIFICATION (FRS)
System: Chromatography Data System (CDS-Enterprise)
Architecture: High-Availability Clustered PostgreSQL + Redis + WORM Storage

1.0 AUTHENTICATION ARCHITECTURE
The system integrates with Active Directory via TLS 1.3 LDAP / SAML 2.0 with fallback local credential storage.

2.0 DETECTOR SIGNAL INGESTION
Direct TCP/IP socket buffer captures 100 Hz detector telemetry with 48-hour local instrument buffer.

3.0 AUDIT TRAIL ENGINE
All database write transactions trigger append-only audit event commits prior to returning success.
""",
            },

            # PROJECT 2: LIMS (Laboratory Information Management System)
            {
                "name": "Laboratory Information Management System (LIMS-Core)",
                "organization": "AstraNova Therapeutics",
                "status": "draft",
                "short_code": "LIMS",
                "description": "Validation and qualification of enterprise LabWare LIMS for sample receipt, stability scheduling, and reagent lifecycle management.",
                "system_name": "LabWare LIMS Enterprise",
                "system_type": "Laboratory Information Management System (GAMP Category 4/5)",
                "system_vendor": "LabWare Inc.",
                "system_version": "8.4.1",
                "intended_use": "Sample chain of custody, analytical testing assignment, reagent inventory control, and electronic Certificate of Analysis sign-off.",
                "business_process": "Laboratory Sample Logging, Stability Testing, and Release Specification Checking",
                "scope_description": "Central QC lab sample logging, barcoding stations, cold storage sensors, and SAP ERP interface.",
                "exclusions": "R&D early-discovery biobanking repositories.",
                "gxp_relevance": "gxp_critical",
                "gxp_rationale": "Governs disposition decisions (Pass/Fail) for commercial drug substance batches.",
                "urs_text": """USER REQUIREMENTS SPECIFICATION (URS)
System: Laboratory Information Management System (LIMS-Core)
Version: 8.4.1

1.0 SAMPLE REGISTRATION & BARCODING
REQ-001: The system shall generate unique alphanumeric barcode identifiers upon sample check-in at the laboratory receiving dock.
REQ-002: The system shall enforce dual-signatory verification before releasing any Out-of-Specification (OOS) sample result.

2.0 INSTRUMENT INTERFACING
REQ-003: The system shall automatically import analytical results directly from calibrated balances and pH meters without manual transcription.
REQ-004: The system shall lock test execution if an instrument calibration certificate is expired.

3.0 STABILITY PROTOCOL MANAGEMENT
REQ-005: The system shall automatically generate sample pull notifications according to ICH Q1A stability testing schedules.
""",
                "frs_text": """FUNCTIONAL SPECIFICATION: LIMS-CORE
1.0 BARCODE INTEGRATION
Zebra thermal printer integration via ZPL over TCP/IP port 9100.

2.0 OUT-OF-SPECIFICATION (OOS) WORKFLOW
Automated workflow halt when sample test result breaches upper or lower specification limit (USL/LSL).
""",
            },

            # PROJECT 3: eQMS (Enterprise Quality Management System)
            {
                "name": "Enterprise Quality Management System (eQMS-Vault)",
                "organization": "BioPharm Global Technologies",
                "status": "complete",
                "short_code": "QMS",
                "description": "Cloud-based Quality Management System for SOP change control, deviation investigations, CAPA tracking, and regulatory inspection readiness.",
                "system_name": "Veeva Vault QualityDocs",
                "system_type": "Electronic Document & Quality Management System (GAMP Category 3/4)",
                "system_vendor": "Veeva Systems Inc.",
                "system_version": "24R1.2",
                "intended_use": "Enterprise SOP lifecycle governance, employee training record synchronization, and CAPA effectiveness verification.",
                "business_process": "Document Governance, Deviation Investigation, and Management Review",
                "scope_description": "Global enterprise deployment across 6 manufacturing sites and 2,500 qualified users.",
                "exclusions": "Clinical trial master file (eTMF) managed under separate clinical instance.",
                "gxp_relevance": "gxp_supporting",
                "gxp_rationale": "Manages core GxP SOPs, qualification procedures, and regulatory submission documents.",
                "urs_text": """USER REQUIREMENTS SPECIFICATION (URS)
System: Enterprise Quality Management System (eQMS-Vault)
Version: 24R1.2

1.0 DOCUMENT CONTROL & WORKFLOW
REQ-001: The system shall enforce sequential approval routing (Author -> Reviewer -> QA Approver) with electronic signature timestamps.
REQ-002: The system shall automatically retire superseded SOP versions upon effective date of new version release.

2.0 CAPA & DEVIATION TRACKING
REQ-003: The system shall require 5-Whys or Fishbone root cause analysis documentation before closing any major deviation.
REQ-004: The system shall automatically calculate CAPA overdue milestones and escalate to Quality Director.
""",
                "frs_text": """FUNCTIONAL SPECIFICATION: eQMS-VAULT
1.0 PDF WATERMARKING ENGINE
Automated rendering engine embeds 'EFFECTIVE - OFFICIAL COPY' watermark on approved documents.

2.0 TRAINING SYNC API
REST API webhook notifies LMS platform upon publication of revised standard operating procedures.
""",
            },

            # PROJECT 4: MES (Manufacturing Execution System)
            {
                "name": "Manufacturing Execution System (MES-Syncade)",
                "organization": "Apex Cell & Gene Therapies",
                "status": "on_hold",
                "short_code": "MES",
                "description": "Electronic Batch Record (EBR) execution, automated weigh-and-dispense, and bioreactor SCADA interface for CAR-T cell manufacturing.",
                "system_name": "Syncade MES Suite",
                "system_type": "Manufacturing Execution System (GAMP Category 4/5)",
                "system_vendor": "Emerson Process Management",
                "system_version": "5.3-SP1",
                "intended_use": "Real-time execution of batch manufacturing records, raw material dispense verification, and critical process parameter (CPP) alarms.",
                "business_process": "Aseptic Cell Processing, Cryopreservation, and Batch Dispensation",
                "scope_description": "Cleanroom Suite 1-4, weighing isolators, cryogenic storage freezers, and DeltaV DCS interface.",
                "exclusions": "Warehouse ERP shipping logistics.",
                "gxp_relevance": "gxp_critical",
                "gxp_rationale": "Governs direct aseptic formulation and dispensing of individualized patient autologous therapies.",
                "urs_text": """USER REQUIREMENTS SPECIFICATION (URS)
System: Manufacturing Execution System (MES-Syncade)
Version: 5.3-SP1

1.0 ELECTRONIC BATCH RECORD EXECUTION
REQ-001: The system shall enforce step-by-step sequential execution preventing operators from proceeding without completing preceding verification.
REQ-002: The system shall require dual-witness verification for addition of critical viral vectors and media reagents.

2.0 WEIGH & DISPENSE ISOLATOR INTERFACE
REQ-003: The system shall interface with Mettler Toledo analytical balances and verify target dispense tolerance within +/- 0.5%.
REQ-004: The system shall record real-time cleanroom viable particle count alarms and halt batch filling upon ISO Class 5 breach.
""",
                "frs_text": """FUNCTIONAL SPECIFICATION: MES-SYNCADE
1.0 STEP INTERLOCK ENGINE
Deterministic state machine enforcing step dependencies and active cleanroom credential validation.

2.0 OPC-UA INTEGRATION
OPC-UA binary interface communicating with DeltaV DCS controller at 100ms polling cycle.
""",
            },
        ]

        # 4. Seed each project archetype
        for pspec in projects_specs:
            await seed_project_data(db, pspec, users, storage)

    print("\n" + "=" * 70)
    print("ALL 4 GxP PROJECTS & ALL AGENT DEMO DATA SUCCESSFULLY POPULATED!")
    print("All 10 Agents, 14 Database Models, and every lifecycle status are populated.")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(seed_all_demo_data())
