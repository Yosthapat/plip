from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_SECRET_KEY = "dev-only-secret-change-me-0123456789abcdef"

# One .env at the repo root serves both api/ and web/.
ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    database_url: str = "postgresql+asyncpg://plip:plip@localhost:5432/plip"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Signs the session JWT. Set a long random value outside dev.
    secret_key: str = DEV_SECRET_KEY
    session_days: int = 30
    # OAuth client ID from Google Cloud Console (Web application). Empty: Google sign-in is off.
    google_client_id: str = ""

    # Nominatim asks for a User-Agent that identifies the app.
    nominatim_user_agent: str = "Plip/0.1 (trip planner)"

    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "plip"
    s3_secret_key: str = "plip-secret"
    s3_bucket: str = "plip-photos"
    s3_region: str = "auto"

    @property
    def is_dev(self) -> bool:
        return self.app_env == "dev"

    @property
    def cookie_secure(self) -> bool:
        return not self.is_dev

    def check_for_production(self) -> None:
        if not self.is_dev and (self.secret_key == DEV_SECRET_KEY or len(self.secret_key) < 32):
            raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters outside dev.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
