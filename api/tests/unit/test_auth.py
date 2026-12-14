import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx

from app.auth.const import AVATAR_COLORS, GOOGLE_CERTS_URL
from app.config import Settings
from app.auth.generator import (
    GoogleTokenError,
    GoogleUnavailableError,
    clear_certs_cache,
    verify_google_id_token,
)
from app.auth.service import (
    InvalidSessionError,
    avatar_color_for,
    display_name_for,
    initial_for,
    issue_session_token,
    read_session_token,
)
from tests.google_tokens import CLIENT_ID, id_token, jwks

pytestmark = pytest.mark.u

SECRET = "unit-test-secret-0123456789abcdef0123"


@pytest.fixture(autouse=True)
def fresh_certs() -> Iterator[None]:
    clear_certs_cache()
    yield
    clear_certs_cache()


def test_session_token_round_trip() -> None:
    user_id = uuid.uuid4()
    assert read_session_token(issue_session_token(user_id, SECRET, 30), SECRET) == user_id


def test_expired_or_tampered_session_is_rejected() -> None:
    old = issue_session_token(uuid.uuid4(), SECRET, 1, now=datetime.now(UTC) - timedelta(days=2))
    with pytest.raises(InvalidSessionError):
        read_session_token(old, SECRET)
    with pytest.raises(InvalidSessionError):
        read_session_token(issue_session_token(uuid.uuid4(), "another-secret-0123456789abcdef-0123", 1), SECRET)


def test_profile_defaults() -> None:
    assert display_name_for("ploy@example.com", None) == "ploy"
    assert display_name_for("ploy@example.com", "  Ploy  ") == "Ploy"
    assert initial_for("ploy") == "P"
    assert avatar_color_for("ploy@example.com") in AVATAR_COLORS
    assert avatar_color_for("ploy@example.com") == avatar_color_for("ploy@example.com")


@respx.mock
async def test_valid_google_token_gives_identity_and_keys_are_cached() -> None:
    route = respx.get(GOOGLE_CERTS_URL).mock(return_value=httpx.Response(200, json=jwks()))
    identity = await verify_google_id_token(id_token(), CLIENT_ID)
    await verify_google_id_token(id_token(), CLIENT_ID)
    assert identity.email == "mint@example.com"
    assert identity.name == "Mint"
    assert route.call_count == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "someone-else"},
        {"iss": "https://evil.example.com"},
        {"email_verified": False},
        {"exp": 1},
    ],
)
@respx.mock
async def test_bad_google_tokens_are_rejected(overrides: dict[str, object]) -> None:
    respx.get(GOOGLE_CERTS_URL).mock(return_value=httpx.Response(200, json=jwks()))
    with pytest.raises(GoogleTokenError):
        await verify_google_id_token(id_token(**overrides), CLIENT_ID)


async def test_garbage_token_is_rejected() -> None:
    with pytest.raises(GoogleTokenError):
        await verify_google_id_token("not-a-jwt", CLIENT_ID)


@respx.mock
async def test_google_down_is_reported_as_unavailable() -> None:
    respx.get(GOOGLE_CERTS_URL).mock(return_value=httpx.Response(503))
    with pytest.raises(GoogleUnavailableError):
        await verify_google_id_token(id_token(), CLIENT_ID)


def test_production_refuses_the_dev_secret() -> None:
    Settings(app_env="dev").check_for_production()
    Settings(app_env="prod", secret_key="x" * 40).check_for_production()
    with pytest.raises(RuntimeError):
        Settings(app_env="prod").check_for_production()
