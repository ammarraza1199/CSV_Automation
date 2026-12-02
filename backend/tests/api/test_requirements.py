"""
API tests for requirements endpoints including workflow and authorization.
"""
import pytest


@pytest.mark.asyncio
async def test_list_requirements_empty(client, admin_token, test_project):
    response = await client.get(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_create_requirement(client, admin_token, test_project):
    response = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "statement": "The system shall require user authentication before accessing any data.",
            "category": "security",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["req_id"] == "REQ-001"
    assert data["status"] == "draft"
    assert data["is_ai_generated"] is False
    return data["id"]


@pytest.mark.asyncio
async def test_accept_requirement(client, engineer_token, admin_token, test_project):
    # Engineer creates requirement
    create_resp = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "statement": "The system shall log all user actions to an audit trail.",
            "category": "audit_trail",
        },
    )
    assert create_resp.status_code == 201
    req_id = create_resp.json()["id"]

    # Independent admin/QA accepts it (Four-Eyes Principle)
    response = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}/accept",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "accepted"
    assert data["current_version"] == 2


@pytest.mark.asyncio
async def test_reject_requirement(client, engineer_token, admin_token, test_project):
    create_resp = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "statement": "The system shall be fast.",
            "category": "performance",
        },
    )
    assert create_resp.status_code == 201
    req_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}/reject",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


@pytest.mark.asyncio
async def test_self_approval_prevented_four_eyes(client, admin_token, test_project):
    """The author of a requirement cannot approve their own requirement."""
    create_resp = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "statement": "Self approval test requirement.",
            "category": "security",
        },
    )
    assert create_resp.status_code == 201
    req_id = create_resp.json()["id"]

    # Same user (author) tries to accept -> must be rejected
    response = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}/accept",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 400
    assert "Segregation-of-duties violation" in response.json()["detail"]


@pytest.mark.asyncio
async def test_unauthorized_role_cannot_approve(client, engineer_token, test_project):
    """A role without approval rights (e.g. csv_engineer) cannot accept requirements."""
    create_resp = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {engineer_token}"},
        json={
            "statement": "Role check requirement.",
            "category": "functional",
        },
    )
    assert create_resp.status_code == 201
    req_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}/accept",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_auditor_cannot_create_requirement(client, auditor_token, test_project):
    """Auditors must not be able to modify requirements."""
    response = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {auditor_token}"},
        json={
            "statement": "Unauthorized requirement attempt.",
            "category": "functional",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_requirement_versions(client, admin_token, test_project):
    create_resp = await client.post(
        f"/api/v1/projects/{test_project.id}/requirements",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "statement": "The system shall provide data export functionality.",
            "category": "functional",
        },
    )
    req_id = create_resp.json()["id"]

    # Update it
    await client.patch(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"statement": "The system shall provide CSV and XLSX data export.", "change_reason": "Added format specifics"},
    )

    # Check versions
    versions_resp = await client.get(
        f"/api/v1/projects/{test_project.id}/requirements/{req_id}/versions",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert versions_resp.status_code == 200
    versions = versions_resp.json()
    assert len(versions) >= 2


@pytest.mark.asyncio
async def test_requirement_not_found(client, admin_token, test_project):
    import uuid
    response = await client.get(
        f"/api/v1/projects/{test_project.id}/requirements/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 404
