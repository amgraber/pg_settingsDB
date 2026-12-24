"""The tests run against a real server: set DATABASE_URL to a disposable one."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def login(client):
    def headers(username: str) -> dict:
        r = client.post("/api/v1/auth/login", json={"username": username, "password": username})
        assert r.status_code == 200
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return headers
