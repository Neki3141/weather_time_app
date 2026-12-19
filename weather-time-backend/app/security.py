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
from app.models import Device          # (you can add it to the existing `from app.models import User`)
import logging


logger = logging.getLogger(__name__)


# TODO: create ONE hasher for the whole app
#   hint: password_hasher = PasswordHash.recommended()   (= Argon2 with safe settings)
password_hasher = PasswordHash.recommended()


def hash_password(plain: str) -> str:
    """'secret123' -> '$argon2id$...'. Different every call (random salt)."""
    # TODO: one line. hint: password_hasher.hash(...)
    return password_hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """True if `plain` is the password that produced `hashed`."""
    # TODO: one line. hint: password_hasher.verify(plain, hashed)
    return password_hasher.verify(plain, hashed)


ALGORITHM = "HS256"
DUMMY_HASH = hash_password("dummy-password-never-used")

def create_access_token(username: str) -> str:
    """'admin' -> 'eyJ...' valid for settings.jwt_expire_minutes."""
    # TODO 1: expire = now (UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    # TODO 2: payload = {"sub": username, "exp": expire}
    #         (PyJWT turns the datetime into Unix seconds for you)
    # TODO 3: return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)

    ...


def decode_access_token(token: str) -> str | None:
    """'eyJ...' -> 'admin'.  None if the token is fake, changed, or expired."""
    # TODO 1: try:
    #             payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    #         except jwt.InvalidTokenError:     ← covers bad signature AND expired
    #             return None
    #         (note: algorithmS=[...] is a list here — that's on purpose, see question)
    # TODO 2: return payload.get("sub")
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
    """Token -> the User row. 401 if anything is wrong."""
    # TODO 1: username = decode_access_token(token)
    username = decode_access_token(token)

    # TODO 2: if username is None → raise 401
    #         detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"}
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


    # TODO 3: user = look it up by username (same select as in login)
    user = session.exec(select(User).where(User.username == username)).first()

    # TODO 4: if user is None → the SAME 401
    #         (the token is real, but the user was deleted after it was made)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # TODO 5: return user
    return user


# short form, like SessionDep
# This is a type alias: CurrentUser is "User, but with Depends(get_current_user) automatically applied" like function parameters.
CurrentUser = Annotated[User, Depends(get_current_user)]

def generate_device_key() -> str:
    """A new random key, e.g. 'q3V9...'. Shown to the admin ONCE, never stored."""
    # TODO: one line. hint: secrets.token_urlsafe(24)   (spec §7)
    return secrets.token_urlsafe(24)


def hash_device_key(key: str) -> str:
    """'q3V9...' -> '9f86d08...' (64 hex chars). Same input → same output, always."""
    # TODO: one line.
    #   hint: hashlib.sha256(<bytes>).hexdigest()
    #   sha256 wants BYTES, not str → key.encode()
    return hashlib.sha256(key.encode()).hexdigest()



# auto_error=False → if the header is missing we get None (instead of FastAPI
# raising its own error), so WE decide — needed for the DEVICE_AUTH_REQUIRED switch
device_key_header = APIKeyHeader(name="X-Device-Key", auto_error=False)
optional_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)

def require_device(
    key: Annotated[str | None, Depends(device_key_header)],
    token: Annotated[str | None, Depends(optional_oauth2_scheme)],
    session: SessionDep,
) -> Device | None:
    """X-Device-Key -> the Device row. 401 if invalid (when auth is required)."""
    # TODO 1: if key is None → device = None
    #         else → look up the Device whose key_hash == hash_device_key(key)
    #         (same select(...).where(...).first() as the user lookup above)

    # TODO 2: if device is None OR device.revoked:
    #             if not settings.device_auth_required → return None   (migration mode: let it through)
    #             else → raise 401, detail="Invalid device key"

    # TODO 3: device.last_seen_at = now (UTC); add + commit
    #         (so GET /api/devices shows when your clock last called)

    # TODO 4: return device
    if token is not None:
            username = decode_access_token(token)
            if username is not None:
                    user = session.exec(select(User).where(User.username == username)).first()
                    if user is not None:
                        return None  # If a valid token is present and the user exists
    
    if key is None:
        device = None
    else:
        device = session.exec(select(Device).where(Device.key_hash == hash_device_key(key))).first()

    if not settings.device_auth_required:
        return None

    if device is None:
        logger.warning("Unknown device attempted to access the API with key: %s", key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device key"
        )
    
    if device.revoked:
        logger.warning(f"Revoked device {device.name} attempted to access the API.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device key"
        )


    device.last_seen_at = datetime.now(timezone.utc)
    session.add(device)
    session.commit()
    return device

# Short form, like SessionDep for CurrentUser.  CurrentDevice is "Device, but with Depends(require_device) automatically applied" like function parameters.
CurrentDevice = Annotated[Device, Depends(require_device)]

