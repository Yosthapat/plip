"""Open-Meteo forecast calls. Free, no key."""

from dataclasses import dataclass, field
from datetime import date
from typing import Any

import httpx

from app.weather.const import DAILY_FIELDS, HOURLY_FIELDS, HTTP_TIMEOUT_SECONDS, OPEN_METEO_URL


class WeatherUnavailableError(Exception):
    pass


@dataclass(frozen=True)
class DayForecast:
    code: int
    high: float
    low: float
    rain_chance: int | None
    # "HH:MM", local to the trip
    sunset: str | None
    # local hour (0–23) → °C
    hourly: dict[int, float] = field(default_factory=dict)


def _at(values: Any, index: int) -> Any:
    return values[index] if isinstance(values, list) and index < len(values) else None


def parse_forecast(payload: Any) -> dict[date, DayForecast]:
    daily = payload.get("daily") if isinstance(payload, dict) else None
    if not isinstance(daily, dict) or not isinstance(daily.get("time"), list):
        raise WeatherUnavailableError("No daily data")

    hourly: dict[date, dict[int, float]] = {}
    hourly_block = payload.get("hourly")
    if isinstance(hourly_block, dict) and isinstance(hourly_block.get("time"), list):
        for stamp, temp in zip(hourly_block["time"], hourly_block.get("temperature_2m") or [], strict=False):
            if isinstance(stamp, str) and isinstance(temp, int | float):
                try:
                    hourly.setdefault(date.fromisoformat(stamp[:10]), {})[int(stamp[11:13])] = float(temp)
                except ValueError:
                    continue

    days: dict[date, DayForecast] = {}
    for i, stamp in enumerate(daily["time"]):
        code = _at(daily.get("weather_code"), i)
        high = _at(daily.get("temperature_2m_max"), i)
        low = _at(daily.get("temperature_2m_min"), i)
        if not isinstance(stamp, str) or not isinstance(code, int | float):
            continue
        if not isinstance(high, int | float) or not isinstance(low, int | float):
            continue
        try:
            day = date.fromisoformat(stamp)
        except ValueError:
            continue
        rain = _at(daily.get("precipitation_probability_max"), i)
        sunset = _at(daily.get("sunset"), i)
        days[day] = DayForecast(
            code=int(code),
            high=float(high),
            low=float(low),
            rain_chance=int(rain) if isinstance(rain, int | float) else None,
            sunset=sunset[11:16] if isinstance(sunset, str) and len(sunset) >= 16 else None,
            hourly=hourly.get(day, {}),
        )
    return days


async def fetch_forecast(lat: float, lng: float, timezone: str, start: date, end: date) -> dict[date, DayForecast]:
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lng,
        "timezone": timezone,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": DAILY_FIELDS,
        "hourly": HOURLY_FIELDS,
    }
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            response = await client.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise WeatherUnavailableError(str(exc)) from exc
    return parse_forecast(payload)
