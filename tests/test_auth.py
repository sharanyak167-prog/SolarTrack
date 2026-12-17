"""Tests for authentication, JWT issuance, roles, rate limiting, and email password reset."""
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

from app import auth, config, mailer
from app.auth import hash_password, verify_password
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    auth.reset_all_login_failures()
    monkeypatch.setenv("EXTRACTION_MODE", "mock")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    with TestClient(create_app(f"sqlite:///{tmp_path / 'test_auth.db'}")) as c:
        yield c
    auth.reset_all_login_failures()


def test_password_hashing():
    pwd = "SecretPassword123"
    h = hash_password(pwd)
    assert verify_password(pwd, h) is True
    assert verify_password("WrongPassword", h) is False


def test_login_flow(client):
    r = client.post("/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "access_token" in body
    assert body["role"] == "admin"
    admin_token = body["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {admin_token}"}).json()
    assert me["username"] == "admin"
    assert me["role"] == "admin"

    r_v = client.post("/auth/login", json={"username": "viewer", "password": "viewer123"})
    assert r_v.status_code == 200
    assert r_v.json()["role"] == "viewer"

    bad = client.post("/auth/login", json={"username": "admin", "password": "badpassword"})
    assert bad.status_code == 401


def test_role_enforcement(client):
    v_token = client.post("/auth/login", json={"username": "viewer", "password": "viewer123"}).json()["access_token"]
    a_token = client.post("/auth/login", json={"username": "admin", "password": "admin123"}).json()["access_token"]

    r = client.get("/users", headers={"Authorization": f"Bearer {v_token}"})
    assert r.status_code == 403

    r = client.get("/users", headers={"Authorization": f"Bearer {a_token}"})
    assert r.status_code == 200
    assert any(u["username"] == "admin" for u in r.json())

    r_stats = client.get("/stats/monthly?connection_id=1", headers={"Authorization": f"Bearer {v_token}"})
    assert r_stats.status_code == 200


def test_user_management_and_password_policy(client):
    a_token = client.post("/auth/login", json={"username": "admin", "password": "admin123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}

    # Weak password rejected
    weak = client.post(
        "/users",
        json={"username": "shortpw", "password": "123", "role": "viewer"},
        headers=headers,
    )
    assert weak.status_code == 422

    # Create new user with email
    new_user = client.post(
        "/users",
        json={
            "username": "operator1",
            "email": "Operator1@College.edu",
            "password": "op1password",
            "role": "admin",
            "full_name": "Operator One",
        },
        headers=headers,
    )
    assert new_user.status_code == 201
    assert new_user.json()["email"] == "operator1@college.edu"
    uid = new_user.json()["id"]

    # Can log in using email
    by_email = client.post("/auth/login", json={"username": "operator1@college.edu", "password": "op1password"})
    assert by_email.status_code == 200

    # Update user role & deactivate
    up = client.patch(f"/users/{uid}", json={"role": "viewer"}, headers=headers)
    assert up.status_code == 200
    assert up.json()["role"] == "viewer"

    deact = client.patch(f"/users/{uid}", json={"is_active": False}, headers=headers)
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    log = client.post("/auth/login", json={"username": "operator1", "password": "op1password"})
    assert log.status_code == 401


def test_login_rate_limiting(client):
    for _ in range(auth.MAX_LOGIN_ATTEMPTS):
        r = client.post("/auth/login", json={"username": "admin", "password": "wrongpassword"})
        assert r.status_code == 401

    locked = client.post("/auth/login", json={"username": "admin", "password": "admin123"})
    assert locked.status_code == 429


def test_change_password_and_email_reset_flow(client, monkeypatch):
    a_token = client.post("/auth/login", json={"username": "admin", "password": "admin123"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}

    # Create staff user with email
    r_create = client.post(
        "/users",
        json={"username": "staff_reset", "email": "staff@college.edu", "password": "InitialPass123", "role": "viewer"},
        headers=headers,
    )
    assert r_create.status_code == 201

    # Self-service change password
    staff_tok = client.post("/auth/login", json={"username": "staff_reset", "password": "InitialPass123"}).json()["access_token"]
    r_cp = client.post(
        "/auth/change-password",
        json={"current_password": "InitialPass123", "new_password": "ChangedPass456"},
        headers={"Authorization": f"Bearer {staff_tok}"},
    )
    assert r_cp.status_code == 200
    assert client.post("/auth/login", json={"username": "staff_reset", "password": "ChangedPass456"}).status_code == 200

    # Capture reset URL sent to mailer
    sent = []
    monkeypatch.setattr(mailer, "send_password_reset_email", lambda to, user, url: sent.append((to, user, url)) or True)

    # Unknown email still returns generic 200 (anti-enumeration)
    r_unknown = client.post("/auth/forgot-password", json={"email": "nobody@college.edu"})
    assert r_unknown.status_code == 200
    assert len(sent) == 0

    # Known email sends reset link
    r_forgot = client.post("/auth/forgot-password", json={"email": "staff@college.edu"})
    assert r_forgot.status_code == 200
    assert len(sent) == 1
    raw_token = sent[0][2].split("reset_token=")[1]

    # Reset password with token
    r_reset = client.post("/auth/reset-password", json={"token": raw_token, "new_password": "ResetFinal789"})
    assert r_reset.status_code == 200

    # Token is single-use
    r_reuse = client.post("/auth/reset-password", json={"token": raw_token, "new_password": "AnotherPass999"})
    assert r_reuse.status_code == 400

    # New password works
    assert client.post("/auth/login", json={"username": "staff_reset", "password": "ResetFinal789"}).status_code == 200


def test_x_user_bypass_disabled_outside_pytest(client, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("JWT_SECRET_KEY", "x" * 32)
    r = client.get("/bills?connection_id=1", headers={"X-User": "admin"})
    assert r.status_code == 401


def test_jwt_secret_required_outside_pytest(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("JWT_SECRET_KEY", "too-short")
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        config.jwt_secret_key()


def test_admin_generate_reset_link(client):
    a_token = client.post("/auth/login", json={"username": "admin", "password": "admin123"}).json()["access_token"]
    v_token = client.post("/auth/login", json={"username": "viewer", "password": "viewer123"}).json()["access_token"]

    # Create a staff user
    created = client.post(
        "/users",
        json={"email": "faculty_staff@college.edu", "password": "TempPassword123", "role": "viewer"},
        headers={"Authorization": f"Bearer {a_token}"},
    )
    assert created.status_code == 201
    uid = created.json()["id"]

    # Viewer cannot generate reset links
    forbidden = client.post(f"/users/{uid}/reset-link", headers={"Authorization": f"Bearer {v_token}"})
    assert forbidden.status_code == 403

    # Admin generates single-use reset link
    res = client.post(f"/users/{uid}/reset-link", headers={"Authorization": f"Bearer {a_token}"})
    assert res.status_code == 200
    body = res.json()
    assert "reset_token=" in body["reset_path"]
    raw_token = body["reset_path"].split("reset_token=")[1]

    # Staff uses the link to set their own password
    r_reset = client.post("/auth/reset-password", json={"token": raw_token, "new_password": "StaffOwnPassword9"})
    assert r_reset.status_code == 200
    assert client.post("/auth/login", json={"username": "faculty_staff@college.edu", "password": "StaffOwnPassword9"}).status_code == 200
