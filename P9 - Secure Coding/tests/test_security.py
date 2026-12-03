from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.models import UserRow
from app.security import create_access_token, hash_password, verify_password
from app.schemas import UserResponse
from scripts.seed_users import seed_users


def set_user(session_factory, username, role="viewer", active=True, password="viewer-password"):
    with session_factory() as session:
        session.add(UserRow(username=username, role=role, is_active=active,
                            hashed_password=hash_password(password)))
        session.commit()
    return create_access_token(username)


def test_health_is_public_and_security_headers_present(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_missing_invalid_expired_and_tampered_tokens_return_401(client):
    client.headers.pop("Authorization", None)
    assert client.get("/devices").status_code == 401
    assert client.get("/devices", headers={"Authorization": "Bearer invalid"}).status_code == 401
    expired = jwt.encode({"sub": "test-admin", "iat": datetime.now(timezone.utc) - timedelta(hours=2),
                          "exp": datetime.now(timezone.utc) - timedelta(hours=1)},
                         JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    assert client.get("/devices", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    valid = create_access_token("test-admin")
    tampered = valid[:-1] + ("a" if valid[-1] != "a" else "b")
    assert client.get("/devices", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401


def test_login_and_profile_never_return_hash(client):
    response = client.post("/auth/login", json={"username": "test-admin", "password": "test-admin-password"})
    assert response.status_code == 200
    token = response.json()["access_token"]
    profile = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["role"] == "admin"
    assert "hashed_password" not in profile.json()
    assert "password" not in profile.json()
    assert client.post("/auth/login", json={"username": "test-admin", "password": "wrong-password"}).status_code == 401


def test_inactive_or_deleted_users_are_rejected(client, test_session_factory):
    inactive_token = set_user(test_session_factory, "inactive", active=False)
    assert client.get("/devices", headers={"Authorization": f"Bearer {inactive_token}"}).status_code == 401
    deleted_token = set_user(test_session_factory, "deleted")
    with test_session_factory() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "deleted"))
        session.delete(user)
        session.commit()
    assert client.get("/devices", headers={"Authorization": f"Bearer {deleted_token}"}).status_code == 401


def test_viewer_can_read_but_cannot_write(client, test_session_factory):
    token = set_user(test_session_factory, "reader")
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/devices", headers=headers).status_code == 200
    device = {"device_id": "SEC-01", "name": "Secure Test", "device_type": "router",
              "ip_address": "192.168.90.1", "status": "online"}
    assert client.post("/devices", json=device, headers=headers).status_code == 403
    assert client.patch("/devices/SEC-01/status", json={"status": "offline"}, headers=headers).status_code == 403


def test_admin_can_register_and_update_device(client):
    device = {"device_id": "SEC-02", "name": "Admin Test", "device_type": "switch",
              "ip_address": "192.168.90.2", "status": "online"}
    assert client.post("/devices", json=device).status_code == 201
    assert client.patch("/devices/SEC-02/status", json={"status": "offline"}).status_code == 200
    bad = {**device, "device_id": "SEC-03", "ip_address": "999.1.1.1"}
    assert client.post("/devices", json=bad).status_code == 422


def test_cors_only_allows_configured_frontend_origins(client):
    allowed = client.options("/devices", headers={"Origin": "http://localhost:5173",
                                                   "Access-Control-Request-Method": "GET",
                                                   "Access-Control-Request-Headers": "authorization"})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    rejected = client.options("/devices", headers={"Origin": "https://unexpected.example",
                                                    "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in rejected.headers


def test_demo_seed_is_idempotent_and_does_not_replace_passwords(test_session_factory):
    passwords = {"DEMO_ADMIN_PASSWORD": "local-admin-password-1", "DEMO_VIEWER_PASSWORD": "local-viewer-password-1"}
    with test_session_factory() as session:
        assert seed_users(session, passwords) == (2, 0)
    with test_session_factory() as session:
        assert seed_users(session, {"DEMO_ADMIN_PASSWORD": "replacement-password", "DEMO_VIEWER_PASSWORD": "replacement-password"}) == (0, 2)
        admin = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        assert admin.role == "admin"
        assert verify_password("local-admin-password-1", admin.hashed_password)
        assert not verify_password("replacement-password", admin.hashed_password)
    with test_session_factory() as session:
        assert session.query(UserRow).filter(UserRow.username.in_(["admin", "viewer"])).count() == 2


def test_seed_rejects_short_passwords(test_session_factory):
    with test_session_factory() as session, pytest.raises(ValueError):
        seed_users(session, {"DEMO_ADMIN_PASSWORD": "short", "DEMO_VIEWER_PASSWORD": "also-short"})


def test_usernames_are_unique_and_profile_schema_omits_password_fields(test_session_factory):
    with test_session_factory() as session:
        session.add(UserRow(username="unique-user", role="viewer", is_active=True,
                            hashed_password=hash_password("valid-local-password")))
        session.commit()
        session.add(UserRow(username="unique-user", role="admin", is_active=True,
                            hashed_password=hash_password("another-local-password")))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        profile_fields = set(UserResponse.model_fields)
        assert "hashed_password" not in profile_fields
        assert "password" not in profile_fields
