"""Unit tests for app/security.py: password hashing and JWT tokens.

Pure functions, so no database, no TestClient, no network.
"""
from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings
from app.security import (
    ALGORITHM,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def make_token(payload: dict, secret: str | None = None) -> str:
    """Build a token by hand, so tests can create tokens our app would never make.

    Args:
        payload: Claims to put in the token, e.g. ``{"sub": "admin", "exp": ...}``.
        secret: Signing key; None means the app's own ``settings.jwt_secret``.

    Returns:
        The encoded JWT, signed with HS256.
    """
    return jwt.encode(payload, secret or settings.jwt_secret, algorithm=ALGORITHM)


def in_minutes(minutes: int) -> datetime:
    """Return the UTC time ``minutes`` from now (negative = in the past)."""
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


# ---------- passwords ----------

def test_hash_is_not_the_password():
    """The stored hash is an Argon2id string, never the password itself."""
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert hashed.startswith("$argon2id$")


def test_same_password_gives_different_hashes():
    """Hashing the same password twice gives different hashes (random salt)."""
    # random salt -> different every time
    assert hash_password("secret123") != hash_password("secret123")


def test_verify_right_and_wrong_password():
    """verify_password accepts the right password and rejects a near miss."""
    hashed = hash_password("secret123")
    assert verify_password("secret123", hashed) is True
    assert verify_password("secret124", hashed) is False


# ---------- JWT ----------

def test_token_round_trip():
    """A token made by create_access_token decodes back to the same username."""
    token = create_access_token("admin")
    assert decode_access_token(token) == "admin"


def test_token_contains_sub_and_exp():
    """A created token carries the ``sub`` and ``exp`` claims."""
    token = create_access_token("admin")
    payload = jwt.decode(token, options={"verify_signature": False})  # just read it
    assert payload["sub"] == "admin"
    assert "exp" in payload


def test_tampered_token_is_rejected():
    """Changing the last characters (the signature) makes the token invalid."""
    token = create_access_token("admin")
    assert decode_access_token(token[:-2] + "xx") is None


def test_token_signed_with_other_secret_is_rejected():
    """A token signed with a different secret is rejected."""
    token = make_token({"sub": "admin", "exp": in_minutes(5)}, secret="x" * 64)
    assert decode_access_token(token) is None


def test_expired_token_is_rejected():
    """A token whose ``exp`` has passed is rejected."""
    token = make_token({"sub": "admin", "exp": in_minutes(-1)})
    assert decode_access_token(token) is None


def test_token_without_exp_is_rejected():
    """A token without ``exp`` is rejected (regression: PyJWT only checks exp IF it exists)."""
    # Regression test: PyJWT only checks exp IF it exists.
    token = make_token({"sub": "admin"})
    assert decode_access_token(token) is None


def test_token_without_sub_is_rejected():
    """A token without ``sub`` (no username) is rejected."""
    token = make_token({"exp": in_minutes(5)})
    assert decode_access_token(token) is None


def test_garbage_is_rejected():
    """A string that isn't a JWT at all is rejected, without raising."""
    assert decode_access_token("not-a-jwt") is None
