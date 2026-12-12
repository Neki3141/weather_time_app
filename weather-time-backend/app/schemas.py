from typing import Literal
from pydantic import BaseModel, Field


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
