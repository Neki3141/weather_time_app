from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import get_session
from app.main import app
from app.models import User
from app.security import ALGORITHM, create_access_token, hash_password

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
    """Real database override, but REAL login check (no user override)."""
    # TODO 1: same as `client`, but ONLY the get_session override
    #         (yield TestClient(app), then clear the overrides)
    def get_session_override():
        return session
    app.dependency_overrides[get_session] = get_session_override
    yield TestClient(app)
    app.dependency_overrides.clear()
    ...


@pytest.fixture
def admin(session):
    """A real user in the test DB. Password: 'correct-horse'."""
    # TODO 2: make User(username="admin", password_hash=hash_password(...)),
    #         add, commit, return it
    user = User(username="admin", password_hash=hash_password("correct-horse"))
    session.add(user)
    session.commit()
    return user
    ...


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize("method, url", PROTECTED)
def test_no_token_is_401(anon_client, method, url):
    # TODO 3: r = anon_client.request(method, url)   → assert 401
    r = anon_client.request(method, url)
    assert r.status_code == 401
    ...


@pytest.mark.parametrize("method, url", PROTECTED)
def test_bad_token_is_401(anon_client, method, url):
    # TODO 4: same, with headers=bearer("garbage")
    r = anon_client.request(method, url, headers=bearer("garbage"))
    assert r.status_code == 401
    ...


def test_expired_token_is_401(anon_client, admin):
    # TODO 5: build a token by hand with exp one minute in the PAST
    #         (like make_token in test_security.py), call /api/me → 401
    payload = {
        "sub": admin.username,
        "exp": datetime.now(tz=timezone.utc) - timedelta(minutes=1)
    }
    expired_token = jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)
    r = anon_client.get("/api/me", headers=bearer(expired_token))
    assert r.status_code == 401 
    ...


def test_wrong_password_is_401(anon_client, admin):
    # TODO 6: POST /api/auth/token with data={"username": "admin", "password": "wrong"} → 401
    r = anon_client.post("/api/auth/token", data={"username": "admin", "password": "wrong"})
    assert r.status_code == 401
    ...


def test_unknown_user_same_error_as_wrong_password(anon_client, admin):
    # TODO 7: log in as "nobody" AND as admin with a wrong password.
    #         assert both status codes are equal AND both .json() are equal
    r1 = anon_client.post("/api/auth/token", data={"username": "nobody", "password": "wrong"})
    r2 = anon_client.post("/api/auth/token", data={"username": "admin", "password": "wrong"})
    assert r1.status_code == r2.status_code
    assert r1.json() == r2.json()   
    ...


def test_login_then_me(anon_client, admin):
    # TODO 8: log in with the right password → 200, take r.json()["access_token"],
    #         call /api/me with it → 200 and username == "admin"
    r = anon_client.post("/api/auth/token", data={"username": "admin", "password": "correct-horse"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r2 = anon_client.get("/api/me", headers=bearer(token))
    assert r2.status_code == 200
    assert r2.json()["username"] == "admin" 
    ...


def test_health_and_display_are_not_locked(anon_client):
    # TODO 9: /health → 200.  /api/display → NOT 401
    #         (it's 503 with no places — that's fine, we only care that it's not "who are you?")
    r1 = anon_client.get("/health")
    assert r1.status_code == 200
    r2 = anon_client.get("/api/display")
    assert r2.status_code != 401
