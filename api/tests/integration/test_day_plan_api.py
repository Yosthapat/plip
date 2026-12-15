import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Reaction, TripMember, User
from app.trips.const import MemberRole
from tests.integration.conftest import ClientFactory
from tests.integration.test_trips_api import create_japan

pytestmark = pytest.mark.ii


def stop(time: str, name: str, lat: float = 35.7148, lng: float = 139.7967, category: str = "sight") -> dict[str, Any]:
    return {"time": time, "name": name, "category": category, "lat": lat, "lng": lng}


async def first_day(client: AsyncClient) -> tuple[dict[str, Any], str]:
    trip = await create_japan(client)
    days = (await client.get(f"/api/v1/trips/{trip['id']}/days")).json()
    assert [d["day_index"] for d in days] == list(range(8))
    return trip, str(days[0]["id"])


async def add(client: AsyncClient, day_id: str, body: dict[str, Any]) -> dict[str, Any]:
    response = await client.post(f"/api/v1/days/{day_id}/stops", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


def names(day: dict[str, Any]) -> list[str]:
    return [s["name"] for s in day["stops"]]


async def test_stops_are_sorted_by_time_and_survive_a_reload(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)

    await add(client, day_id, stop("13:00", "Lunch", category="food"))
    await add(client, day_id, stop("09:00", "Senso-ji"))
    day = await add(client, day_id, stop("10:00", "Skytree", 35.7101, 139.8107, "view"))
    assert names(day) == ["Senso-ji", "Skytree", "Lunch"]
    assert [s["time"] for s in day["stops"]] == ["09:00", "10:00", "13:00"]

    reloaded = (await client.get(f"/api/v1/days/{day_id}")).json()
    assert names(reloaded) == ["Senso-ji", "Skytree", "Lunch"]
    assert len(reloaded["gaps"]) == 2
    assert reloaded["gaps"][0]["mode"] == "walk"
    assert reloaded["distance_label"].endswith("km in straight lines")
    assert reloaded["can_edit"] is True

    # Editing a time moves the stop.
    lunch = reloaded["stops"][2]
    edited = (await client.patch(f"/api/v1/stops/{lunch['id']}", json={"time": "08:00"})).json()
    assert names(edited) == ["Lunch", "Senso-ji", "Skytree"]

    summary = (await client.get(f"/api/v1/trips/{(await client.get(f'/api/v1/days/{day_id}')).json()['trip_id']}/days")).json()
    assert summary[0]["stop_count"] == 3


async def test_drag_changes_the_time_and_the_order_survives(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)
    await add(client, day_id, stop("10:00", "A"))
    await add(client, day_id, stop("13:00", "B"))
    day = await add(client, day_id, stop("15:00", "C"))
    a, b, c = (s["id"] for s in day["stops"])

    # Drag C between A and B.
    response = await client.put(
        f"/api/v1/days/{day_id}/stops/order", json={"stop_ids": [a, c, b], "moved_stop_id": c}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["retimed"] == [{"stop_id": c, "name": "C", "time": "11:30"}]
    assert names(body["day"]) == ["A", "C", "B"]

    reloaded = (await client.get(f"/api/v1/days/{day_id}")).json()
    assert [(s["name"], s["time"]) for s in reloaded["stops"]] == [("A", "10:00"), ("C", "11:30"), ("B", "13:00")]


async def test_same_time_stops_keep_the_dragged_order(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)
    await add(client, day_id, stop("10:00", "A"))
    day = await add(client, day_id, stop("10:00", "B"))
    a, b = (s["id"] for s in day["stops"])

    body = (await client.put(f"/api/v1/days/{day_id}/stops/order", json={"stop_ids": [b, a]})).json()
    assert body["retimed"] == []
    assert names((await client.get(f"/api/v1/days/{day_id}")).json()) == ["B", "A"]


async def test_order_must_name_every_stop_once(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)
    await add(client, day_id, stop("10:00", "A"))
    day = await add(client, day_id, stop("11:00", "B"))
    a = day["stops"][0]["id"]

    for stop_ids in ([a], [a, a], [a, str(uuid.uuid4())]):
        response = await client.put(f"/api/v1/days/{day_id}/stops/order", json={"stop_ids": stop_ids})
        assert response.status_code == 422, stop_ids
        assert response.json()["error"]["code"] == "validation"


async def test_delete_a_stop(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)
    day = await add(client, day_id, stop("10:00", "A"))
    response = await client.delete(f"/api/v1/stops/{day['stops'][0]['id']}")
    assert response.status_code == 200
    assert response.json()["stops"] == []
    assert response.json()["distance_km"] == 0


async def test_rename_a_day(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)
    renamed = (await client.patch(f"/api/v1/days/{day_id}", json={"title": "  Asakusa  "})).json()
    assert renamed["title"] == "Asakusa"
    cleared = (await client.patch(f"/api/v1/days/{day_id}", json={"title": ""})).json()
    assert cleared["title"] is None


async def test_bad_stop_is_a_validation_error(make_client: ClientFactory) -> None:
    client = await make_client("you@example.com")
    _, day_id = await first_day(client)
    for body in (stop("24:00", "A"), stop("9:00", "A"), {**stop("10:00", "A"), "category": "party"}):
        response = await client.post(f"/api/v1/days/{day_id}/stops", json=body)
        assert response.status_code == 422, body


async def test_one_reaction_per_user_and_tapping_again_clears_it(
    make_client: ClientFactory, session: AsyncSession
) -> None:
    you = await make_client("you@example.com")
    trip, day_id = await first_day(you)
    stop_id = (await add(you, day_id, stop("10:00", "A")))["stops"][0]["id"]
    target = {"target_type": "stop", "target_id": stop_id}

    first = await you.put("/api/v1/reactions", json={**target, "emoji": "smile"})
    assert first.json() == {**target, "count": 1, "my_reaction": "smile"}
    second = await you.put("/api/v1/reactions", json={**target, "emoji": "heart"})
    assert second.json()["count"] == 1
    assert second.json()["my_reaction"] == "heart"
    rows = await session.scalar(select(func.count()).select_from(Reaction))
    assert rows == 1

    # A friend reacts too.
    friend = await make_client("ploy@example.com")
    await friend.post(f"/api/v1/trips/join/{trip['invite_code']}")
    await friend.put("/api/v1/reactions", json={**target, "emoji": "smile"})
    day = (await you.get(f"/api/v1/days/{day_id}")).json()
    assert day["stops"][0]["reaction_count"] == 2
    assert day["stops"][0]["my_reaction"] == "heart"

    # Tapping again clears mine.
    cleared = await you.request("DELETE", "/api/v1/reactions", json=target)
    assert cleared.json() == {**target, "count": 1, "my_reaction": None}


async def test_reactions_respect_membership(make_client: ClientFactory, session: AsyncSession) -> None:
    owner = await make_client("you@example.com")
    trip, day_id = await first_day(owner)
    stop_id = (await add(owner, day_id, stop("10:00", "A")))["stops"][0]["id"]
    body = {"target_type": "stop", "target_id": stop_id, "emoji": "smile"}

    stranger = await make_client("stranger@example.com")
    response = await stranger.put("/api/v1/reactions", json=body)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_member"

    viewer = await make_client("viewer@example.com")
    viewer_id = await session.scalar(select(User.id).where(User.email == "viewer@example.com"))
    session.add(TripMember(trip_id=uuid.UUID(trip["id"]), user_id=viewer_id, role=MemberRole.VIEWER))
    await session.commit()
    for method in ("PUT", "DELETE"):
        response = await viewer.request(method, "/api/v1/reactions", json=body)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "read_only"

    missing = await owner.put("/api/v1/reactions", json={**body, "target_id": str(uuid.uuid4())})
    assert missing.status_code == 404
