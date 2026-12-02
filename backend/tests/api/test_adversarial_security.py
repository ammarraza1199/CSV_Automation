"""
Adversarial Security and Segregation of Duties Regression Tests.
Verifies IDOR / Cross-Project Resource Isolation, Segregation of Duties,
Controlled Re-approval Invalidation, and Role-Based Mutability Restrictions.
"""
import uuid
import pytest
import pytest_asyncio
from app.models.project import Project, ProjectMembership
from app.models.requirement import Requirement
from app.models.risk import Risk
from app.models.test_case import TestCase as TestCaseModel
from app.models.deviation import Deviation
from app.models.part11 import Part11Assessment


@pytest_asyncio.fixture
async def second_project(db, admin_user):
    """Creates a distinct secondary project for cross-project isolation tests."""
    proj = Project(
        name="Project Beta Regulated System",
        organization="Beta Diagnostics Ltd",
        gxp_relevance="gxp_critical",
        description="Isolated project owned by another team",
        created_by_id=admin_user.id,
    )
    db.add(proj)
    await db.commit()
    await db.refresh(proj)
    return proj


@pytest.mark.asyncio
async def test_adversarial_idor_cross_project_risk_access_denied(
    client, engineer_token, test_project, second_project, db
):
    """Adversarial Test: User in Project A attempts to access or mutate a risk in Project B via Project A URL."""
    # Seed a risk strictly in second_project
    risk_b = Risk(
        project_id=second_project.id,
        risk_id="RSK-999",
        current_version=1,
        status="draft",
        failure_mode="Confidential failure mode in Project B",
        pre_mitigation_scores={"severity": 4, "occurrence": 4, "detectability": 4},
        calculated_pre_risk_level="HIGH (RPN: 64)",
    )
    db.add(risk_b)
    await db.commit()
    await db.refresh(risk_b)

    # Attempt to read Project B's risk using Project A's URL endpoint
    res_get = await client.get(
        f"/api/v1/projects/{test_project.id}/risks/{risk_b.id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert res_get.status_code == 404

    # Attempt to update Project B's risk using Project A's URL endpoint
    res_patch = await client.patch(
        f"/api/v1/projects/{test_project.id}/risks/{risk_b.id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"failure_mode": "Maliciously modified failure mode"},
    )
    assert res_patch.status_code == 404


@pytest.mark.asyncio
async def test_adversarial_idor_cross_project_execution_denied(
    client, engineer_token, test_project, second_project, db
):
    """Adversarial Test: User in Project A attempts to create an execution for a test case belonging to Project B."""
    tc_b = TestCaseModel(
        project_id=second_project.id,
        test_id="OQ-999",
        current_version=1,
        status="approved",
        test_type="oq",
        title="Project B Proprietary Protocol",
        steps=[{"step_num": 1, "action": "Verify B", "expected_result": "Success"}],
    )
    db.add(tc_b)
    await db.commit()
    await db.refresh(tc_b)

    # Attempt to launch an execution for tc_b inside Project A
    res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"test_case_id": str(tc_b.id), "execution_environment": "Staging"},
    )
    assert res.status_code == 404
    assert "Test case not found in this project" in res.json()["detail"]


@pytest.mark.asyncio
async def test_adversarial_reapproval_required_when_accepted_requirement_modified(
    client, engineer_token, admin_token, test_project
):
    """Adversarial Test: Modifying an accepted requirement must reset status to draft."""
    # 1. Author requirement
    create_res = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"statement": "Baseline accepted requirement.", "category": "functional"},
    )
    req_id = create_res.json()["id"]

    # 2. QA accepts requirement
    accept_res = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}/accept",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"review_notes": "QA approved initial version"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"

    # 3. Engineer updates the requirement statement
    patch_res = await client.patch(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"statement": "Altered requirement statement requiring re-review."},
    )
    assert patch_res.status_code == 200
    data = patch_res.json()
    assert data["status"] == "draft"  # Must revert to draft!


