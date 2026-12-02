"""
API tests for Phase 1 critical security controls:
- TASK-P0-02: Cross-project and cross-tenant isolation on /jobs and /audit
- TASK-P0-03: Project mutation authorization enforcement
"""
import uuid
import pytest


@pytest.mark.asyncio
async def test_jobs_endpoint_requires_project_id_for_non_admin(client, engineer_token):
    """Non-admin calling GET /jobs without project_id receives 400 Bad Request."""
    response = await client.get(
        "/api/v1/jobs",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert response.status_code == 400
    assert "project_id query parameter is required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_jobs_endpoint_denies_non_member(client, engineer_token):
    """Non-admin querying jobs for an unassigned project receives 403 Forbidden."""
    random_project_id = uuid.uuid4()
    response = await client.get(
        f"/api/v1/jobs?project_id={random_project_id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_jobs_endpoint_permits_member(client, engineer_token, test_project):
    """Project member can list jobs for their own project."""
    response = await client.get(
        f"/api/v1/jobs?project_id={test_project.id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_audit_endpoint_requires_project_id_for_non_admin(client, engineer_token):
    """Non-admin calling GET /audit without project_id receives 400 Bad Request."""
    response = await client.get(
        "/api/v1/audit",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert response.status_code == 400
    assert "project_id query parameter is required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_audit_endpoint_denies_non_member(client, engineer_token):
    """Non-admin querying audit for an unassigned project receives 403 Forbidden."""
    random_project_id = uuid.uuid4()
    response = await client.get(
        f"/api/v1/audit?project_id={random_project_id}",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_audit_endpoint_permits_admin_cross_project(client, admin_token):
    """Administrator can query audit events across all projects without project_id."""
    response = await client.get(
        "/api/v1/audit",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_project_mutation_forbidden_for_auditor(client, auditor_token, test_project):
    """Auditor role cannot modify project settings (TASK-P0-03)."""
    response = await client.patch(
        f"/api/v1/projects/{test_project.id}",
        headers={"Authorization": f"Bearer {auditor_token}"},
        json={"name": "Hacked Project Name"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_project_mutation_allowed_for_admin(client, admin_token, test_project):
    """Administrator can modify project settings."""
    response = await client.patch(
        f"/api/v1/projects/{test_project.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Updated Validation Project"},
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Validation Project"
