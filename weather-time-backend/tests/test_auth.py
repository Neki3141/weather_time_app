"""Tests for admin login (JWT) and device keys on the real routes.

Unlike most other test files, these use ``anon_client``: the database is replaced, but
the real login and device checks run (no ``get_current_user`` / ``require_device``
overrides). The autouse ``device_auth_on`` fixture forces DEVICE_AUTH_REQUIRED on, so
the result doesn't depend on ``.env``.
"""
from datetime import datetime, timedelta, timezone
import logging

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app.config import settings
from app.db import get_session
from app.main import app
from app.models import User, Device
from app.security import ALGORITHM, create_access_token, hash_device_key, hash_password, generate_device_key, require_device

# Every route that must refuse a caller without a valid admin token.
PROTECTED = [
    ("GET", "/api/me"),
    ("GET", "/api/settings"),
    ("PATCH", "/api/settings"),
    ("GET", "/api/places/search?q=hanoi"),
    ("PUT", "/api/places/0"),
    ("DELETE", "/api/places/0"),
]


@pytest.fixture
def anon_client(session):
    """Test client with the in-memory database, but the REAL login and device checks.

    Yields:
        A ``TestClient``. Only ``get_session`` is overridden; all overrides are cleared
        afterwards.
    """
    def get_session_override():
        return session
    app.dependency_overrides[get_session] = get_session_override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def admin(session):
    """A real admin user in the test database.

    Returns:
        The ``User`` "admin" with password ``'correct-horse'``.
    """
    user = User(username="admin", password_hash=hash_password("correct-horse"))
    session.add(user)
    session.commit()
    return user


def bearer(token: str) -> dict:
    """Build the ``Authorization: Bearer <token>`` header.

    Args:
        token: The JWT (or any string, to test bad tokens).

    Returns:
        A headers dict for ``client.get(..., headers=...)``.
    """
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("method, url", PROTECTED)
def test_no_token_is_401(anon_client, method, url):
    """Every protected route answers 401 without an Authorization header."""
    r = anon_client.request(method, url)
    assert r.status_code == 401


@pytest.mark.parametrize("method, url", PROTECTED)
def test_bad_token_is_401(anon_client, method, url):
    """Every protected route answers 401 for a token that isn't a valid JWT."""
    r = anon_client.request(method, url, headers=bearer("garbage"))
    assert r.status_code == 401


def test_expired_token_is_401(anon_client, admin):
    """A correctly signed token whose ``exp`` is one minute in the past gets 401."""
    payload = {
        "sub": admin.username,
        "exp": datetime.now(tz=timezone.utc) - timedelta(minutes=1)
    }
    expired_token = jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)
    r = anon_client.get("/api/me", headers=bearer(expired_token))
    assert r.status_code == 401


def test_wrong_password_is_401(anon_client, admin):
    """Logging in with the wrong password gets 401."""
    r = anon_client.post("/api/auth/token", data={"username": "admin", "password": "wrong"})
    assert r.status_code == 401


def test_unknown_user_same_error_as_wrong_password(anon_client, admin):
    """An unknown username and a wrong password give the same status and body."""
    r1 = anon_client.post("/api/auth/token", data={"username": "nobody", "password": "wrong"})
    r2 = anon_client.post("/api/auth/token", data={"username": "admin", "password": "wrong"})
    assert r1.status_code == r2.status_code
    assert r1.json() == r2.json()


