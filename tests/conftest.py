"""pytest fixtures for NirapodNet (Phase 4 — Measurement).

Run from the repository root:

    pip install -r requirements.txt -r requirements-test.txt
    python -m pytest tests/ -q

The database URL and the admin bootstrap are set before the app
is imported, exactly like the run_*_checks.py suites: every
pytest session gets one temporary SQLite database, so the tests
never touch a real nirapodnet.db. Each test creates its own
users with unique usernames, so tests stay independent of each
other.
"""

import os
import sys
import tempfile
import uuid

_tmpdir = tempfile.mkdtemp(prefix="nirapodnet-pytest-")
os.environ["NIRAPODNET_DB"] = "sqlite:///" + os.path.join(_tmpdir, "test.db")
os.environ["NIRAPODNET_ADMIN_USERNAME"] = "bossadmin"
os.environ["NIRAPODNET_ADMIN_PASSWORD"] = "adminpass123"
# The register rate limit is per-IP and TestClient always uses one
# IP; raise it so the suite never trips on its own registrations.
os.environ["NIRAPODNET_REGISTER_RATE_LIMIT"] = "10000"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def _unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _login(client, username, password="password123"):
    r = client.post(
        "/api/login", json={"username": username, "password": password}
    )
    assert r.status_code == 200, r.text
    return r.json()["token"]


def _register(client, username, password="password123"):
    r = client.post(
        "/api/register", json={"username": username, "password": password}
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def client():
    """One TestClient for the whole session (one temp database)."""
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(scope="session")
def admin(client):
    token = _login(client, "bossadmin", "adminpass123")
    return {"username": "bossadmin", "token": token}


@pytest.fixture
def user(client):
    """A fresh plain user: username, password, id, token."""
    username = _unique("user")
    uid = _register(client, username)
    return {
        "username": username,
        "password": "password123",
        "id": uid,
        "token": _login(client, username),
    }


@pytest.fixture
def operator(client, admin):
    """A fresh operator (the admin promotes a new user)."""
    username = _unique("operator")
    uid = _register(client, username)
    r = client.patch(
        f"/api/admin/users/{uid}/role",
        headers=auth(admin["token"]),
        json={"role": "operator"},
    )
    assert r.status_code == 200, r.text
    return {
        "username": username,
        "password": "password123",
        "id": uid,
        "token": _login(client, username),
    }
