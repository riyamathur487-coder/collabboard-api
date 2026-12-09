def test_create_project_adds_owner_membership(client, owner):
    r = client.post(
        "/api/v1/projects", json={"name": "Mobile App"}, headers=owner
    )
    assert r.status_code == 201
    project_id = r.json()["id"]
    members = client.get(f"/api/v1/projects/{project_id}/members", headers=owner).json()
    assert members[0]["role"] == "owner"
    assert members[0]["email"] == "owner@example.com"


def test_owner_can_add_member(client, owner, outsider, project):
    r = client.post(
        f"/api/v1/projects/{project['id']}/members",
        json={"email": "outsider@example.com"},
        headers=owner,
    )
    assert r.status_code == 200
    # clean up so the outsider stays an outsider for other tests
    members = r.json()
    outsider_id = [m for m in members if m["email"] == "outsider@example.com"][0]["user_id"]
    r = client.delete(
        f"/api/v1/projects/{project['id']}/members/{outsider_id}", headers=owner
    )
    assert r.status_code == 204


def test_member_cannot_add_member(client, member, project_with_member):
    r = client.post(
        f"/api/v1/projects/{project_with_member['id']}/members",
        json={"email": "outsider@example.com"},
        headers=member,
    )
    assert r.status_code == 403


def test_outsider_cannot_view_project(client, outsider, project):
    r = client.get(f"/api/v1/projects/{project['id']}", headers=outsider)
    assert r.status_code == 403


def test_member_cannot_delete_project(client, member, project_with_member):
    r = client.delete(f"/api/v1/projects/{project_with_member['id']}", headers=member)
    assert r.status_code == 403


def test_list_projects_only_shows_memberships(client, owner, member, outsider, project):
    owner_projects = client.get("/api/v1/projects", headers=owner).json()["items"]
    outsider_projects = client.get("/api/v1/projects", headers=outsider).json()["items"]
    assert len(owner_projects) >= 1
    assert all(p["id"] != project["id"] for p in outsider_projects)


def test_missing_project_404(client, owner):
    assert client.get("/api/v1/projects/999999", headers=owner).status_code == 404
