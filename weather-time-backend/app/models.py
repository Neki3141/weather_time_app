# This file for creating the database tables. SQLModel is a library that combines SQLAlchemy and Pydantic, allowing you to define database models that can also be used for data validation and serialization.
from sqlmodel import SQLModel, Field
from datetime import datetime, timezone

class DisplaySettings(SQLModel, table=True):
    """Single row (id=1): how the display looks. Spec §4."""
    # TODO id: int | None, primary key  (hint: Field(default=None, primary_key=True))
    # TODO layout: int, default 2
    # TODO rotate: int, default 8
    # TODO poll: int, default 15
    id: int | None = Field(default=None, primary_key=True)
    layout: int = Field(default=2)
    rotate: int = Field(default=8)
    poll: int = Field(default=15)


class Place(SQLModel, table=True):
    """One configured city. Max 2 rows. Spec §4."""
    # TODO id: primary key, like above
    # TODO position: int  -- 0 or 1, and it must be UNIQUE  (hint: Field(unique=True))
    # TODO label: str     -- what the OLED shows, e.g. "AMSTERDAM"
    # TODO query: str     -- what the admin typed, e.g. "amsterdam"
    # TODO lat: float, lon: float
    # TODO country: str   -- e.g. "NL"
    id: int | None = Field(default=None, primary_key=True)
    position: int = Field(unique=True)
    label: str
    query: str
    lat: float
    lon: float
    country: str  


class User(SQLModel, table=True):
    """An admin who can log in. Spec §4."""
    # TODO id: primary key, same as the other tables
    # TODO username: str — must be UNIQUE (two admins called "kien" would be a mess)
    #      hint: Field(unique=True, index=True)   index = fast lookup at login
    # TODO password_hash: str — NOT "password"! The name reminds every future reader.
    # TODO created_at: datetime — filled in automatically when the row is made
    #      hint: Field(default_factory=lambda: datetime.now(timezone.utc))
    #      (default_factory = "call this function for each new row",
    #       not "use one fixed value computed when the file loads")
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Device(SQLModel, table=True):
    """A display allowed to read /api/display. Spec §4."""
    # TODO id: primary key, like the other tables
    # TODO name: str            -- e.g. "desk-clock", so you know which one to revoke
    # TODO key_hash: str        -- SHA-256 hex of the key. UNIQUE + indexed
    #      (why indexed? every poll, every 15 s, looks a device up by this column)
    # TODO created_at: datetime -- same default_factory trick as User
    # TODO last_seen_at: datetime | None -- None until the device first calls us
    #      hint: Field(default=None)
    # TODO revoked: bool        -- default False

    id: int | None = Field(default=None, primary_key=True)
    name: str
    key_hash: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime | None = Field(default=None)
    revoked: bool = Field(default=False)