def test_register_and_login(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "name": "Alice", "password": "password123"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert "password" not in body
    assert "hashed_password" not in body

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "password123"},
    )
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


def test_duplicate_email_rejected(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "name": "Alice2", "password": "password123"},
    )
    assert r.status_code == 409


def test_wrong_password_rejected(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    assert r.status_code == 401


def test_short_password_rejected(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "name": "Bob", "password": "short"},
    )
    assert r.status_code == 422


def test_unauthenticated_request_rejected(client):
    assert client.get("/api/v1/projects").status_code == 401
