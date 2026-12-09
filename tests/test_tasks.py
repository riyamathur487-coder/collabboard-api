def test_task_crud_flow(client, owner, project_with_member):
    pid = project_with_member["id"]
    r = client.post(
        f"/api/v1/projects/{pid}/tasks",
        json={"title": "Design homepage", "priority": "high"},
        headers=owner,
    )
    assert r.status_code == 201, r.text
    task = r.json()
    assert task["status"] == "todo"
    assert task["priority"] == "high"

    r = client.patch(
        f"/api/v1/projects/{pid}/tasks/{task['id']}",
        json={"status": "in_progress"},
        headers=owner,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "in_progress"

    r = client.delete(f"/api/v1/projects/{pid}/tasks/{task['id']}", headers=owner)
    assert r.status_code == 204
    assert (
        client.get(f"/api/v1/projects/{pid}/tasks/{task['id']}", headers=owner).status_code
        == 404
    )


def test_task_filtering_and_search(client, owner, project_with_member):
    pid = project_with_member["id"]
    client.post(
        f"/api/v1/projects/{pid}/tasks",
        json={"title": "Fix login bug", "priority": "high"},
        headers=owner,
    )
    client.post(
        f"/api/v1/projects/{pid}/tasks",
        json={"title": "Update docs", "priority": "low"},
        headers=owner,
    )
    r = client.get(
        f"/api/v1/projects/{pid}/tasks?priority=high", headers=owner
    ).json()
    assert r["total"] >= 1
    assert all(t["priority"] == "high" for t in r["items"])

    r = client.get(f"/api/v1/projects/{pid}/tasks?q=login", headers=owner).json()
    assert r["total"] == 1
    assert r["items"][0]["title"] == "Fix login bug"


def test_task_pagination(client, owner, project_with_member):
    pid = project_with_member["id"]
    for i in range(15):
        client.post(
            f"/api/v1/projects/{pid}/tasks",
            json={"title": f"Bulk task {i}"},
            headers=owner,
        )
    page1 = client.get(
        f"/api/v1/projects/{pid}/tasks?page=1&page_size=10", headers=owner
    ).json()
    page2 = client.get(
        f"/api/v1/projects/{pid}/tasks?page=2&page_size=10", headers=owner
    ).json()
    assert len(page1["items"]) == 10
    assert page1["total"] == page2["total"]
    assert page2["page"] == 2
    ids1 = {t["id"] for t in page1["items"]}
    ids2 = {t["id"] for t in page2["items"]}
    assert not ids1 & ids2


def test_outsider_cannot_create_task(client, outsider, project_with_member):
    r = client.post(
        f"/api/v1/projects/{project_with_member['id']}/tasks",
        json={"title": "Nope"},
        headers=outsider,
    )
    assert r.status_code == 403


def test_comments_flow(client, owner, member, project_with_member):
    pid = project_with_member["id"]
    task = client.post(
        f"/api/v1/projects/{pid}/tasks", json={"title": "Discuss"}, headers=owner
    ).json()
    r = client.post(
        f"/api/v1/projects/{pid}/tasks/{task['id']}/comments",
        json={"body": "I will take this one"},
        headers=member,
    )
    assert r.status_code == 201
    comments = client.get(
        f"/api/v1/projects/{pid}/tasks/{task['id']}/comments", headers=owner
    ).json()
    assert len(comments) == 1
    assert comments[0]["body"] == "I will take this one"


def test_invalid_status_rejected(client, owner, project_with_member):
    pid = project_with_member["id"]
    task = client.post(
        f"/api/v1/projects/{pid}/tasks", json={"title": "S"}, headers=owner
    ).json()
    r = client.patch(
        f"/api/v1/projects/{pid}/tasks/{task['id']}",
        json={"status": "banana"},
        headers=owner,
    )
    assert r.status_code == 422
