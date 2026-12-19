"""Server configuration from environment variables and ``.env`` (spec §8).

Import the one shared instance everywhere: ``from app.config import settings``.
Secrets (``OWM_API_KEY``, ``JWT_SECRET``) live only in ``.env``, which is git-ignored;
``.env.example`` lists every variable with placeholder values.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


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
        owm_timeout_seconds: Hard total limit for one OWM weather call, in seconds.
            Default 2.0, below the Arduino's 3 s request timeout.
        owm_api_key: OpenWeatherMap API key. Secret. Required, not empty.
        jwt_secret: Key that signs login tokens (HS256). Secret; anyone who knows it can
            forge an admin token. Required, at least 32 characters.

    Raises:
        pydantic.ValidationError: When ``OWM_API_KEY`` or ``JWT_SECRET`` is missing,
            empty, or too short. The server then refuses to start ("fail fast") instead
            of starting healthy and failing on every request.

    Note:
        ``extra="ignore"`` means unknown keys in ``.env`` don't crash the server.
        Tests don't need a ``.env``: ``tests/conftest.py`` sets fake secrets first.
    """

    # hide_input_in_errors: a ValidationError must not print the (secret) value into the log.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str = "sqlite:///./data/display.db"
    weather_cache_seconds: int = 600
    device_auth_required: bool = True
    jwt_expire_minutes: int = 60
    # Timeout budget: total wait for OWM per call. Must stay well under the Arduino's
    # HTTP_TIMEOUT_MS (3000 ms, firmware_arduino/include/config.h), or stale data arrives too late.
    owm_timeout_seconds: float = 2.0
    # No default = required: if missing, Settings() raises at startup (fail fast).
    # min_length also rejects an empty value like "JWT_SECRET=" in .env.
    owm_api_key: str = Field(min_length=1)
    jwt_secret: str = Field(min_length=32)  # 32+ chars; also rejects the .env.example placeholder


# This is a singleton pattern: there is only one Settings instance in the whole app.
settings = Settings()
