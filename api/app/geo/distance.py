"""Straight-line distances and rough travel times. Computed on the fly, never stored."""

import math
from dataclasses import dataclass
from enum import StrEnum

from app.geo.const import (
    EARTH_RADIUS_KM,
    MIN_GAP_MINUTES,
    RIDE_SPEED_KMH,
    WALK_MAX_KM,
    WALK_SPEED_KMH,
)


class TravelMode(StrEnum):
    WALK = "walk"
    RIDE = "ride"


@dataclass(frozen=True)
class TravelGap:
    km: float
    mode: TravelMode
    minutes: int
    label: str


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def format_duration(minutes: int) -> str:
    """'12 min', '2 h', '2 h 6 min'."""
    hours, mins = divmod(minutes, 60)
    if hours == 0:
        return f"{mins} min"
    if mins == 0:
        return f"{hours} h"
    return f"{hours} h {mins} min"


def travel_gap(km: float) -> TravelGap:
    """Under 1.5 km we walk at 4.5 km/h, otherwise ride at 45 km/h. Never under 3 min."""
    mode = TravelMode.WALK if km < WALK_MAX_KM else TravelMode.RIDE
    speed = WALK_SPEED_KMH if mode is TravelMode.WALK else RIDE_SPEED_KMH
    minutes = max(MIN_GAP_MINUTES, round(km / speed * 60))
    return TravelGap(km=km, mode=mode, minutes=minutes, label=f"≈ {format_duration(minutes)} {mode.value}")


def format_km(km: float) -> str:
    return f"{km:.1f}" if km < 10 else f"{round(km)}"


def distance_label(km: float) -> str:
    """'≈ 93 km in straight lines'."""
    return f"≈ {format_km(km)} km in straight lines"


def route_km(points: list[tuple[float, float]]) -> float:
    return sum(haversine_km(a[0], a[1], b[0], b[1]) for a, b in zip(points, points[1:], strict=False))
