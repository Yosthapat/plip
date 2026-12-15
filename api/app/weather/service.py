import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.weather.cache import WeatherCache, place_key, weather_cache
from app.weather.const import FORECAST_DAYS, ICON_LABELS, PAST_DAYS, PEAK_HOUR, SPREAD_HOURS, WeatherStatus, icon_for_code
from app.weather.generator import DayForecast, WeatherUnavailableError, fetch_forecast
from app.weather.handler import WeatherOut


def _today_in(timezone: str) -> date:
    try:
        return datetime.now(ZoneInfo(timezone)).date()
    except (KeyError, ValueError):
        return datetime.now().date()


# Tests replace this to pin "today".
today_in: Callable[[str], date] = _today_in

_fetch_lock = asyncio.Lock()


@dataclass(frozen=True)
class DayWeather:
    status: WeatherStatus
    forecast: DayForecast | None = None


async def weather_for_dates(
    lat: float, lng: float, timezone: str, dates: Iterable[date], cache: WeatherCache = weather_cache
) -> dict[date, DayWeather]:
    """Forecasts for the dates, from the cache or one Open-Meteo call. Never raises."""
    today = today_in(timezone)
    first, last = today - timedelta(days=PAST_DAYS), today + timedelta(days=FORECAST_DAYS - 1)
    place = place_key(lat, lng)

    result: dict[date, DayWeather] = {}
    wanted: list[date] = []
    for day in sorted(set(dates)):
        if day > last:
            result[day] = DayWeather(WeatherStatus.TOO_FAR)
        elif day < first:
            result[day] = DayWeather(WeatherStatus.UNAVAILABLE)
        else:
            wanted.append(day)

    async with _fetch_lock:
        missing = [d for d in wanted if cache.get(place, d) is None]
        if missing and not cache.recently_failed(place):
            try:
                cache.put(place, await fetch_forecast(lat, lng, timezone, missing[0], missing[-1]))
            except WeatherUnavailableError:
                cache.mark_failed(place)

    for day in wanted:
        forecast = cache.get(place, day)
        result[day] = DayWeather(WeatherStatus.OK, forecast) if forecast else DayWeather(WeatherStatus.UNAVAILABLE)
    return result


def weather_out(weather: DayWeather, place: str) -> WeatherOut:
    f = weather.forecast
    if weather.status is not WeatherStatus.OK or f is None:
        return WeatherOut(status=weather.status)
    icon = icon_for_code(f.code)
    return WeatherOut(
        status=WeatherStatus.OK,
        icon=icon,
        label=ICON_LABELS[icon],
        place=place,
        high=round(f.high),
        low=round(f.low),
        rain_chance=f.rain_chance,
        sunset=f.sunset,
    )


def stop_temperature(weather: DayWeather, at: time) -> int | None:
    """The hourly temperature at the stop's hour; without hourly data, a curve between low and high."""
    f = weather.forecast
    if f is None:
        return None
    if at.hour in f.hourly:
        return round(f.hourly[at.hour])
    return round(f.low + (f.high - f.low) * max(0.0, 1 - abs(at.hour - PEAK_HOUR) / SPREAD_HOURS))
