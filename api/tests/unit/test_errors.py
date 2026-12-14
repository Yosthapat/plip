import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.errors import AppError, ErrorCode, register_error_handlers

pytestmark = pytest.mark.u


def test_error_codes_match_plan() -> None:
    assert {c.value for c in ErrorCode} == {
        "unauthorized",
        "not_member",
        "read_only",
        "not_found",
        "validation",
        "upstream_unavailable",
    }


async def test_app_error_is_rendered_in_error_shape() -> None:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/boom")
    async def boom() -> None:
        raise AppError(ErrorCode.READ_ONLY, "Viewers can't edit this trip.")

    @app.get("/typed")
    async def typed(n: int) -> int:
        return n

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        boom_response = await client.get("/boom")
        typed_response = await client.get("/typed", params={"n": "abc"})

    assert boom_response.status_code == 403
    assert boom_response.json() == {
        "error": {"code": "read_only", "message": "Viewers can't edit this trip."}
    }
    assert typed_response.status_code == 422
    assert typed_response.json()["error"]["code"] == "validation"
