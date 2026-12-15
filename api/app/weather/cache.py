"""In-memory weather cache: (lat, lng, date) → forecast for 3 hours. Never stored in the DB."""

import time
from collections.abc import Callable
from datetime import date

from app.weather.const import CACHE_MAX_ENTRIES, CACHE_TTL_SECONDS, FAILURE_BACKOFF_SECONDS
from app.weather.generator import DayForecast

Place = tuple[float, float]


def place_key(lat: float, lng: float) -> Place:
    return (round(lat, 2), round(lng, 2))


class WeatherCache:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self._days: dict[tuple[Place, date], tuple[float, DayForecast]] = {}
        self._failed_until: dict[Place, float] = {}

    def get(self, place: Place, day: date) -> DayForecast | None:
        hit = self._days.get((place, day))
        if hit is None or self.clock() >= hit[0]:
            return None
        return hit[1]

    def put(self, place: Place, days: dict[date, DayForecast]) -> None:
        expires = self.clock() + CACHE_TTL_SECONDS
        for day, forecast in days.items():
            if len(self._days) >= CACHE_MAX_ENTRIES:
                self._days.pop(next(iter(self._days)))
            self._days[(place, day)] = (expires, forecast)
        self._failed_until.pop(place, None)

    def mark_failed(self, place: Place) -> None:
        self._failed_until[place] = self.clock() + FAILURE_BACKOFF_SECONDS

    def recently_failed(self, place: Place) -> bool:
        return self.clock() < self._failed_until.get(place, 0.0)

    def clear(self) -> None:
        self._days.clear()
        self._failed_until.clear()


weather_cache = WeatherCache()
