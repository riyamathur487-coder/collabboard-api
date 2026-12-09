import os
import sys

os.environ["DATABASE_URL"] = "sqlite:///./test_collabboard.db"
os.environ["JWT_SECRET"] = "test-secret"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture(scope="session")
def owner(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "name": "Owner", "password": "password123"},
    )
    assert r.status_code == 201, r.text
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "password123"},
    )
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def member(client, owner):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "member@example.com", "name": "Member", "password": "password123"},
    )
    assert r.status_code == 201, r.text
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "member@example.com", "password": "password123"},
    )
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def outsider(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "outsider@example.com", "name": "Out", "password": "password123"},
    )
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "outsider@example.com", "password": "password123"},
    )
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def project(client, owner):
    r = client.post(
        "/api/v1/projects",
        json={"name": "Website Redesign", "description": "Q1 project"},
        headers=owner,
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture(scope="session")
def project_with_member(client, owner, project):
    r = client.post(
        f"/api/v1/projects/{project['id']}/members",
        json={"email": "member@example.com"},
        headers=owner,
    )
    assert r.status_code == 200, r.text
    return project
