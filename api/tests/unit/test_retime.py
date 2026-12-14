import pytest

from app.stops.service import format_hhmm, from_minutes, parse_hhmm, retime, to_minutes

pytestmark = pytest.mark.u


def m(*times: str) -> list[int]:
    return [to_minutes(parse_hhmm(t)) for t in times]


def hhmm(minutes: list[int]) -> list[str]:
    return [format_hhmm(from_minutes(x)) for x in minutes]


def test_sorted_order_keeps_every_time() -> None:
    times = m("09:00", "10:00", "10:00", "13:00")
    assert retime(times) == times


def test_drop_between_two_stops_lands_halfway() -> None:
    # 15:00 dragged between 10:00 and 13:00
    assert hhmm(retime(m("10:00", "15:00", "13:00"), moved=1)) == ["10:00", "11:30", "13:00"]


def test_halfway_snaps_to_5_minutes() -> None:
    assert hhmm(retime(m("10:00", "15:00", "10:07"), moved=1)) == ["10:00", "10:05", "10:07"]


def test_drop_at_the_top_is_an_hour_earlier() -> None:
    assert hhmm(retime(m("15:00", "09:30", "12:00"), moved=0)) == ["08:30", "09:30", "12:00"]


def test_drop_at_the_bottom_is_an_hour_later() -> None:
    assert hhmm(retime(m("10:00", "12:00", "08:00"), moved=2)) == ["10:00", "12:00", "13:00"]


def test_edges_stay_inside_the_day() -> None:
    assert hhmm(retime(m("12:00", "00:30"), moved=0)) == ["00:00", "00:30"]
    assert hhmm(retime(m("23:30", "08:00"), moved=1)) == ["23:30", "23:55"]
    assert hhmm(retime(m("23:58", "08:00"), moved=1)) == ["23:58", "23:58"]


def test_neighbours_with_same_time_share_it() -> None:
    assert hhmm(retime(m("10:00", "18:00", "10:00"), moved=1)) == ["10:00", "10:00", "10:00"]


def test_a_stop_that_already_fits_keeps_its_time() -> None:
    times = m("09:00", "11:00", "12:00")
    assert retime(times, moved=1) == times


def test_without_a_moved_stop_the_fewest_stops_change() -> None:
    result = retime(m("09:00", "10:00", "18:00", "11:00", "12:00"))
    assert hhmm(result) == ["09:00", "10:00", "10:30", "11:00", "12:00"]


def test_result_is_always_sorted() -> None:
    result = retime(m("20:00", "05:00", "13:00", "01:00", "22:00", "07:00"))
    assert result == sorted(result)
