import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.days.handler import DayDetailOut, DaySummaryOut, DayUpdate
from app.deps import Membership
from app.geo.distance import distance_label, haversine_km, route_km, travel_gap
from app.models import Day, Reaction, Stop, Trip
from app.reactions.const import ReactionTarget
from app.stops.handler import GapOut, StopOut
from app.stops.service import format_hhmm, stops_for_day
from app.weather.service import DayWeather, stop_temperature, weather_for_dates, weather_out


async def list_days(session: AsyncSession, trip: Trip) -> list[DaySummaryOut]:
    counts = (
        select(Stop.day_id, func.count(Stop.id).label("n")).group_by(Stop.day_id).subquery()
    )
    rows = await session.execute(
        select(Day, func.coalesce(counts.c.n, 0))
        .outerjoin(counts, counts.c.day_id == Day.id)
        .where(Day.trip_id == trip.id)
        .order_by(Day.day_index)
    )
    days = [(day, int(n)) for day, n in rows]
    weather = await weather_for_dates(trip.base_lat, trip.base_lng, trip.timezone, [d.date for d, _ in days])
    return [
        DaySummaryOut(
            id=day.id,
            day_index=day.day_index,
            date=day.date,
            title=day.title,
            stop_count=n,
            weather=weather_out(weather[day.date], trip.base_city),
        )
        for day, n in days
    ]


async def _reactions(
    session: AsyncSession, stop_ids: list[uuid.UUID], user_id: uuid.UUID
) -> tuple[dict[uuid.UUID, int], dict[uuid.UUID, str]]:
    if not stop_ids:
        return {}, {}
    rows = await session.execute(
        select(Reaction.target_id, Reaction.user_id, Reaction.emoji).where(
            Reaction.target_type == ReactionTarget.STOP, Reaction.target_id.in_(stop_ids)
        )
    )
    counts: dict[uuid.UUID, int] = {}
    mine: dict[uuid.UUID, str] = {}
    for target_id, reactor_id, emoji in rows:
        counts[target_id] = counts.get(target_id, 0) + 1
        if reactor_id == user_id:
            mine[target_id] = emoji
    return counts, mine


def stop_out(stop: Stop, reaction_count: int, my_reaction: str | None, weather: DayWeather) -> StopOut:
    return StopOut(
        id=stop.id,
        position=stop.position,
        time=format_hhmm(stop.time),
        name=stop.name,
        category=stop.category,
        lat=stop.lat,
        lng=stop.lng,
        place_url=stop.place_url,
        note=stop.note,
        reaction_count=reaction_count,
        my_reaction=my_reaction,
        temperature=stop_temperature(weather, stop.time),
    )


async def day_detail(session: AsyncSession, day: Day, membership: Membership) -> DayDetailOut:
    stops = await stops_for_day(session, day.id)
    counts, mine = await _reactions(session, [s.id for s in stops], membership.user.id)
    gaps = []
    for a, b in zip(stops, stops[1:], strict=False):
        gap = travel_gap(haversine_km(a.lat, a.lng, b.lat, b.lng))
        gaps.append(GapOut(km=round(gap.km, 2), mode=gap.mode, minutes=gap.minutes, label=gap.label))
    km = route_km([(s.lat, s.lng) for s in stops])
    trip = membership.trip
    weather = (await weather_for_dates(trip.base_lat, trip.base_lng, trip.timezone, [day.date]))[day.date]
    return DayDetailOut(
        id=day.id,
        trip_id=day.trip_id,
        day_index=day.day_index,
        date=day.date,
        title=day.title,
        can_edit=membership.can_edit,
        stops=[stop_out(s, counts.get(s.id, 0), mine.get(s.id), weather) for s in stops],
        gaps=gaps,
        distance_km=round(km, 2),
        distance_label=distance_label(km),
        weather=weather_out(weather, trip.base_city),
    )


async def update_day(session: AsyncSession, day: Day, data: DayUpdate) -> Day:
    if "title" in data.model_fields_set:
        day.title = (data.title or "").strip() or None
    await session.commit()
    return day
