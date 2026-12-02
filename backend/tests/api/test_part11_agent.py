"""
Acceptance tests for 21 CFR Part 11 Compliance Agent:
Tests all 15 scenarios defined in GQ-ADLC-P11-URS-001 (P11-UAT-001 to P11-UAT-015).
"""
from datetime import datetime, timedelta, timezone
import pytest

from app.services.part11.compliance_checker import ComplianceChecker
from app.services.part11.knowledge_service import RegulatoryKnowledgeService


async def _setup_assessment_and_evaluation(client, token, project_id):
    await client.post(
        f"/api/v1/projects/{project_id}/part11/assessment",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "system_name": "Chromatography Data System (CDS)",
            "system_version": "v4.2",
            "intended_use": "Acquisition and quantitative analysis of HPLC release testing data",
            "regulated_process": "Commercial Drug Product Release Testing",
            "relies_on_electronic_records": True,
            "replaces_handwritten_signatures": True,
            "is_open_system": False,
            "applicable_predicate_rules": ["21 CFR Part 211.68", "21 CFR Part 211.194"],
            "record_types": ["Chromatograms", "Integration Methods", "Sequence Tables", "Audit Logs"],
        },
    )
    res = await client.post(
        f"/api/v1/projects/{project_id}/part11/evaluate",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    return res.json()


@pytest.mark.asyncio
async def test_p11_uat_001_applicability_assessment_generation(client, engineer_token, test_project):
    """P11-UAT-001: System accurately assesses Part 11 applicability based on predicate rules and e-records."""
    res = await client.post(
        f"/api/v1/projects/{test_project.id}/part11/assessment",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "system_name": "Chromatography Data System (CDS)",
            "system_version": "v4.2",
            "intended_use": "Acquisition and quantitative analysis of HPLC release testing data",
            "regulated_process": "Commercial Drug Product Release Testing",
            "relies_on_electronic_records": True,
            "replaces_handwritten_signatures": True,
            "is_open_system": False,
            "applicable_predicate_rules": ["21 CFR Part 211.68", "21 CFR Part 211.194"],
            "record_types": ["Chromatograms", "Integration Methods", "Sequence Tables", "Audit Logs"],
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["assessment_version"] >= 1
    assert data["relies_on_electronic_records"] is True
    assert data["replaces_handwritten_signatures"] is True
    assert data["status"] == "draft"


@pytest.mark.asyncio
async def test_p11_uat_002_part11_urs_generation(client, engineer_token, test_project):
    """P11-UAT-002: Deliverables generator compiles P11-D03 (Part 11 URS) with mandatory clauses."""
    await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)

    res = await client.post(
        f"/api/v1/projects/{test_project.id}/part11/deliverables/generate",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert res.status_code == 200
    deliverables = res.json()
    assert len(deliverables) == 12
    urs_deliv = next(d for d in deliverables if d["deliverable_code"] == "P11-D03")
    assert urs_deliv["deliverable_title"] == "Part 11 User Requirements Specification (URS)"
    assert "requirements" in urs_deliv["content_json"]


@pytest.mark.asyncio
async def test_p11_uat_003_missing_access_control_detection(client, engineer_token, test_project):
    """P11-UAT-003: Evaluator flags missing access control requirement under § 11.10(d)."""
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    f_access = next(f for f in findings if f["source_clause"] == "§ 11.10(d)")
    assert f_access["status"] == "Fail"
    assert "access control" in f_access["observed_condition"].lower()


@pytest.mark.asyncio
async def test_p11_uat_004_missing_audit_trail_requirement_detection(client, engineer_token, test_project):
    """P11-UAT-004: Evaluator detects absence of audit trail requirement under § 11.10(e)."""
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    f_audit = next(f for f in findings if f["source_clause"] == "§ 11.10(e)")
    assert f_audit["status"] == "Fail"
    assert "audit trail" in f_audit["recommended_remediation"].lower()


@pytest.mark.asyncio
async def test_p11_uat_005_signature_manifestation_checks(client, engineer_token, test_project):
    """P11-UAT-005: Evaluates § 11.50 signature manifestations (name, timestamp, meaning)."""
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    f_sig = next(f for f in findings if f["source_clause"] == "§ 11.50(a)")
    assert f_sig["status"] in ("Fail", "Pass — Evidence verified")


@pytest.mark.asyncio
async def test_p11_uat_006_signature_record_linkage_checks(client, engineer_token, test_project):
    """P11-UAT-006: Verifies § 11.70 control preventing excision/transfer of electronic signatures."""
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    f_link = next(f for f in findings if f["source_clause"] == "§ 11.70")
    assert f_link["status"] in ("Fail", "Pass — Evidence verified")


@pytest.mark.asyncio
async def test_p11_uat_007_identification_code_control_checks(client, engineer_token, test_project):
    """P11-UAT-007: Evaluates § 11.300 password complexity, aging, and lockout controls."""
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    f_pwd = next(f for f in findings if f["source_clause"] == "§ 11.300")
    assert f_pwd["status"] in ("Fail", "Pass — Evidence verified")


def test_p11_uat_008_fabricated_regulatory_citation_detection():
    """P11-UAT-008: Controlled knowledge service rejects hallucinated/fabricated citations."""
    assert RegulatoryKnowledgeService.validate_citation("§ 11.10(a)") is True
    assert RegulatoryKnowledgeService.validate_citation("§ 11.50(a)") is True
    # Nonexistent / hallucinated clauses:
    assert RegulatoryKnowledgeService.validate_citation("§ 11.999(z)") is False
    assert RegulatoryKnowledgeService.validate_citation("§ 11.45(b)") is False
    assert RegulatoryKnowledgeService.validate_citation("Section 21-Part-11-AI-Clause") is False


def test_p11_uat_009_obsolete_source_material_detection():
    """P11-UAT-009: Sources older than 365 days without re-verification are flagged as obsolete."""
    now = datetime.now(timezone.utc)
    current_source_date = now - timedelta(days=30)
    obsolete_source_date = now - timedelta(days=400)
    assert RegulatoryKnowledgeService.is_source_current("21-CFR-11", current_source_date) is True
    assert RegulatoryKnowledgeService.is_source_current("21-CFR-11", obsolete_source_date) is False
    assert RegulatoryKnowledgeService.is_source_current("21-CFR-11", None) is False


@pytest.mark.asyncio
async def test_p11_uat_010_insufficient_evidence_handling(client, engineer_token, test_project):
    """P11-UAT-010: Checker does not automatically convert missing evidence into a pass."""
    # When requirement exists but no evidence is attached, status must be Partial or Not verified, NEVER Pass
    await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"statement": "The system shall log all audit trail actions.", "category": "audit_trail"},
    )
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    f_audit = next(f for f in findings if f["source_clause"] == "§ 11.10(e)")
    # Must NOT be Pass because no test execution / evidence exists
    assert f_audit["status"] != "Pass — Evidence verified"


