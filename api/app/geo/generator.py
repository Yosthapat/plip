"""Nominatim place search. At most 1 request a second, results cached for a day."""

import asyncio
import time
from typing import Any

import httpx

from app.geo.const import (
    NOMINATIM_MIN_INTERVAL_SECONDS,
    NEAR_VIEWBOX_DEGREES,
    NOMINATIM_SEARCH_URL,
    SEARCH_CACHE_MAX_ENTRIES,
    SEARCH_CACHE_TTL_SECONDS,
    SEARCH_RESULT_LIMIT,
)
from app.geo.handler import PlaceOut

HTTP_TIMEOUT_SECONDS = 10.0


class GeoUnavailableError(Exception):
    pass


_lock = asyncio.Lock()
_last_call = {"at": 0.0}
_cache: dict[str, tuple[float, list[PlaceOut]]] = {}


def clear_search_cache() -> None:
    _cache.clear()
    _last_call["at"] = 0.0


def _parse(item: dict[str, Any]) -> PlaceOut | None:
    try:
        lat = float(item["lat"])
        lng = float(item["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    label = str(item.get("display_name") or "").strip()
    name = str(item.get("name") or "").strip() or label.split(",", 1)[0].strip()
    if not name:
        return None
    address = item.get("address")
    country = address.get("country") if isinstance(address, dict) else None
    return PlaceOut(name=name, label=label or name, lat=lat, lng=lng, country=country)


async def search_places(query: str, user_agent: str, near: tuple[float, float] | None = None) -> list[PlaceOut]:
    """`near` (lat, lng) prefers results around that point without excluding others."""
    key = " ".join(query.lower().split())
    params: dict[str, str | int] = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": SEARCH_RESULT_LIMIT,
        "accept-language": "en",
    }
    if near is not None:
        lat, lng = round(near[0], 2), round(near[1], 2)
        d = NEAR_VIEWBOX_DEGREES
        params["viewbox"] = f"{lng - d:.2f},{lat + d:.2f},{lng + d:.2f},{lat - d:.2f}"
        key = f"{key}@{lat},{lng}"
    cached = _cache.get(key)
    if cached is not None and time.monotonic() < cached[0]:
        return cached[1]

    async with _lock:
        wait = NOMINATIM_MIN_INTERVAL_SECONDS - (time.monotonic() - _last_call["at"])
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            async with httpx.AsyncClient(
                timeout=HTTP_TIMEOUT_SECONDS, headers={"User-Agent": user_agent}
            ) as client:
                response = await client.get(NOMINATIM_SEARCH_URL, params=params)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise GeoUnavailableError(str(exc)) from exc
        finally:
            _last_call["at"] = time.monotonic()

    items = payload if isinstance(payload, list) else []
    places = [p for p in (_parse(i) for i in items if isinstance(i, dict)) if p is not None]

    if len(_cache) >= SEARCH_CACHE_MAX_ENTRIES:
        _cache.pop(next(iter(_cache)))
    _cache[key] = (time.monotonic() + SEARCH_CACHE_TTL_SECONDS, places)
    return places
