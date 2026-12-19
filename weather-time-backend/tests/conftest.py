"""Shared pytest fixtures: in-memory database, cache reset, and a logged-in test client.

pytest loads this file automatically; any test can ask for ``session`` or ``client`` by
naming it as a parameter. No test touches ``data/display.db`` or the internet.
"""
import os

# Fake secrets, set BEFORE anything imports app.config (Settings() runs at import time).
# Assigned, not setdefault(): tests must never pick up the real keys from the shell or .env.
os.environ["OWM_API_KEY"] = "test-owm-key"
os.environ["JWT_SECRET"] = "test-jwt-secret-" + "x" * 32

import pytest  # noqa: E402  (imports below must come after the env vars above)
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import SQLModel, Session, create_engine  # noqa: E402
from sqlmodel.pool import StaticPool  # noqa: E402

#database models
from app.main import app
from app.db import get_session
from app.models import DisplaySettings, Device

# cache module
from app.weather import _cache

# Auth models
from app.models import User
from app.security import get_current_user, require_device


@pytest.fixture
def session():
    """A fresh in-memory SQLite database for one test.

    Yields:
        A ``Session`` on a database with all tables and the DisplaySettings row (id=1),
        like ``db.create_db_and_tables`` makes. It disappears after the test.

    Note:
        ``"sqlite://"`` (no file name) means RAM only. ``StaticPool`` keeps one
        connection, so the app and the test see the same in-memory database.
    """
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DisplaySettings(id=1))
        session.commit()
        yield session


@pytest.fixture(autouse=True)       # autouse = runs for EVERY test, without being asked
def clear_weather_cache():
    """Empty the weather cache before every test, so no test sees another's data."""
    _cache.clear()
    yield


@pytest.fixture
def client(session):
    """Test client with the in-memory database and all auth switched off.

    Overrides ``get_session`` (test database), ``get_current_user`` (always a fake
    "testuser", never saved or checked) and ``require_device`` (always a fake device).
    Use it to test what routes do; use ``anon_client`` in test_auth.py to test who
    may call them.

    Yields:
        A ``TestClient`` for the app. All overrides are cleared afterwards.
    """

    def get_session_override():
        return session

    #  It's never saved and never checked, it just "is" the logged-in user.
    def get_current_user_override():
        return User(username="testuser", password_hash="dummyhash")
    app.dependency_overrides[get_session] = get_session_override
    # This line registers the override for get_current_user, so that it returns a dummy user for testing purposes.
    # This allows tests to bypass authentication and focus on testing other functionality.
    app.dependency_overrides[get_current_user] = get_current_user_override

    def require_device_override():
        # This override is used to bypass the device authentication check during testing.
        # It returns a dummy device object, allowing tests to proceed without requiring a valid device key.
        return Device(name="testdevice", key_hash="dummyhash", revoked=False)
    app.dependency_overrides[require_device] = require_device_override

    yield TestClient(app)
    app.dependency_overrides.clear()
