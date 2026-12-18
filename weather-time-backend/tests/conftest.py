import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

from app.main import app
from app.db import get_session
from app.models import DisplaySettings

from app.weather import _cache


@pytest.fixture
def session():
    # TODO 1: engine = create_engine("sqlite://",
    #                                connect_args={"check_same_thread": False},
    #                                poolclass=StaticPool)
    #         "sqlite://" with no file = database in RAM, gone after the test
    # TODO 2: SQLModel.metadata.create_all(engine)       ← tables in the TEST db
    # TODO 3: with Session(engine) as session:
    #             session.add(DisplaySettings(id=1))     ← seed, like your db.py
    #             session.commit()
    #             yield session                           ← the test runs here
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},poolclass=StaticPool)
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DisplaySettings(id=1))
        session.commit()
        yield session

@pytest.fixture
def client(session):
    # TODO 4: def get_session_override():
    #             return session
    # TODO 5: app.dependency_overrides[get_session] = get_session_override
    #         ("when a route asks for get_session, use mine instead")
    # TODO 6: yield TestClient(app)
    # TODO 7: app.dependency_overrides.clear()           ← undo the swap after the test
    def get_session_override():
        return session
    app.dependency_overrides[get_session] = get_session_override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)       # autouse = runs for EVERY test, without being asked
def clear_weather_cache():
    # TODO: empty _cache before the test   (hint: dicts have a .clear() method)
    _cache.clear()
    yield