@pytest.mark.asyncio
async def test_adversarial_reapproval_required_when_accepted_risk_modified(
    client, engineer_token, admin_token, test_project
):
    """Adversarial Test: Modifying an accepted FMEA risk must reset status to draft."""
    # 1. Create risk
    risk_res = await client.post(
        f"/api/v1/projects/{test_project.id}/risks",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"failure_mode": "Initial failure mode", "calculated_pre_risk_level": "LOW (RPN: 12)"},
    )
    risk_id = risk_res.json()["id"]

    # 2. Accept risk
    accept_res = await client.post(
        f"/api/v1/projects/{test_project.id}/risks/{risk_id}/accept",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"review_notes": "QA approved"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"

    # 3. Update risk failure mode
    patch_res = await client.patch(
        f"/api/v1/projects/{test_project.id}/risks/{risk_id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"failure_mode": "Modified failure mode"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "draft"  # Must revert to draft!


@pytest.mark.asyncio
async def test_adversarial_reapproval_required_when_approved_test_protocol_modified(
    client, engineer_token, admin_token, test_project
):
    """Adversarial Test: Modifying an approved test protocol must reset status to draft."""
    # 1. Create test protocol
    tc_res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "title": "Protocol to be modified",
            "test_type": "oq",
            "steps": [{"step_num": 1, "action": "Verify", "expected_result": "OK"}],
        },
    )
    tc_id = tc_res.json()["id"]

    # 2. Approve protocol
    app_res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases/{tc_id}/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"review_notes": "QA protocol sign-off"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    # 3. Update protocol
    patch_res = await client.patch(
        f"/api/v1/projects/{test_project.id}/test-cases/{tc_id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"title": "Altered protocol title"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "draft"  # Must revert to draft!


@pytest.mark.asyncio
async def test_adversarial_four_eyes_part11_assessment_self_approval_denied(
    client, admin_token, test_project
):
    """Adversarial Test: Administrator who authored Part 11 assessment cannot approve their own assessment."""
    # Admin creates assessment
    await client.post(
        f"/api/v1/projects/{test_project.id}/part11/assessment",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "system_name": "Test System",
            "system_version": "v1.0",
            "intended_use": "Validation Testing",
            "relies_on_electronic_records": True,
            "replaces_handwritten_signatures": True,
            "is_open_system": False,
        },
    )

    # Admin attempts to approve their own assessment
    approve_res = await client.post(
        f"/api/v1/projects/{test_project.id}/part11/assessment/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert approve_res.status_code == 400
    assert "Segregation of duties violation" in approve_res.json()["detail"]


@pytest.mark.asyncio
async def test_adversarial_four_eyes_deviation_reporter_cannot_close(
    client, admin_token, test_project
):
    """Adversarial Test: Administrator who logged a deviation cannot close it themselves."""
    # Admin logs a deviation
    dev_res = await client.post(
        f"/api/v1/projects/{test_project.id}/deviations",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"title": "Deviation logged by Admin", "description": "Testing closure"},
    )
    dev_id = dev_res.json()["id"]

    # Admin attempts to close the deviation they reported
    close_res = await client.post(
        f"/api/v1/projects/{test_project.id}/deviations/{dev_id}/close",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"closure_notes": "Admin self-closing"},
    )
    assert close_res.status_code == 400
    assert "Segregation of duties violation" in close_res.json()["detail"]


@pytest.mark.asyncio
async def test_adversarial_auditor_cannot_mutate_trace_links(
    client, auditor_token, auditor_user, test_project, db
):
    """Adversarial Test: Read-only auditor role receives 403 on trace link creation and deletion."""
    # Add auditor as an active member of test_project with role 'auditor'
    membership = ProjectMembership(
        project_id=test_project.id,
        user_id=auditor_user.id,
        project_role="auditor",
        is_active=True,
    )
    db.add(membership)
    await db.commit()

    post_res = await client.post(
        f"/api/v1/projects/{test_project.id}/traceability/links",
        headers={"Authorization": f"Bearer {auditor_token}"},
        json={
            "link_type": "requirement_to_risk",
            "source_type": "requirement",
            "source_id": str(uuid.uuid4()),
            "target_type": "risk",
            "target_id": str(uuid.uuid4()),
        },
    )
    assert post_res.status_code == 403
    assert "cannot create traceability links" in post_res.json()["detail"]

    del_res = await client.delete(
        f"/api/v1/projects/{test_project.id}/traceability/links/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {auditor_token}"},
    )
    assert del_res.status_code == 403
    assert "cannot delete traceability links" in del_res.json()["detail"]


@pytest.mark.asyncio
async def test_adversarial_cannot_upload_evidence_to_completed_execution(
    client, engineer_token, admin_token, test_project
):
    """Adversarial Test: Evidence cannot be uploaded to a completed test execution record."""
    # 1. Create protocol & approve
    tc_res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"title": "Evidence protocol", "test_type": "oq"},
    )
    tc_id = tc_res.json()["id"]
    await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases/{tc_id}/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    # 2. Launch & complete execution
    exec_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"test_case_id": tc_id},
    )
    exec_id = exec_res.json()["id"]

    await client.post(
        f"/api/v1/projects/{test_project.id}/executions/{exec_id}/complete?final_status=passed",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )

    # 3. Attempt to attach evidence post-completion
    ev_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions/{exec_id}/evidence",
        headers={"Authorization": f"Bearer {engineer_token}"},
        files={"file": ("tampered_evidence.png", b"fake evidence", "image/png")},
    )
    assert ev_res.status_code == 400
    assert "Cannot attach evidence to completed test execution" in ev_res.json()["detail"]


@pytest.mark.asyncio
async def test_adversarial_auditor_cannot_update_compliance_findings(
    client, auditor_token, auditor_user, engineer_token, test_project, db
):
    """Adversarial Test: Read-only auditor role receives 403 when attempting to update compliance findings."""
    from tests.api.test_part11_agent import _setup_assessment_and_evaluation

    # Add auditor as an active member of test_project
    membership = ProjectMembership(
        project_id=test_project.id,
        user_id=auditor_user.id,
        project_role="auditor",
        is_active=True,
    )
    db.add(membership)
    await db.commit()

    findings = await _setup_assessment_and_evaluation(client, engineer_token, test_project.id)
    finding_id = findings[0]["id"]

    res = await client.patch(
        f"/api/v1/projects/{test_project.id}/part11/findings/{finding_id}?reviewer_decision=Unauthorized+Auditor+Decision&remediation_status=remediated",
        headers={"Authorization": f"Bearer {auditor_token}"},
    )
    assert res.status_code == 403
    assert "Auditor role has read-only access" in res.json()["detail"]
