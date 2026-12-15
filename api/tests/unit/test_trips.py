from datetime import date

import pytest
from pydantic import ValidationError

from app.trips.handler import TripCreate, TripUpdate
from app.trips.service import day_dates, timezone_for

pytestmark = pytest.mark.u

BASE = {"title": "Japan", "country": "Japan", "base_city": "Tokyo", "base_lat": 35.68, "base_lng": 139.65}


def test_10_to_17_dec_is_8_days() -> None:
    dates = day_dates(date(2026, 12, 10), date(2026, 12, 17))
    assert len(dates) == 8
    assert dates[0] == date(2026, 12, 10)
    assert dates[-1] == date(2026, 12, 17)


def test_one_day_trip() -> None:
    assert day_dates(date(2026, 1, 1), date(2026, 1, 1)) == [date(2026, 1, 1)]


def test_timezone_comes_from_coordinates() -> None:
    assert timezone_for(35.6762, 139.6503) == "Asia/Tokyo"
    assert timezone_for(13.7563, 100.5018) == "Asia/Bangkok"


def test_end_before_start_is_rejected() -> None:
    with pytest.raises(ValidationError):
        TripCreate(**BASE, start_date=date(2026, 12, 17), end_date=date(2026, 12, 10))


def test_trips_longer_than_60_days_are_rejected() -> None:
    TripCreate(**BASE, start_date=date(2026, 1, 1), end_date=date(2026, 3, 1))  # 60 days
    with pytest.raises(ValidationError):
        TripCreate(**BASE, start_date=date(2026, 1, 1), end_date=date(2026, 3, 2))


def test_coordinates_change_together() -> None:
    with pytest.raises(ValidationError):
        TripUpdate(base_lat=10.0)
