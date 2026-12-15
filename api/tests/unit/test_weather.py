from datetime import date, time

import httpx
import pytest
import respx

from app.weather import service
from app.weather.cache import WeatherCache
from app.weather.const import CACHE_TTL_SECONDS, OPEN_METEO_URL, WeatherIcon, WeatherStatus, icon_for_code
from app.weather.generator import DayForecast, parse_forecast
from app.weather.service import DayWeather, stop_temperature, weather_for_dates, weather_out
from tests.weather_fixtures import open_meteo_payload

pytestmark = pytest.mark.u

TOKYO = (35.6762, 139.6503, "Asia/Tokyo")
TODAY = date(2026, 12, 9)


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(autouse=True)
def pinned_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service, "today_in", lambda _tz: TODAY)


@pytest.mark.parametrize(
    ("code", "icon"),
    [(0, WeatherIcon.SUN), (1, WeatherIcon.SUN), (2, WeatherIcon.PART), (3, WeatherIcon.CLOUD),
     (45, WeatherIcon.CLOUD), (48, WeatherIcon.CLOUD), (51, WeatherIcon.RAIN), (95, WeatherIcon.RAIN)],
)
def test_wmo_codes_map_to_four_icons(code: int, icon: WeatherIcon) -> None:
    assert icon_for_code(code) is icon


def test_parse_forecast() -> None:
    days = parse_forecast(open_meteo_payload(date(2026, 12, 10), 2))
    day = days[date(2026, 12, 10)]
    assert (day.code, day.high, day.low, day.rain_chance, day.sunset) == (0, 11.2, 2.8, 10, "16:31")
    assert day.hourly[14] == 11


def test_weather_out() -> None:
    forecast = DayForecast(code=2, high=11.4, low=2.6, rain_chance=10, sunset="16:31")
    out = weather_out(DayWeather(WeatherStatus.OK, forecast), "Tokyo")
    assert (out.icon, out.label, out.place, out.high, out.low, out.sunset) == (WeatherIcon.PART, "Partly cloudy", "Tokyo", 11, 3, "16:31")
    assert weather_out(DayWeather(WeatherStatus.TOO_FAR), "Tokyo").model_dump(exclude_none=True) == {"status": "too_far"}


def test_stop_temperature_uses_the_hour_or_the_curve() -> None:
    with_hours = DayWeather(WeatherStatus.OK, DayForecast(0, 11, 3, None, None, {9: 5.6}))
    assert stop_temperature(with_hours, time(9, 40)) == 6
    without = DayWeather(WeatherStatus.OK, DayForecast(0, 11, 3, None, None))
    assert stop_temperature(without, time(14, 0)) == 11  # peak
    assert stop_temperature(without, time(10, 0)) == 7  # 3 + 8 × 0.5
    assert stop_temperature(without, time(23, 0)) == 3  # floor
    assert stop_temperature(DayWeather(WeatherStatus.TOO_FAR), time(10, 0)) is None


@respx.mock
async def test_more_than_16_days_ahead_is_too_far_without_a_call() -> None:
    route = respx.get(OPEN_METEO_URL)
    result = await weather_for_dates(*TOKYO, [date(2026, 12, 26), date(2027, 1, 20)], WeatherCache())
    assert {w.status for w in result.values()} == {WeatherStatus.TOO_FAR}
    assert route.call_count == 0


@respx.mock
async def test_one_call_for_the_range_then_cached_for_3_hours() -> None:
    route = respx.get(OPEN_METEO_URL).mock(return_value=httpx.Response(200, json=open_meteo_payload(TODAY, 3)))
    clock = Clock()
    cache = WeatherCache(clock)
    dates = [date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11)]

    first = await weather_for_dates(*TOKYO, dates, cache)
    assert {w.status for w in first.values()} == {WeatherStatus.OK}
    assert route.call_count == 1
    params = route.calls[0].request.url.params
    assert (params["start_date"], params["end_date"], params["timezone"]) == ("2026-12-09", "2026-12-11", "Asia/Tokyo")

    clock.now += CACHE_TTL_SECONDS - 1
    await weather_for_dates(*TOKYO, dates, cache)
    assert route.call_count == 1
    clock.now += 2
    await weather_for_dates(*TOKYO, dates, cache)
    assert route.call_count == 2


@respx.mock
async def test_open_meteo_down_is_unavailable_and_backs_off() -> None:
    route = respx.get(OPEN_METEO_URL).mock(return_value=httpx.Response(503))
    cache = WeatherCache(Clock())
    result = await weather_for_dates(*TOKYO, [TODAY], cache)
    assert result[TODAY].status is WeatherStatus.UNAVAILABLE
    await weather_for_dates(*TOKYO, [TODAY], cache)
    assert route.call_count == 1  # no second try during the back-off


@respx.mock
async def test_timeout_is_unavailable() -> None:
    respx.get(OPEN_METEO_URL).mock(side_effect=httpx.ConnectTimeout("slow"))
    result = await weather_for_dates(*TOKYO, [TODAY], WeatherCache())
    assert result[TODAY].status is WeatherStatus.UNAVAILABLE
