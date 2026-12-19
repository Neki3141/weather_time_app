"""Request and response shapes for the API (Pydantic models).

These are not database tables (those are in ``models.py``). They define what a client
may send and what the server returns. FastAPI validates incoming bodies against them
(422 on bad input) and shows them in /docs.

``Place`` and ``DisplayPayload`` are contract v1 for the Arduino: field names, types
and ranges must not change (spec §2; guarded by tests/test_contract.py).
"""
from typing import Literal
from pydantic import BaseModel, Field
from datetime import datetime


# This is like create struct in C
class Place(BaseModel):
    """One city in the contract v1 payload. Field names must match contract v1 exactly.

    Attributes:
        city: Label shown on the OLED, 1..16 chars.
        tz: UTC offset in seconds (e.g. 3600 for UTC+1).
        temp: Current temperature in °C, rounded.
        hi: Today's high in °C, rounded.
        lo: Today's low in °C, rounded.
        hum: Relative humidity in %, 0..100.
        icon: OpenWeatherMap icon code, e.g. "04d".
        status: Short status word, e.g. "CLOUDY" (see ``weather.map_status``).
    """
    city: str = Field(..., min_length=1, max_length=16)
    tz: int = Field(..., description="UTC offset in seconds")
    temp: int = Field(..., description="Temperature in °C")
    hi: int = Field(..., description="High temperature in °C")
    lo: int = Field(..., description="Low temperature in °C")
    hum: int = Field(..., ge=0, le=100, description="Humidity in %")
    icon: str = Field(..., description="Weather icon")
    status: str = Field(..., description="Weather status")


class DisplayPayload(BaseModel):
    """Body of GET /api/display: contract v1 (spec §2).

    ``Literal`` pins exact allowed values: ``v`` must be 1, ``layout`` must be 1 or 2.

    Attributes:
        v: Contract version, always 1.
        layout: 1 (one place) or 2 (two places).
        rotate: Seconds between places, 2..60.
        poll: Seconds between Arduino polls, 5..300.
        utc: Current UTC time in Unix seconds; the Arduino sets its clock from it.
        places: 1 or 2 places, in slot order.
    """
    # Literal is used to specify that the value must be exactly 1 for v, and either 1 or 2 for layout. The other fields have constraints specified using Field.
    v: Literal[1] = Field(..., description="Contract version (always 1)")
    layout: Literal[1, 2] = Field(..., description="Layout (1 or 2)")
    rotate: int = Field(..., ge=2, le=60, description="Rotation interval in seconds")
    poll: int = Field(..., ge=5, le=300, description="Polling interval in seconds")
    utc: int = Field(..., description="Current UTC time in unix seconds")
    places: list[Place] = Field(..., min_length=1, max_length=2, description="List of places (1 or 2 items)")


class SettingsUpdate(BaseModel):
    """Body of PATCH /api/settings (spec §5). Every field is optional: partial update.

    Fields left out (or null) are not changed.

    Attributes:
        layout: 1 or 2. Must be a number: the string "2" is rejected with 422.
        rotate: Seconds between places, 2..60.
        poll: Seconds between Arduino polls, 5..300.
    """
    layout: Literal[1, 2] | None = None
    rotate: int | None = Field(default=None, ge=2, le=60)
    poll: int | None = Field(default=None, ge=5, le=300)


class PlaceIn(BaseModel):
    """Body of PUT /api/places/{position} (spec §4/§5), usually built from a search result.

    Attributes:
        label: What the OLED shows, 1..16 chars. The server stores it uppercase.
        query: What the admin typed in the search, e.g. "amsterdam"; at least 1 char.
        lat: Latitude in degrees, -90..90.
        lon: Longitude in degrees, -180..180.
        country: Two-letter country code, e.g. "NL".
    """
    label: str = Field(..., min_length=1, max_length=16)
    query: str = Field(..., min_length=1)
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    country: str = Field(..., min_length=2, max_length=2)


class DeviceIn(BaseModel):
    """Body of POST /api/devices.

    Attributes:
        name: Human label for the device, 1..32 chars, e.g. "desk-clock".
    """
    name: str = Field(..., min_length=1, max_length=32)


class DeviceOut(BaseModel):
    """A device as returned by GET /api/devices.

    Deliberately has no ``key_hash``: with ``response_model=DeviceOut`` FastAPI drops
    every field that isn't listed here, so the hash never leaves the server.

    Attributes:
        id: Device id, used in DELETE /api/devices/{id}.
        name: Human label.
        created_at: UTC creation time.
        last_seen_at: UTC time of the last accepted request; None if never seen.
        revoked: True if the key no longer works.
    """
    id: int
    name: str
    created_at: datetime
    last_seen_at: datetime | None
    revoked: bool


class DeviceCreated(DeviceOut):    # ← inherits every field of DeviceOut
    """Response of POST /api/devices: every ``DeviceOut`` field plus the plain key.

    Attributes:
        key: The new device key. This is the only time it is ever shown; the server
            keeps only its SHA-256 hash, so a lost key means creating a new device.
    """
    key: str
