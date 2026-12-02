"""
Automated tests for Phase 2: Core CSV Lifecycle:
- Risks & FMEA scoring (TASK-P2-01)
- Test Protocols (TASK-P2-02)
- Test Executions & Evidence (TASK-P2-03)
- Real persisted Traceability Matrix & coverage calculations (TASK-P2-04)
- Deviations & CAPA workflow (TASK-P2-05)
- Real document exports (TASK-P2-06)
"""
import io
import uuid
import pytest


@pytest.mark.asyncio
async def test_fmea_risk_lifecycle(client, engineer_token, admin_token, test_project):
    """Test FMEA risk creation, deterministic RPN calculation, update, and acceptance."""
    # 1. Create Risk
    res = await client.post(
        f"/api/v1/projects/{test_project.id}/risks",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "failure_mode": "Unauthorized data modification in audit log",
            "cause": "Weak database access controls",
            "effect": "Data integrity loss, regulatory non-compliance",
            "pre_mitigation_scores": {"severity": 5, "occurrence": 4, "detectability": 3},  # RPN = 60 -> Critical
            "proposed_controls": "Enforce database role separation and read-only replica",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["risk_id"] == "RSK-001"
    assert data["calculated_pre_risk_level"] == "Critical"
    assert data["status"] == "draft"
    risk_id = data["id"]

    # 2. Update Risk with post-mitigation scores
    update_res = await client.patch(
        f"/api/v1/projects/{test_project.id}/risks/{risk_id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "post_mitigation_scores": {"severity": 2, "occurrence": 1, "detectability": 2},  # RPN = 4 -> Low
            "change_reason": "Controls verified in security assessment",
        },
    )
    assert update_res.status_code == 200
    assert update_res.json()["calculated_post_risk_level"] == "Low"
    assert update_res.json()["current_version"] == 2

    # 3. QA / Admin accepts risk (Four-Eyes Principle)
    accept_res = await client.post(
        f"/api/v1/projects/{test_project.id}/risks/{risk_id}/accept",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "accepted"


@pytest.mark.asyncio
async def test_test_protocol_design_and_approval(client, engineer_token, admin_token, test_project):
    """Test protocol authoring, steps definition, and four-eyes approval."""
    res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "title": "Verify Audit Trail Records User Login and Timestamp",
            "test_type": "operational_qualification",
            "objective": "Verify 21 CFR § 11.10(e) compliance for login events",
            "preconditions": "User accounts created, logging enabled",
            "steps": [
                {
                    "step_number": 1,
                    "action": "Authenticate with valid credentials",
                    "expected_result": "HTTP 200 and JWT token returned",
                    "evidence_required": True,
                },
                {
                    "step_number": 2,
                    "action": "Query GET /api/v1/audit",
                    "expected_result": "Audit event 'auth.login' present with UTC timestamp",
                    "evidence_required": True,
                },
            ],
            "evidence_requirements": "Screenshot of audit log response and server logs",
        },
    )
    assert res.status_code == 201
    tc_data = res.json()
    assert tc_data["test_id"] == "OQ-001"
    assert tc_data["status"] == "draft"
    tc_id = tc_data["id"]

    # Approve protocol
    app_res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases/{tc_id}/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_execution_and_evidence_management(client, engineer_token, admin_token, test_project):
    """Test controlled execution recording, step verification, and evidence upload."""
    # 1. Create and approve a test case
    tc_res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "title": "Electronic Signature Manifestation Test",
            "test_type": "operational_qualification",
            "steps": [{"step_number": 1, "action": "Sign record", "expected_result": "Manifestation displays name, time, meaning"}],
        },
    )
    tc_id = tc_res.json()["id"]
    await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases/{tc_id}/approve",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    # 2. Start Execution
    exec_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "test_case_id": tc_id,
            "execution_environment": "Qualification Environment Q-01",
            "system_version_tested": "v1.0.0-rc2",
        },
    )
    assert exec_res.status_code == 201
    exec_data = exec_res.json()
    assert exec_data["status"] == "in_progress"
    exec_id = exec_data["id"]

    # 3. Record Step Result
    step_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions/{exec_id}/steps",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "step_number": 1,
            "result": "pass",
            "actual_result": "Signature manifestation displayed John Doe, 2026-10-26T12:00:00Z, Approval",
        },
    )
    assert step_res.status_code == 200
    assert step_res.json()["result"] == "pass"

    # 4. Attach Evidence File
    sample_evidence = b"PNG-MOCK-BINARY-DATA-EVIDENCE-SCREENSHOT-12345"
    files = {"file": ("manifestation_screenshot.png", io.BytesIO(sample_evidence), "image/png")}
    ev_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions/{exec_id}/evidence",
        headers={"Authorization": f"Bearer {engineer_token}"},
        data={"step_number": "1", "description": "Screenshot of signature manifestation"},
        files=files,
    )
    assert ev_res.status_code == 200
    ev_data = ev_res.json()
    assert ev_data["original_filename"] == "manifestation_screenshot.png"
    assert len(ev_data["sha256_hash"]) == 64

    # 5. Complete Execution
    comp_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions/{exec_id}/complete?final_status=passed",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "passed"


