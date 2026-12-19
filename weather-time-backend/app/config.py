"""Server configuration from environment variables and ``.env`` (spec §8).

Import the one shared instance everywhere: ``from app.config import settings``.
Secrets (``OWM_API_KEY``, ``JWT_SECRET``) live only in ``.env``, which is git-ignored;
``.env.example`` lists every variable with placeholder values.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Server configuration, read from env vars and ``.env`` (spec §8).

    pydantic-settings matches each lowercase field to its uppercase variable
    (``DATABASE_URL`` -> ``database_url``) and converts the text to the field's type.
    A real environment variable wins over the same key in ``.env``.

    Attributes:
        database_url: SQLAlchemy URL of the SQLite file. Default "sqlite:///./data/display.db"
            (relative to the folder the server is started from).
        weather_cache_seconds: How long fetched weather counts as fresh, in seconds.
            Default 600.
        device_auth_required: True: GET /api/display needs a valid ``X-Device-Key``
            (or an admin JWT). False: migration mode, unknown callers are let in too.
        jwt_expire_minutes: Lifetime of a login token, in minutes. Default 60.
        owm_api_key: OpenWeatherMap API key. Secret.
        jwt_secret: Key that signs login tokens (HS256). Secret; anyone who knows it can
            forge an admin token. Must not be empty (PyJWT refuses an empty key).

    Note:
        ``extra="ignore"`` means unknown keys in ``.env`` don't crash the server.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/display.db"
    weather_cache_seconds: int = 600
    device_auth_required: bool = True
    jwt_expire_minutes: int = 60
    owm_api_key: str = ""
    jwt_secret: str = ""


# The one Settings instance for the whole app (singleton), read once at import time.
settings = Settings()