def test_login_then_me(anon_client, admin):
    """A token from a real login works on /api/me and names the right user."""
    r = anon_client.post("/api/auth/token", data={"username": "admin", "password": "correct-horse"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r2 = anon_client.get("/api/me", headers=bearer(token))
    assert r2.status_code == 200
    assert r2.json()["username"] == "admin"



# ---------------------------------------------------------------------------
# /api/display access rule (Lesson 5):
#   valid admin JWT  OR  valid, not-revoked device key  → allowed
#   anything else                                       → 401
#   (unless DEVICE_AUTH_REQUIRED=false: migration mode lets everyone in)
# "allowed" = NOT 401. With no places configured the endpoint answers 503,
# which is fine: we only test "who are you?", not the weather.
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def device_auth_on(monkeypatch):
    """Force DEVICE_AUTH_REQUIRED on for every test in this file, whatever .env says."""
    monkeypatch.setattr(settings, "device_auth_required", True)


@pytest.fixture
def device_key(session):
    """A real, active device ("desk-clock") in the test database.

    Returns:
        Its plain key, as the Arduino would send it.
    """
    key = generate_device_key()
    session.add(Device(name="desk-clock", key_hash=hash_device_key(key)))
    session.commit()
    return key


def test_health_needs_nothing(anon_client):
    """/health answers 200 without any key or token."""
    assert anon_client.get("/health").status_code == 200


def test_display_without_anything_is_401(anon_client):
    """/api/display refuses a caller with no key and no token."""
    assert anon_client.get("/api/display").status_code == 401


def test_display_with_device_key_is_allowed(anon_client, device_key):
    """A valid device key gets past the check."""
    r = anon_client.get("/api/display", headers={"X-Device-Key": device_key})
    assert r.status_code != 401


def test_display_with_admin_token_is_allowed(anon_client, admin):
    """An admin JWT is accepted on /api/display instead of a device key."""
    token = create_access_token(admin.username)
    r = anon_client.get("/api/display", headers=bearer(token))
    assert r.status_code != 401


def test_display_with_wrong_key_is_401(anon_client, device_key):
    """An unknown device key gets 401."""
    r = anon_client.get("/api/display", headers={"X-Device-Key": "not-a-real-key"})
    assert r.status_code == 401


def test_display_with_revoked_key_is_401(anon_client, session, device_key):
    """A revoked key gets 401 even though its hash still matches a row."""
    device = session.exec(select(Device)).one()
    device.revoked = True
    session.add(device)
    session.commit()
    r = anon_client.get("/api/display", headers={"X-Device-Key": device_key})
    assert r.status_code == 401


def test_display_with_bad_token_and_no_key_is_401(anon_client):
    """A garbage token alone doesn't open /api/display."""
    r = anon_client.get("/api/display", headers=bearer("garbage"))
    assert r.status_code == 401


def test_display_with_token_of_deleted_user_is_401(anon_client):
    """A correctly signed token for a user who isn't in the database gets 401."""
    # a correctly signed token, but no such user in the DB
    token = create_access_token("ghost")
    r = anon_client.get("/api/display", headers=bearer(token))
    assert r.status_code == 401


def test_display_bad_token_does_not_block_good_key(anon_client, device_key):
    """A garbage token next to a valid key still lets the device in."""
    headers = {**bearer("garbage"), "X-Device-Key": device_key}
    r = anon_client.get("/api/display", headers=headers)
    assert r.status_code != 401


def test_display_updates_last_seen(anon_client, session, device_key):
    """An accepted device request sets the device's ``last_seen_at``."""
    device = session.exec(select(Device)).one()
    assert device.last_seen_at is None
    anon_client.get("/api/display", headers={"X-Device-Key": device_key})
    session.refresh(device)
    assert device.last_seen_at is not None


def test_migration_mode_lets_old_firmware_in(anon_client, monkeypatch):
    """With DEVICE_AUTH_REQUIRED=false, a request without any header is let in."""
    monkeypatch.setattr(settings, "device_auth_required", False)
    r = anon_client.get("/api/display")      # old firmware: no header at all
    assert r.status_code != 401


def test_wrong_key_is_not_logged(anon_client, caplog):
    """A rejected key is logged as a warning, but the key itself never appears in the log."""
    secret = "super-secret-wrong-key-123"

    with caplog.at_level(logging.WARNING):
        response = anon_client.get("/api/display", headers={"X-Device-Key": secret})
    assert response.status_code == 401
    assert secret not in caplog.text
    assert any(record.levelname == "WARNING" for record in caplog.records)


def test_migration_mode_still_records_last_seen(anon_client, session, device_key, monkeypatch):
    """Migration mode still identifies a valid device and updates ``last_seen_at``."""
    monkeypatch.setattr(settings, "device_auth_required", False)
    device = session.exec(select(Device).where(Device.key_hash == hash_device_key(device_key))).first()
    assert device.last_seen_at is None

    anon_client.get("/api/display", headers={"X-Device-Key": device_key})
    session.refresh(device)
    assert device.last_seen_at is not None
