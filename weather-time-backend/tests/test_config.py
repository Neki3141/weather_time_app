"""Tests for app/config.py: required secrets make the server fail fast.

Each test builds its own ``Settings`` with ``_env_file=None`` so the real ``.env`` is never
read, and passes values as keyword arguments (they win over environment variables).
"""
import pytest
from pydantic import ValidationError

from app.config import Settings

GOOD_KEY = "owm-key"
GOOD_SECRET = "a" * 32


def test_valid_config_loads():
    """Good secrets and no .env: Settings builds, defaults fill in the rest."""
    s = Settings(_env_file=None, owm_api_key=GOOD_KEY, jwt_secret=GOOD_SECRET)

    assert s.jwt_secret == GOOD_SECRET
    assert s.jwt_expire_minutes == 60


def test_missing_jwt_secret_is_rejected(monkeypatch):
    """No JWT_SECRET anywhere → ValidationError at startup.

    Note:
        ``_env_file=None`` only skips the ``.env`` file. conftest.py put a fake
        ``JWT_SECRET`` into the process environment, so it must be removed too.
    """
    monkeypatch.delenv("JWT_SECRET", raising=False)

    with pytest.raises(ValidationError, match="jwt_secret"):
        Settings(_env_file=None, owm_api_key=GOOD_KEY)


def test_missing_owm_key_is_rejected(monkeypatch):
    """No OWM_API_KEY anywhere → ValidationError."""
    monkeypatch.delenv("OWM_API_KEY", raising=False)

    with pytest.raises(ValidationError, match="owm_api_key"):
        Settings(_env_file=None, jwt_secret=GOOD_SECRET)


def test_short_jwt_secret_is_rejected():
    """A secret under 32 characters (e.g. the .env.example placeholder) is refused."""
    with pytest.raises(ValidationError, match="jwt_secret"):
        Settings(_env_file=None, owm_api_key=GOOD_KEY, jwt_secret="change-me-64-random-hex-chars")


def test_empty_owm_key_is_rejected():
    """``OWM_API_KEY=`` (present but empty) counts as missing."""
    with pytest.raises(ValidationError, match="owm_api_key"):
        Settings(_env_file=None, owm_api_key="", jwt_secret=GOOD_SECRET)


def test_validation_error_does_not_leak_the_secret():
    """The error message names the field but never prints the rejected value (it may be a real key)."""
    leaked = "real-but-too-short-secret"

    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, owm_api_key=GOOD_KEY, jwt_secret=leaked)

    assert "jwt_secret" in str(exc_info.value)
    assert leaked not in str(exc_info.value)
