import uuid
from dataclasses import dataclass
from datetime import time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Day, Stop
from app.stops.const import EDGE_STEP_MINUTES, LAST_MINUTE_OF_DAY, SNAP_MINUTES
from app.stops.handler import StopCreate, StopUpdate


class OrderMismatchError(Exception):
    """The ids sent are not exactly the day's stops."""


@dataclass(frozen=True)
class Retimed:
    stop: Stop
    old_minutes: int


# --- time helpers --------------------------------------------------------------


def parse_hhmm(value: str) -> time:
    hours, minutes = value.split(":")
    return time(int(hours), int(minutes))


def format_hhmm(value: time) -> str:
    return f"{value.hour:02d}:{value.minute:02d}"


def to_minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def from_minutes(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


# --- retiming after a drag -----------------------------------------------------


def _kept_by_lis(minutes: list[int]) -> set[int]:
    """Indices of a longest non-decreasing run: the stops a drag didn't move."""
    n = len(minutes)
    length = [1] * n
    parent = [-1] * n
    for i in range(n):
        for j in range(i):
            if minutes[j] <= minutes[i] and length[j] + 1 > length[i]:
                length[i] = length[j] + 1
                parent[i] = j
    if n == 0:
        return set()
    i = max(range(n), key=lambda k: (length[k], -k))
    kept: set[int] = set()
    while i != -1:
        kept.add(i)
        i = parent[i]
    return kept


def _slot_between(prev: int | None, nxt: int | None) -> int:
    if prev is None and nxt is None:
        return 0
    if prev is None:
        assert nxt is not None
        return max(0, (nxt - EDGE_STEP_MINUTES) // SNAP_MINUTES * SNAP_MINUTES)
    if nxt is None:
        later = -(-(prev + EDGE_STEP_MINUTES) // SNAP_MINUTES) * SNAP_MINUTES
        return max(prev, min(LAST_MINUTE_OF_DAY, later))
    snapped = round((prev + nxt) / 2 / SNAP_MINUTES) * SNAP_MINUTES
    return min(max(snapped, prev), nxt)


def retime(minutes: list[int], moved: int | None = None) -> list[int]:
    """New times (in minutes) that keep the given order sorted.

    `minutes` are the stops' times in their new order. If `moved` (an index) is the
    only stop out of place, only it changes; otherwise the stops outside the longest
    already-sorted run change. A changed stop lands halfway between its neighbours,
    snapped to 5 minutes, or an hour before the first / after the last.
    """
    n = len(minutes)
    others = [m for i, m in enumerate(minutes) if i != moved]
    if moved is not None and all(a <= b for a, b in zip(others, others[1:], strict=False)):
        kept = set(range(n)) - {moved}
    else:
        kept = _kept_by_lis(minutes)

    out = list(minutes)
    for i in range(n):
        prev = out[i - 1] if i > 0 else None
        if i in kept and (prev is None or out[i] >= prev):
            continue
        nxt = next((minutes[j] for j in range(i + 1, n) if j in kept), None)
        if prev is not None and nxt is not None and prev <= minutes[i] <= nxt:
            continue  # already fits where it was dropped
        if prev is None and nxt is not None and minutes[i] <= nxt:
            continue
        if nxt is None and prev is not None and minutes[i] >= prev:
            continue
        out[i] = _slot_between(prev, nxt)
    return out


# --- queries and writes -------------------------------------------------------


async def stops_for_day(session: AsyncSession, day_id: uuid.UUID) -> list[Stop]:
    """List order: time, then position."""
    return list(
        (await session.scalars(select(Stop).where(Stop.day_id == day_id).order_by(Stop.time, Stop.position))).all()
    )


async def create_stop(session: AsyncSession, day: Day, data: StopCreate) -> Stop:
    last = await session.scalar(select(func.max(Stop.position)).where(Stop.day_id == day.id))
    stop = Stop(
        day_id=day.id,
        position=(last + 1) if last is not None else 0,
        time=parse_hhmm(data.time),
        name=data.name.strip(),
        category=data.category,
        lat=data.lat,
        lng=data.lng,
        place_url=data.place_url,
        note=(data.note or "").strip() or None,
    )
    session.add(stop)
    await session.commit()
    return stop


async def update_stop(session: AsyncSession, stop: Stop, data: StopUpdate) -> Stop:
    fields = data.model_fields_set
    if data.time is not None:
        stop.time = parse_hhmm(data.time)
    if data.name is not None:
        stop.name = data.name.strip()
    if data.category is not None:
        stop.category = data.category
    if data.lat is not None and data.lng is not None:
        stop.lat, stop.lng = data.lat, data.lng
    if "place_url" in fields:
        stop.place_url = data.place_url
    if "note" in fields:
        stop.note = (data.note or "").strip() or None
    await session.commit()
    return stop


async def delete_stop(session: AsyncSession, stop: Stop) -> None:
    await session.delete(stop)
    await session.commit()


async def reorder(
    session: AsyncSession, day: Day, stop_ids: list[uuid.UUID], moved_stop_id: uuid.UUID | None
) -> list[Retimed]:
    stops = {s.id: s for s in await stops_for_day(session, day.id)}
    if len(stop_ids) != len(stops) or set(stop_ids) != set(stops):
        raise OrderMismatchError
    ordered = [stops[i] for i in stop_ids]
    old = [to_minutes(s.time) for s in ordered]
    moved = stop_ids.index(moved_stop_id) if moved_stop_id in stops else None
    new = retime(old, moved)

    retimed: list[Retimed] = []
    for position, (stop, before, after) in enumerate(zip(ordered, old, new, strict=True)):
        stop.position = position
        if after != before:
            stop.time = from_minutes(after)
            retimed.append(Retimed(stop=stop, old_minutes=before))
    await session.commit()
    return retimed
