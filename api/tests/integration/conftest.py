import os
from datetime import date
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.db import get_session
from app.main import create_app
from app.weather import service as weather_service
from app.weather.cache import weather_cache
from tests.google_tokens import CLIENT_ID

API_ROOT = Path(__file__).resolve().parents[2]
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://plip:plip@localhost:5432/plip_test"
)
TABLES = "share_cards, reactions, feelings, photos, stops, days, trip_members, trips, users"

ClientFactory = Callable[..., Awaitable[AsyncClient]]


@pytest.fixture(scope="session")
def migrated_db() -> Iterator[str]:
    """Rebuild the test database from the migrations once per test session."""
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(API_ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    yield TEST_DATABASE_URL


@pytest.fixture
async def sessionmaker(migrated_db: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(migrated_db)
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {TABLES} CASCADE"))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def session(sessionmaker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as s:
        yield s


@pytest.fixture(autouse=True)
def far_from_trips(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """By default "today" is long before the test trips, so no test reaches Open-Meteo.
    Weather tests pin their own date and mock the call."""
    monkeypatch.setattr(weather_service, "today_in", lambda _tz: date(2026, 1, 1))
    weather_cache.clear()
    yield
    weather_cache.clear()


@pytest.fixture
def settings(migrated_db: str) -> Settings:
    return Settings(app_env="dev", database_url=migrated_db, google_client_id=CLIENT_ID)


@pytest.fixture
def app(sessionmaker: async_sessionmaker[AsyncSession], settings: Settings) -> FastAPI:
    application = create_app()

    async def _session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as s:
            yield s

    application.dependency_overrides[get_session] = _session
    application.dependency_overrides[get_settings] = lambda: settings
    return application


@pytest.fixture
async def make_client(app: FastAPI) -> AsyncIterator[ClientFactory]:
    """make_client() is signed out; make_client("ploy@example.com") signs in through dev-login."""
    clients: list[AsyncClient] = []

    async def factory(email: str | None = None, name: str | None = None) -> AsyncClient:
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        if email is not None:
            response = await client.post(
                "/api/v1/auth/dev-login", json={"email": email, "display_name": name}
            )
            assert response.status_code == 200, response.text
        return client

    yield factory
    for client in clients:
        await client.aclose()
