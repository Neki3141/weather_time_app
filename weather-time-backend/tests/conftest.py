import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

#database models
from app.main import app
from app.db import get_session
from app.models import DisplaySettings, Device

# cache module
from app.weather import _cache

# Auth models
from app.models import User
from app.security import get_current_user, require_device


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


@pytest.fixture(autouse=True)       # autouse = runs for EVERY test, without being asked
def clear_weather_cache():
    # TODO: empty _cache before the test   (hint: dicts have a .clear() method)
    _cache.clear()
    yield

@pytest.fixture
def client(session):
    
    def get_session_override():
        return session


    #  It's never saved and never checked, it just "is" the logged-in user.
    def get_current_user_override():
        return User(username="testuser", password_hash="dummyhash") 
    app.dependency_overrides[get_session] = get_session_override
    # This line registers the override for get_current_user, so that it returns a dummy user for testing purposes. 
    # This allows tests to bypass authentication and focus on testing other functionality.
    app.dependency_overrides[get_current_user] = get_current_user_override

    def require_device_override():
        # This override is used to bypass the device authentication check during testing.
        # It returns a dummy device object, allowing tests to proceed without requiring a valid device key.
        return Device(name="testdevice", key_hash="dummyhash", revoked=False)
    app.dependency_overrides[require_device] = require_device_override

    yield TestClient(app)
    app.dependency_overrides.clear()