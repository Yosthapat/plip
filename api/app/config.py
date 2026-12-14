from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# One .env at the repo root serves both api/ and web/.
ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    database_url: str = "postgresql+asyncpg://plip:plip@localhost:5432/plip"
    cors_origins: list[str] = ["http://localhost:5173"]

    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "plip"
    s3_secret_key: str = "plip-secret"
    s3_bucket: str = "plip-photos"
    s3_region: str = "auto"


@lru_cache
def get_settings() -> Settings:
    return Settings()
