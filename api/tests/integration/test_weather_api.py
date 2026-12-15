from datetime import date
from typing import Any

import httpx
import pytest
import respx
from httpx import AsyncClient

from app.weather import service as weather_service
from app.weather.cache import weather_cache
from app.weather.const import CACHE_TTL_SECONDS, OPEN_METEO_URL
from tests.integration.conftest import ClientFactory
from tests.integration.test_trips_api import create_japan
from tests.weather_fixtures import open_meteo_payload

pytestmark = pytest.mark.ii

# Japan runs 10–17 Dec 2026.
TODAY = date(2026, 12, 9)


@pytest.fixture
def today_is_9_dec(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(weather_service, "today_in", lambda _tz: TODAY)


async def japan_days(client: AsyncClient) -> list[dict[str, Any]]:
    trip = await create_japan(client)
    return list((await client.get(f"/api/v1/trips/{trip['id']}/days")).json())


@respx.mock
async def test_second_request_inside_3_hours_does_not_call_open_meteo(
    make_client: ClientFactory, today_is_9_dec: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = {"t": 1000.0}
    monkeypatch.setattr(weather_cache, "clock", lambda: now["t"])
    route = respx.get(OPEN_METEO_URL).mock(return_value=httpx.Response(200, json=open_meteo_payload(date(2026, 12, 10), 8)))
    client = await make_client("you@example.com")

    days = await japan_days(client)
    assert route.call_count == 1
    assert days[0]["weather"] == {
        "status": "ok", "icon": "sun", "label": "Clear", "place": "Tokyo",
        "high": 11, "low": 3, "rain_chance": 10, "sunset": "16:31",
    }

    day_id = days[2]["id"]
    await client.post(f"/api/v1/days/{day_id}/stops", json={"time": "10:00", "name": "Senso-ji", "category": "sight", "lat": 35.71, "lng": 139.79})
    detail = (await client.get(f"/api/v1/days/{day_id}")).json()
    assert detail["weather"]["status"] == "ok"
    assert detail["stops"][0]["temperature"] == 7
    assert route.call_count == 1

    now["t"] += CACHE_TTL_SECONDS + 1
    await client.get(f"/api/v1/days/{day_id}")
    assert route.call_count == 2


@respx.mock
async def test_more_than_16_days_ahead_says_forecast_closer_to_the_date(
    make_client: ClientFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(weather_service, "today_in", lambda _tz: date(2026, 11, 20))  # 10 Dec is 20 days ahead
    route = respx.get(OPEN_METEO_URL)
    client = await make_client("you@example.com")
    days = await japan_days(client)
    assert [d["weather"] for d in days] == [{"status": "too_far", "icon": None, "label": None, "place": None,
                                             "high": None, "low": None, "rain_chance": None, "sunset": None}] * 8
    detail = await client.get(f"/api/v1/days/{days[0]['id']}")
    assert detail.status_code == 200
    assert detail.json()["weather"]["status"] == "too_far"
    assert route.call_count == 0


@respx.mock
async def test_plan_still_loads_when_open_meteo_is_down(make_client: ClientFactory, today_is_9_dec: None) -> None:
    respx.get(OPEN_METEO_URL).mock(return_value=httpx.Response(500))
    client = await make_client("you@example.com")
    days = await japan_days(client)
    assert {d["weather"]["status"] for d in days} == {"unavailable"}

    day_id = days[0]["id"]
    added = await client.post(f"/api/v1/days/{day_id}/stops", json={"time": "10:00", "name": "A", "category": "sight", "lat": 35.7, "lng": 139.8})
    assert added.status_code == 201
    detail = (await client.get(f"/api/v1/days/{day_id}")).json()
    assert detail["weather"]["status"] == "unavailable"
    assert detail["stops"][0]["temperature"] is None
