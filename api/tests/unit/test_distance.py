import pytest

from app.geo.distance import TravelMode, distance_label, format_duration, haversine_km, route_km, travel_gap

pytestmark = pytest.mark.u

TOKYO_TOWER = (35.6586, 139.7454)
OSHINO_HAKKAI = (35.4606, 138.8330)


def test_tokyo_tower_to_oshino_hakkai_is_80_to_90_km() -> None:
    km = haversine_km(*TOKYO_TOWER, *OSHINO_HAKKAI)
    assert 80 < km < 90


def test_short_gap_is_a_walk() -> None:
    gap = travel_gap(0.8)
    assert gap.mode is TravelMode.WALK
    assert gap.label == "≈ 11 min walk"


def test_85_km_is_a_ride() -> None:
    gap = travel_gap(85)
    assert gap.mode is TravelMode.RIDE
    assert gap.label == "≈ 1 h 53 min ride"


def test_gap_is_never_under_3_min() -> None:
    assert travel_gap(0.01).minutes == 3
    assert travel_gap(0).label == "≈ 3 min walk"


def test_walk_ends_at_1_5_km() -> None:
    assert travel_gap(1.49).mode is TravelMode.WALK
    assert travel_gap(1.5).mode is TravelMode.RIDE


@pytest.mark.parametrize(("minutes", "label"), [(12, "12 min"), (60, "1 h"), (126, "2 h 6 min")])
def test_format_duration(minutes: int, label: str) -> None:
    assert format_duration(minutes) == label


def test_day_distance() -> None:
    assert route_km([]) == 0
    assert route_km([TOKYO_TOWER]) == 0
    there_and_back = route_km([TOKYO_TOWER, OSHINO_HAKKAI, TOKYO_TOWER])
    assert there_and_back == pytest.approx(2 * haversine_km(*TOKYO_TOWER, *OSHINO_HAKKAI))
    assert distance_label(93.2) == "≈ 93 km in straight lines"
    assert distance_label(4.26) == "≈ 4.3 km in straight lines"
