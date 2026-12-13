# This file for creating the database tables. SQLModel is a library that combines SQLAlchemy and Pydantic, allowing you to define database models that can also be used for data validation and serialization.
from sqlmodel import SQLModel, Field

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

