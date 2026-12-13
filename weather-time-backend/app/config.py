from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Server configuration, read from env vars and .env (spec §8)."""

    # TODO: tell pydantic-settings to also read the file ".env"
    #   hint: model_config = SettingsConfigDict(env_file=..., extra="ignore")
    #   (extra="ignore" = don't crash on unknown keys in .env)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # TODO: one field per row of spec §8, with a type and a default.
    #   Field names are lowercase; pydantic-settings matches DATABASE_URL -> database_url.
    #   - database_url: str            default "sqlite:///./data/display.db"
    #   - weather_cache_seconds: int   default 600
    #   - device_auth_required: bool   default True
    #   - jwt_expire_minutes: int      default 60
    #   - owm_api_key: str             default ""   (we need it in Lesson 3)
    #   - jwt_secret: str              default ""   (we need it in Lesson 4)
    database_url: str = "sqlite:///./data/display.db"
    weather_cache_seconds: int = 600
    device_auth_required: bool = True
    jwt_expire_minutes: int = 60
    owm_api_key: str = ""
    jwt_secret: str = ""

# TODO: create ONE instance here, so other files can do:
#   from app.config import settings
# This is a singleton pattern: there is only one Settings instance in the whole app.
settings = Settings()