@pytest.mark.asyncio
async def test_traceability_matrix_and_coverage(client, engineer_token, admin_token, test_project):
    """Test real persisted traceability matrix and deterministic coverage calculations (no fake rows)."""
    # 1. Create requirement
    req_res = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"statement": "The system shall maintain tamper-evident audit logs.", "category": "audit_trail"},
    )
    req_id = req_res.json()["id"]

    # 2. Create risk
    risk_res = await client.post(
        f"/api/v1/projects/{test_project.id}/risks",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"failure_mode": "Audit log loss", "pre_mitigation_scores": {"severity": 4, "occurrence": 3, "detectability": 2}},
    )
    risk_id = risk_res.json()["id"]

    # 3. Create and approve test case
    tc_res = await client.post(
        f"/api/v1/projects/{test_project.id}/test-cases",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"title": "Audit log retention test", "test_type": "operational_qualification"},
    )
    tc_id = tc_res.json()["id"]
    await client.post(f"/api/v1/projects/{test_project.id}/test-cases/{tc_id}/approve", headers={"Authorization": f"Bearer {admin_token}"})

    # 4. Link Requirement -> Risk and Risk -> Test Case
    await client.post(
        f"/api/v1/projects/{test_project.id}/traceability/links",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"link_type": "requirement_to_risk", "source_type": "requirement", "source_id": req_id, "target_type": "risk", "target_id": risk_id},
    )
    await client.post(
        f"/api/v1/projects/{test_project.id}/traceability/links",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"link_type": "risk_to_test_case", "source_type": "risk", "source_id": risk_id, "target_type": "test_case", "target_id": tc_id},
    )

    # 5. Query RTM before execution -> not fully covered
    rtm_res = await client.get(
        f"/api/v1/projects/{test_project.id}/traceability",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert rtm_res.status_code == 200
    rtm_data = rtm_res.json()
    assert rtm_data["total_requirements"] >= 1
    # Check that entries have real IDs and not synthetic strings
    first_entry = next(e for e in rtm_data["entries"] if e["requirement_id"] == req_id)
    assert len(first_entry["risks"]) == 1
    assert first_entry["risks"][0]["id"] == str(risk_id)
    assert len(first_entry["test_cases"]) == 1
    assert first_entry["test_cases"][0]["id"] == str(tc_id)
    assert first_entry["is_fully_covered"] is False

    # 6. Execute test case and pass it
    ex_res = await client.post(
        f"/api/v1/projects/{test_project.id}/executions",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"test_case_id": tc_id},
    )
    ex_id = ex_res.json()["id"]
    await client.post(
        f"/api/v1/projects/{test_project.id}/executions/{ex_id}/complete?final_status=passed",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )

    # 7. Query RTM after passing execution -> fully covered!
    rtm_res2 = await client.get(
        f"/api/v1/projects/{test_project.id}/traceability",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    rtm_data2 = rtm_res2.json()
    first_entry2 = next(e for e in rtm_data2["entries"] if e["requirement_id"] == req_id)
    assert first_entry2["is_fully_covered"] is True
    assert rtm_data2["covered_requirements"] >= 1


@pytest.mark.asyncio
async def test_deviation_and_capa_workflow(client, engineer_token, admin_token, test_project):
    """Test deviation logging, CAPA planning, and QA closure."""
    # 1. Report Deviation
    dev_res = await client.post(
        f"/api/v1/projects/{test_project.id}/deviations",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "title": "Audit log timestamp drifted by 15 seconds",
            "description": "Server NTP daemon was out of sync during execution of OQ-001",
            "impact_assessment": "Low: Event sequencing preserved, but timestamp accuracy requires NTP synchronization.",
            "root_cause": "NTP server connection timeout on container network",
        },
    )
    assert dev_res.status_code == 201
    dev_data = dev_res.json()
    assert dev_data["deviation_id"] == "DEV-001"
    assert dev_data["status"] == "open"
    dev_id = dev_data["id"]

    # 2. Add CAPA Action
    capa_res = await client.post(
        f"/api/v1/projects/{test_project.id}/deviations/{dev_id}/capa",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "action_type": "corrective",
            "description": "Configure secondary NTP server and automated drift alert",
        },
    )
    assert capa_res.status_code == 201
    assert capa_res.json()["action_type"] == "corrective"

    # 3. QA closes deviation
    close_res = await client.post(
        f"/api/v1/projects/{test_project.id}/deviations/{dev_id}/close?closure_notes=NTP+synchronized+and+drift+monitoring+enabled",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert close_res.status_code == 200
    assert close_res.json()["status"] == "closed"


@pytest.mark.asyncio
async def test_document_export_engine(client, engineer_token, test_project):
    """Test real document generation for DOCX, XLSX, and CSV exports (no fake browser alerts)."""
    # 1. Generate URS DOCX export
    exp_res = await client.post(
        f"/api/v1/projects/{test_project.id}/exports",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"export_type": "requirements_register", "format": "docx"},
    )
    assert exp_res.status_code == 201
    exp_data = exp_res.json()
    assert exp_data["status"] == "completed"
    assert exp_data["file_size_bytes"] > 0
    exp_id = exp_data["id"]

    # 2. Download the real generated DOCX file
    down_res = await client.get(
        f"/api/v1/projects/{test_project.id}/exports/{exp_id}/download",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert down_res.status_code == 200
    assert "application/vnd.openxmlformats" in down_res.headers["content-type"]
    assert len(down_res.content) == exp_data["file_size_bytes"]
    # Check that content starts with PK (standard zip signature for docx/xlsx)
    assert down_res.content[:2] == b"PK"

    # 3. Generate RTM XLSX export
    xlsx_res = await client.post(
        f"/api/v1/projects/{test_project.id}/exports",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={"export_type": "traceability_matrix", "format": "xlsx"},
    )
    assert xlsx_res.status_code == 201
    assert xlsx_res.json()["file_size_bytes"] > 0
