"""Database engine, startup table creation, and the per-request session dependency.

Routes get a database session by declaring a parameter of type ``SessionDep``.
Tests replace ``get_session`` with an in-memory database via
``app.dependency_overrides`` (see tests/conftest.py).
"""
from sqlmodel import SQLModel, create_engine
from app.config import settings
from app.models import DisplaySettings
from typing import Annotated
from fastapi import Depends
from sqlmodel import Session
import app.models  # noqa: F401  (we need to import it so SQLModel knows about the tables)
import pathlib


# One engine for the whole app. SQLite normally refuses to be used from more than one
# thread; FastAPI may run requests in several threads, so that check is switched off.
engine = create_engine(url=settings.database_url, connect_args={"check_same_thread": False})


def create_db_and_tables() -> None:
    """Create the data folder, any missing tables, and the settings row.

    Called at server startup (``lifespan`` in main.py) and by the create-admin CLI.
    Safe to call again: existing tables and rows are left alone.

    Note:
        ``create_all`` only creates tables that don't exist yet. It never adds a new
        column to an existing table; that needs an ALTER TABLE or a migration tool.

        The folder created is ``data/`` relative to the current working directory, not
        the folder in ``DATABASE_URL``. They match only when the server is started
        from ``weather-time-backend/`` with the default URL.
    """
    # This pathlib will create the "data" folder if it doesn't exist, and then create the database tables.
    pathlib.Path("data").mkdir(exist_ok=True)
    SQLModel.metadata.create_all(engine)
    # This code ensures that there is always a row in the DisplaySettings table with id=1. If it doesn't exist, it creates one with default values.
    session = Session(engine)
    if session.get(DisplaySettings, 1) is None:
        session.add(DisplaySettings(id=1))
        session.commit()
    session.close()


def get_session():
    """FastAPI dependency: open one database session per request.

    Yields:
        A ``Session`` on the shared engine. It is closed automatically after the
        route returns, even if the route raised.
    """
    # This code helps FastAPI inject a database session into a route function.
    # It creates a session, yields it to the route, and then closes it after the route is done.
    with Session(engine) as session:
        yield session


# short form for the type of a route parameter that is a database session type
SessionDep = Annotated[Session, Depends(get_session)]
