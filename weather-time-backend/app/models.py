# This file for creating the database tables. SQLModel is a library that combines SQLAlchemy and Pydantic, allowing you to define database models that can also be used for data validation and serialization.
"""Database tables (SQLModel), spec §4.

SQLModel combines SQLAlchemy (the database side) and Pydantic (validation), so each
class here is both a table and a data model. Tables are created at startup by
``db.create_db_and_tables()``; ``create_all`` only creates missing tables, it never
adds columns to an existing one.

Request/response shapes for the API live in ``schemas.py``, not here.
"""
from sqlmodel import SQLModel, Field
from datetime import datetime, timezone


class DisplaySettings(SQLModel, table=True):
    """How the display looks. Exactly one row, id=1 (spec §4).

    The row is created by ``db.create_db_and_tables()`` and changed with
    PATCH /api/settings.

    Attributes:
        id: Primary key; always 1.
        layout: Screen layout on the OLED: 1 (one place) or 2 (two places). Default 2.
        rotate: Seconds between switching places, 2..60 (checked in ``SettingsUpdate``).
            Default 8.
        poll: Seconds between Arduino polls, 5..300 (checked in ``SettingsUpdate``).
            Default 15.
    """
    id: int | None = Field(default=None, primary_key=True)
    layout: int = Field(default=2)
    rotate: int = Field(default=8)
    poll: int = Field(default=15)


class Place(SQLModel, table=True):
    """One configured city. At most 2 rows, one per slot (spec §4).

    Attributes:
        id: Primary key.
        position: Slot 0 or 1. UNIQUE, so a slot holds at most one city.
        label: What the OLED shows, stored uppercase, 1..16 chars, e.g. "AMSTERDAM".
        query: What the admin typed in the search, e.g. "amsterdam".
        lat: Latitude in degrees, -90..90.
        lon: Longitude in degrees, -180..180.
        country: ISO 3166 two-letter code, e.g. "NL".
    """
    id: int | None = Field(default=None, primary_key=True)
    position: int = Field(unique=True)
    label: str
    query: str
    lat: float
    lon: float
    country: str


class User(SQLModel, table=True):
    """An admin who can log in (spec §4). Created with ``python -m app.cli create-admin``.

    Attributes:
        id: Primary key.
        username: Login name. UNIQUE, and indexed for a fast lookup at login.
        password_hash: Argon2 hash of the password. The plain password is never stored;
            the column name says so on purpose.
        created_at: UTC time the row was created, filled in automatically.

    Note:
        ``default_factory`` calls the lambda for every new row. A plain ``default=``
        would be computed once, when the file loads, and every user would share it.
    """
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Device(SQLModel, table=True):
    """A display allowed to read GET /api/display (spec §4).

    Attributes:
        id: Primary key; used in DELETE /api/devices/{id}.
        name: Human label, e.g. "desk-clock", so you know which one to revoke.
        key_hash: SHA-256 hex of the device key. The plain key is never stored.
            UNIQUE and indexed, because every poll looks a device up by this column.
        created_at: UTC time the device was created, filled in automatically.
        last_seen_at: UTC time of the last accepted request; None until the first one.
        revoked: True after DELETE /api/devices/{id}; the key then stops working.
            The row is kept (soft delete).
    """
    id: int | None = Field(default=None, primary_key=True)
    name: str
    key_hash: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime | None = Field(default=None)
    revoked: bool = Field(default=False)
