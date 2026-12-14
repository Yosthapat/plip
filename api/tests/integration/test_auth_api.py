from collections.abc import Iterator

import httpx
import pytest
import respx

from app.auth.const import GOOGLE_CERTS_URL
from app.auth.generator import clear_certs_cache
from app.config import Settings
from tests.google_tokens import CLIENT_ID, id_token, jwks
from tests.integration.conftest import ClientFactory

pytestmark = pytest.mark.ii


@pytest.fixture(autouse=True)
def fresh_certs() -> Iterator[None]:
    clear_certs_cache()
    yield
    clear_certs_cache()


async def test_config_exposes_client_id_and_dev_login(make_client: ClientFactory) -> None:
    client = await make_client()
    response = await client.get("/api/v1/auth/config")
    assert response.json() == {"google_client_id": CLIENT_ID, "dev_login": True}


async def test_signed_out_gets_401_unauthorized(make_client: ClientFactory) -> None:
    client = await make_client()
    for path in ("/api/v1/me", "/api/v1/trips"):
        response = await client.get(path)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"


async def test_dev_login_me_and_logout(make_client: ClientFactory) -> None:
    client = await make_client("ploy@example.com", "Ploy")
    me = (await client.get("/api/v1/me")).json()
    assert me["display_name"] == "Ploy"
    assert me["initial"] == "P"

    assert (await client.post("/api/v1/auth/logout")).status_code == 204
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_dev_login_is_off_outside_dev(make_client: ClientFactory, settings: Settings) -> None:
    settings.app_env = "prod"
    client = await make_client()
    response = await client.post("/api/v1/auth/dev-login", json={"email": "x@example.com"})
    assert response.status_code == 404


@respx.mock
async def test_google_sign_in_creates_user_once(make_client: ClientFactory) -> None:
    respx.get(GOOGLE_CERTS_URL).mock(return_value=httpx.Response(200, json=jwks()))
    client = await make_client()

    first = await client.post("/api/v1/auth/google", json={"credential": id_token()})
    second = await client.post("/api/v1/auth/google", json={"credential": id_token(name="Someone else")})

    assert first.status_code == 200
    assert first.json()["email"] == "mint@example.com"
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["display_name"] == "Mint"
    assert (await client.get("/api/v1/me")).json()["email"] == "mint@example.com"


@respx.mock
async def test_google_token_for_another_app_is_refused(make_client: ClientFactory) -> None:
    respx.get(GOOGLE_CERTS_URL).mock(return_value=httpx.Response(200, json=jwks()))
    client = await make_client()
    response = await client.post("/api/v1/auth/google", json={"credential": id_token(aud="other-app")})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
