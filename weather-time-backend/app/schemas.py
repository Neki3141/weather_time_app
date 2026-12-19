from typing import Literal
from pydantic import BaseModel, Field
from datetime import datetime   

# This is like create struct in C
class Place(BaseModel):
    """One city on the display. Field names must match contract v1 exactly."""
    # TODO status: str
    city: str = Field(..., min_length=1, max_length=16)
    tz: int = Field(..., description="UTC offset in seconds")
    temp: int = Field(..., description="Temperature in °C")
    hi: int = Field(..., description="High temperature in °C")
    lo: int = Field(..., description="Low temperature in °C")
    hum: int = Field(..., ge=0, le=100, description="Humidity in %")
    icon: str = Field(..., description="Weather icon")
    status: str = Field(..., description="Weather status")


class DisplayPayload(BaseModel):
    """What GET /api/display returns (contract v1)."""
    # Literal is used to specify that the value must be exactly 1 for v, and either 1 or 2 for layout. The other fields have constraints specified using Field.
    v: Literal[1] = Field(..., description="Contract version (always 1)")
    layout: Literal[1, 2] = Field(..., description="Layout (1 or 2)")
    rotate: int = Field(..., ge=2, le=60, description="Rotation interval in seconds")
    poll: int = Field(..., ge=5, le=300, description="Polling interval in seconds")
    utc: int = Field(..., description="Current UTC time in unix seconds")
    places: list[Place] = Field(..., min_length=1, max_length=2, description="List of places (1 or 2 items)")


class SettingsUpdate(BaseModel):
    """Body of PATCH /api/settings. Every field optional = partial update. Spec §5."""
    layout: Literal[1, 2] | None = None
    rotate: int | None = Field(default=None, ge=2, le=60)
    poll: int | None = Field(default=None, ge=5, le=300)


class PlaceIn(BaseModel):
    """Body of PUT /api/places/{position}. Spec §4/§5."""
    # TODO label:   str, 1..16 chars            (what the OLED shows)
    # TODO query:   str, at least 1 char        (what you typed, e.g. "amsterdam")
    # TODO lat:     float, -90..90
    # TODO lon:     float, -180..180
    # TODO country: str, exactly 2 chars        (e.g. "NL")   hint: min_length=2, max_length=2
    label: str = Field(..., min_length=1, max_length=16)
    query: str = Field(..., min_length=1)
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    country: str = Field(..., min_length=2, max_length=2)


class DeviceIn(BaseModel):
    # TODO name: str, 1–32 chars   hint: Field(min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=32)
    ...

class DeviceOut(BaseModel):
    # TODO id: int, name: str, created_at: datetime,
    #      last_seen_at: datetime | None, revoked: bool
    #      (NO key_hash!)
    id: int
    name: str
    created_at: datetime
    last_seen_at: datetime | None
    revoked: bool
    ...

class DeviceCreated(DeviceOut):    # ← inherits every field of DeviceOut
    # TODO key: str
    key: str