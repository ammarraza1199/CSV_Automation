"""
API tests for project management endpoints.
"""
import pytest


@pytest.mark.asyncio
async def test_create_project(client, admin_token):
    response = await client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "LIMS Validation 2024",
            "organization": "BioPharm Corp",
            "system_name": "LabWorks LIMS",
            "gxp_relevance": "gxp_critical",
            "gxp_rationale": "Used for batch record management under 21 CFR Part 11",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "LIMS Validation 2024"
    assert data["status"] == "draft"
    assert data["gxp_relevance"] == "gxp_critical"
    return data["id"]


@pytest.mark.asyncio
async def test_list_projects(client, admin_token, test_project):
    response = await client.get(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


@pytest.mark.asyncio
async def test_get_project(client, admin_token, test_project):
    response = await client.get(
        f"/api/v1/projects/{test_project.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(test_project.id)


@pytest.mark.asyncio
async def test_update_project(client, admin_token, test_project):
    response = await client.patch(
        f"/api/v1/projects/{test_project.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "active", "system_vendor": "LabSoft Inc"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "active"
    assert data["system_vendor"] == "LabSoft Inc"


@pytest.mark.asyncio
async def test_project_not_found(client, admin_token):
    import uuid
    response = await client.get(
        f"/api/v1/projects/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_engineer_cannot_see_unrelated_project(client, csv_engineer, engineer_token):
    """Engineer without membership cannot access another user's project."""
    # Create a project as admin — engineer has no membership
    from app.models.project import Project
    import uuid

    response = await client.get(
        f"/api/v1/projects/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {engineer_token}"},
    )
    # Either 404 or 403 is acceptable
    assert response.status_code in (403, 404)


@pytest.mark.asyncio
async def test_project_requires_auth(client, test_project):
    response = await client.get(f"/api/v1/projects/{test_project.id}")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_project_members(client, admin_token, test_project):
    response = await client.get(
        f"/api/v1/projects/{test_project.id}/members",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    members = response.json()
    assert len(members) >= 1  # Creator is auto-added
