import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Day, TripMember, User
from app.trips.const import MemberRole
from tests.integration.conftest import ClientFactory

pytestmark = pytest.mark.ii

JAPAN = {
    "title": "Japan",
    "country": "Japan",
    "base_city": "Tokyo",
    "base_lat": 35.6762,
    "base_lng": 139.6503,
    "start_date": "2026-12-10",
    "end_date": "2026-12-17",
}
SCOPE_KEYS = ("{trip_id}", "{day_id}", "{stop_id}")
STOP = {"time": "10:00", "name": "Senso-ji", "category": "sight", "lat": 35.7148, "lng": 139.7967}


def write_body(method: str, path: str, ids: dict[str, str]) -> dict[str, Any] | None:
    """A valid body for each write, so only access control can refuse it."""
    if method not in {"POST", "PUT", "PATCH"}:
        return None
    if path.endswith("/stops/order"):
        return {"stop_ids": [ids["{stop_id}"]]}
    if path.endswith("/stops"):
        return STOP
    if "{stop_id}" in path:
        return {"name": "Renamed"}
    return {"title": "Renamed"}


def trip_scoped_routes(app: FastAPI) -> list[tuple[str, str]]:
    """Every (method, path) in the API whose path names a trip, or a day or stop in one."""
    paths: dict[str, dict[str, Any]] = app.openapi()["paths"]
    found = [
        (method.upper(), path)
        for path, operations in paths.items()
        if any(key in path for key in SCOPE_KEYS)
        for method in operations
    ]
    assert len(found) >= 10
    return found


async def call(client: AsyncClient, method: str, path: str, ids: dict[str, str]) -> Any:
    url = path
    for key, value in ids.items():
        url = url.replace(key, value)
    return await client.request(method, url, json=write_body(method, path, ids))


async def trip_ids(client: AsyncClient, trip: dict[str, Any]) -> dict[str, str]:
    """Ids for the trip, its first day and a stop on that day."""
    days = (await client.get(f"/api/v1/trips/{trip['id']}/days")).json()
    day_id = days[0]["id"]
    added = await client.post(f"/api/v1/days/{day_id}/stops", json=STOP)
    assert added.status_code == 201, added.text
    return {"{trip_id}": trip["id"], "{day_id}": day_id, "{stop_id}": added.json()["stops"][0]["id"]}


async def create_japan(client: AsyncClient) -> dict[str, Any]:
    response = await client.post("/api/v1/trips", json=JAPAN)
    assert response.status_code == 201, response.text
    return dict(response.json())


async def test_10_to_17_dec_gets_8_days(make_client: ClientFactory, session: AsyncSession) -> None:
    owner = await make_client("you@example.com", "You")
    trip = await create_japan(owner)

    assert trip["day_count"] == 8
    assert trip["timezone"] == "Asia/Tokyo"
    assert trip["my_role"] == "owner"
    assert len(trip["invite_code"]) == 10

    days = (
        await session.scalars(select(Day).where(Day.trip_id == uuid.UUID(trip["id"])).order_by(Day.day_index))
    ).all()
    assert [d.day_index for d in days] == list(range(8))
    assert [d.date.isoformat() for d in days] == [f"2026-12-{n}" for n in range(10, 18)]


async def test_non_member_gets_not_member_on_every_trip_route(app: FastAPI, make_client: ClientFactory) -> None:
    owner = await make_client("you@example.com")
    stranger = await make_client("stranger@example.com")
    trip = await create_japan(owner)
    ids = await trip_ids(owner, trip)

    for method, path in trip_scoped_routes(app):
        response = await call(stranger, method, path, ids)
        assert response.status_code == 403, (method, path, response.text)
        assert response.json()["error"]["code"] == "not_member", (method, path)

    # The owner's trip is untouched.
    assert (await owner.get(f"/api/v1/trips/{trip['id']}")).json()["title"] == "Japan"


async def test_viewer_gets_read_only_on_every_write(
    app: FastAPI, make_client: ClientFactory, session: AsyncSession
) -> None:
    owner = await make_client("you@example.com")
    viewer = await make_client("viewer@example.com")
    trip = await create_japan(owner)
    ids = await trip_ids(owner, trip)
    viewer_id = await session.scalar(select(User.id).where(User.email == "viewer@example.com"))
    session.add(TripMember(trip_id=uuid.UUID(trip["id"]), user_id=viewer_id, role=MemberRole.VIEWER))
    await session.commit()

    writes = [(m, p) for m, p in trip_scoped_routes(app) if m not in {"GET", "HEAD", "OPTIONS"}]
    assert writes
    for method, path in writes:
        response = await call(viewer, method, path, ids)
        assert response.status_code == 403, (method, path, response.text)
        assert response.json()["error"]["code"] == "read_only", (method, path)

    read = await viewer.get(f"/api/v1/trips/{trip['id']}")
    assert read.status_code == 200
    assert read.json()["my_role"] == "viewer"


async def test_missing_trip_is_not_found(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    response = await client.get(f"/api/v1/trips/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


async def test_invite_preview_join_and_list(make_client: ClientFactory) -> None:
    owner = await make_client("you@example.com", "You")
    trip = await create_japan(owner)
    code = trip["invite_code"]

    signed_out = await make_client()
    preview = await signed_out.get(f"/api/v1/trips/join/{code}")
    assert preview.status_code == 200
    assert preview.json()["title"] == "Japan"
    assert preview.json()["day_count"] == 8
    assert [m["display_name"] for m in preview.json()["members"]] == ["You"]
    assert "invite_code" not in preview.json()
    assert (await signed_out.post(f"/api/v1/trips/join/{code}")).status_code == 401

    ploy = await make_client("ploy@example.com", "Ploy")
    joined = await ploy.post(f"/api/v1/trips/join/{code}")
    again = await ploy.post(f"/api/v1/trips/join/{code}")
    assert joined.json()["my_role"] == "editor"
    assert again.json()["my_role"] == "editor"
    assert [m["display_name"] for m in again.json()["members"]] == ["You", "Ploy"]

    mine = (await ploy.get("/api/v1/trips")).json()
    assert [t["id"] for t in mine] == [trip["id"]]

    bad = await ploy.get("/api/v1/trips/join/nope123456")
    assert bad.status_code == 404


async def test_editor_can_edit_but_only_owner_deletes(make_client: ClientFactory, session: AsyncSession) -> None:
    owner = await make_client("you@example.com")
    editor = await make_client("ploy@example.com")
    trip = await create_japan(owner)
    await editor.post(f"/api/v1/trips/join/{trip['invite_code']}")

    edited = await editor.patch(
        f"/api/v1/trips/{trip['id']}", json={"base_city": "Bangkok", "base_lat": 13.7563, "base_lng": 100.5018}
    )
    assert edited.status_code == 200
    assert edited.json()["timezone"] == "Asia/Bangkok"

    refused = await editor.delete(f"/api/v1/trips/{trip['id']}")
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "read_only"

    assert (await owner.delete(f"/api/v1/trips/{trip['id']}")).status_code == 204
    assert (await owner.get(f"/api/v1/trips/{trip['id']}")).status_code == 404
    assert await session.scalar(select(Day.id).where(Day.trip_id == uuid.UUID(trip["id"]))) is None


async def test_bad_dates_are_a_validation_error(make_client: ClientFactory) -> None:
    owner = await make_client("you@example.com")
    response = await owner.post("/api/v1/trips", json={**JAPAN, "end_date": "2026-12-01"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation"