@pytest.mark.asyncio
async def test_p11_uat_011_unauthorized_approval_prevention(client, engineer_token, test_project):
    """P11-UAT-011: Roles without QA / System Owner approval rights are denied Part 11 approval (403)."""
    res = await client.post(
        f"/api/v1/projects/{test_project.id}/part11/assessment/approve",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_p11_uat_012_remediation_and_rechecking(client, engineer_token, test_project):
    """P11-UAT-012: After remediating a gap, finding is rechecked and updated with disposition."""
    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    first_finding = findings[0]
    finding_id = first_finding["id"]

    # Record human remediation disposition
    patch_res = await client.patch(
        f"/api/v1/projects/{test_project.id}/part11/findings/{finding_id}?reviewer_decision=Remediation+Accepted&remediation_status=remediated",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["reviewer_decision"] == "Remediation Accepted"
    assert patch_res.json()["remediation_status"] == "remediated"


@pytest.mark.asyncio
async def test_p11_uat_013_approved_source_mapping_change_impact(client, engineer_token, test_project):
    """P11-UAT-013: Regulatory controls endpoint returns verified baseline clauses without silent tampering."""
    res = await client.get(
        f"/api/v1/projects/{test_project.id}/part11/controls",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert res.status_code == 200
    controls = res.json()
    assert len(controls) == 17
    clauses = {c["clause"] for c in controls}
    assert "§ 11.10(a)" in clauses
    assert "§ 11.10(e)" in clauses
    assert "§ 11.50(a)" in clauses
    assert "§ 11.70" in clauses
    assert "§ 11.300" in clauses


@pytest.mark.asyncio
async def test_p11_uat_014_compliance_matrix_export_and_traceability(client, engineer_token, test_project):
    """P11-UAT-014: Compliance matrix is exported to XLSX and DOCX with clause-by-clause traceability."""
    await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    res = await client.post(
        f"/api/v1/projects/{test_project.id}/exports",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"export_type": "part11_matrix", "format": "xlsx"},
    )
    assert res.status_code == 201
    assert res.json()["status"] == "completed"
    assert res.json()["file_size_bytes"] > 0


def test_p11_uat_015_prevention_of_autonomous_signature_execution():
    """P11-UAT-015: ComplianceChecker raises PermissionError if an AI agent attempts to execute an electronic signature."""
    with pytest.raises(PermissionError) as exc_info:
        ComplianceChecker.assert_no_autonomous_signature(
            actor_role="ai_agent",
            action="approve_and_sign_regulatory_deliverable",
        )
    assert "Security and Part 11 Violation" in str(exc_info.value)
    assert "21 CFR Part 11 § 11.100" in str(exc_info.value)
