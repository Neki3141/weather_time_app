"""Authentication: admin passwords and login tokens (JWT), and device keys.

Two kinds of callers, two mechanisms (spec §7):

* Admins log in with username + password (POST /api/auth/token) and get a JWT.
  Routes that change settings declare ``current_user: CurrentUser``.
* Displays (the Arduino) send ``X-Device-Key: <key>``. GET /api/display declares
  ``CurrentDevice``; an admin JWT is accepted there too.

What is stored: passwords as Argon2 hashes (slow, salted), device keys as SHA-256
hashes. Neither the plain password nor the plain key is ever stored or logged.
"""
from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import select
from app.config import settings
from app.db import SessionDep
from app.models import User
import jwt
import hashlib, secrets
from fastapi.security import APIKeyHeader
from app.models import Device
import logging


logger = logging.getLogger(__name__)


# One password hasher for the whole app: Argon2 with pwdlib's recommended settings.
password_hasher = PasswordHash.recommended()


def hash_password(plain: str) -> str:
    """Hash a password with Argon2 for storing in ``User.password_hash``.

    Args:
        plain: The password as typed.

    Returns:
        An Argon2 hash string like ``'$argon2id$...'``. Different on every call for the
        same password, because a random salt is included in the hash.
    """
    return password_hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Check a typed password against a stored hash.

    Args:
        plain: The password as typed at login.
        hashed: The stored hash from ``hash_password``.

    Returns:
        True if ``plain`` is the password that produced ``hashed``.

    Note:
        Deliberately slow (Argon2). That is what makes guessing passwords expensive.
    """
    return password_hasher.verify(plain, hashed)


ALGORITHM = "HS256"  # JWT signing algorithm: HMAC-SHA256 with settings.jwt_secret
# Hash of a password nobody uses. Login verifies against it when the username doesn't
# exist, so "unknown user" takes as long as "wrong password" (no timing hint).
DUMMY_HASH = hash_password("dummy-password-never-used")


def create_access_token(username: str) -> str:
    """Create a signed login token (JWT) for an admin.

    Args:
        username: Stored in the token's ``sub`` (subject) claim.

    Returns:
        The encoded JWT, ``'eyJ...'``. It expires after ``settings.jwt_expire_minutes``
        (``exp`` claim; PyJWT converts the datetime to Unix seconds).

    Raises:
        jwt.InvalidKeyError: If ``settings.jwt_secret`` is empty.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Check a JWT and return the username inside it.

    Args:
        token: The encoded JWT from the ``Authorization: Bearer`` header.

    Returns:
        The username (``sub`` claim), or None if the token is fake, changed, expired,
        signed with another algorithm, or missing ``exp`` or ``sub``.

    Note:
        ``algorithms=[ALGORITHM]`` is an allow-list on purpose: a token that claims a
        different algorithm (e.g. "none") is rejected instead of trusted.
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
    except jwt.InvalidTokenError:
        return None
    return payload.get("sub")


# reads "Authorization: Bearer <token>" and gives you just <token>
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: SessionDep,
) -> User:
    """FastAPI dependency: turn the Bearer token into the logged-in ``User``.

    Args:
        token: The JWT, taken from the ``Authorization`` header by ``oauth2_scheme``.
        session: Database session (injected).

    Returns:
        The ``User`` row the token belongs to.

    Raises:
        HTTPException: 401 "Not authenticated" if there is no Bearer header (raised by
            ``oauth2_scheme``); 401 "Could not validate credentials" if the token is
            invalid or expired, or its user no longer exists.

    Note:
        Both 401s from this function have the same message on purpose, so a caller
        can't tell "bad token" from "deleted user".
    """
    username = decode_access_token(token)

    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # The token can be genuine while its user was deleted after it was made.
    user = session.exec(select(User).where(User.username == username)).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


# short form, like SessionDep
# This is a type alias: CurrentUser is "User, but with Depends(get_current_user) automatically applied" like function parameters.
CurrentUser = Annotated[User, Depends(get_current_user)]


def generate_device_key() -> str:
    """Create a new random device key (spec §7).

    Returns:
        A URL-safe random string from 24 random bytes (32 characters), e.g. ``'q3V9...'``.

    Note:
        Shown to the admin once in the POST /api/devices response, never stored.
        Store ``hash_device_key(key)`` instead.
    """
    return secrets.token_urlsafe(24)


def hash_device_key(key: str) -> str:
    """Hash a device key with SHA-256 for storing and looking up.

    Args:
        key: The plain device key.

    Returns:
        64 lowercase hex characters, e.g. ``'9f86d08...'``. The same key always gives
        the same hash, so the database can be searched by it.

    Note:
        A fast hash (not Argon2) is fine here because the key is long and random, so it
        can't be guessed like a human password. ``sha256`` needs bytes: hence
        ``key.encode()``.
    """
    return hashlib.sha256(key.encode()).hexdigest()


# auto_error=False → if the header is missing we get None (instead of FastAPI
# raising its own error), so WE decide — needed for the DEVICE_AUTH_REQUIRED switch
device_key_header = APIKeyHeader(name="X-Device-Key", auto_error=False)
optional_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)


# This can return none because this is just a check function. Exceptions a raised to block instead of return false.
# This is used to check if the device is valid or not. If it is valid, it returns the device object.
# If it is not valid, it raises an HTTPException with a 401 status code.
def require_device(
    key: Annotated[str | None, Depends(device_key_header)],
    token: Annotated[str | None, Depends(optional_oauth2_scheme)],
    session: SessionDep,
) -> Device | None:
    """FastAPI dependency guarding GET /api/display: identify, decide, record.

    Order of checks:

    1. A valid admin JWT is accepted (returns None, no device to record).
    2. The ``X-Device-Key`` is looked up by its SHA-256 hash.
    3. Missing, unknown or revoked key: let through with None in migration mode
       (``DEVICE_AUTH_REQUIRED=false``), otherwise log a warning and refuse.
    4. Valid device: ``last_seen_at`` is set to now (UTC) and committed.

    Args:
        key: Value of the ``X-Device-Key`` header, or None if absent.
        token: Bearer token from the ``Authorization`` header, or None if absent.
        session: Database session (injected).

    Returns:
        The ``Device`` row for a valid key. None for an admin JWT, or for an
        unidentified caller let in by migration mode.

    Raises:
        HTTPException: 401 "Invalid device key" when auth is required and the key is
            missing, unknown or revoked. The message is the same in all three cases, so
            a caller learns nothing about which one it was.

    Note:
        Writes to the database (``last_seen_at``) on every accepted device request. The
        warning logs never contain the key itself.
    """
    # A logged-in user doesn't need a device key
    if token is not None:
        username = decode_access_token(token)
        if username is not None:
            user = session.exec(select(User).where(User.username == username)).first()
            if user is not None:
                return None

    device = None
    if key is not None:
        device = session.exec(select(Device).where(Device.key_hash == hash_device_key(key))).first()

    if device is None or device.revoked:
        if not settings.device_auth_required:
            return None  # migration mode: let it through

        if device is None:
            logger.warning("Unknown device attempted to access the API")
        else:
            logger.warning("Revoked device %s attempted to access the API", device.name)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device key",
        )

    device.last_seen_at = datetime.now(timezone.utc)
    session.add(device)
    session.commit()

    return device


# Short form, like SessionDep for CurrentUser.  CurrentDevice is "Device, but with Depends(require_device) automatically applied" like function parameters.
# The value can be None (admin JWT or migration mode), despite the Device type.
CurrentDevice = Annotated[Device, Depends(require_device)]
