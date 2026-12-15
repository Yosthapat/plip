import secrets
import string
import uuid
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from timezonefinder import TimezoneFinder

from app.models import Day, Trip, TripMember, User
from app.trips.const import INVITE_CODE_LENGTH, MemberRole
from app.trips.handler import JoinPreviewOut, MemberOut, TripCreate, TripOut, TripUpdate

_INVITE_ALPHABET = string.ascii_letters + string.digits + "-_"


def generate_invite_code() -> str:
    """10 random URL-safe characters."""
    return "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(INVITE_CODE_LENGTH))


def day_dates(start: date, end: date) -> list[date]:
    """One date per day of the trip, both ends included."""
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


@lru_cache(maxsize=1)
def _timezone_finder() -> TimezoneFinder:
    return TimezoneFinder()


def timezone_for(lat: float, lng: float) -> str:
    return _timezone_finder().timezone_at(lat=lat, lng=lng) or "UTC"


async def _unique_invite_code(session: AsyncSession) -> str:
    while True:
        code = generate_invite_code()
        if await session.scalar(select(Trip.id).where(Trip.invite_code == code)) is None:
            return code


async def create_trip(session: AsyncSession, owner: User, data: TripCreate) -> Trip:
    trip = Trip(
        owner_id=owner.id,
        title=data.title.strip(),
        country=data.country.strip(),
        base_city=data.base_city.strip(),
        base_lat=data.base_lat,
        base_lng=data.base_lng,
        start_date=data.start_date,
        end_date=data.end_date,
        timezone=timezone_for(data.base_lat, data.base_lng),
        invite_code=await _unique_invite_code(session),
    )
    session.add(trip)
    await session.flush()
    session.add(TripMember(trip_id=trip.id, user_id=owner.id, role=MemberRole.OWNER))
    session.add_all(
        Day(trip_id=trip.id, day_index=index, date=day)
        for index, day in enumerate(day_dates(data.start_date, data.end_date))
    )
    await session.commit()
    return trip


async def members_by_trip(session: AsyncSession, trip_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[MemberOut]]:
    if not trip_ids:
        return {}
    rows = await session.execute(
        select(TripMember.trip_id, TripMember.role, User)
        .join(User, User.id == TripMember.user_id)
        .where(TripMember.trip_id.in_(trip_ids))
        .order_by(TripMember.created_at, User.display_name)
    )
    grouped: dict[uuid.UUID, list[MemberOut]] = defaultdict(list)
    for trip_id, role, user in rows:
        grouped[trip_id].append(
            MemberOut(
                user_id=user.id,
                display_name=user.display_name,
                initial=user.initial,
                avatar_color=user.avatar_color,
                role=role,
            )
        )
    return grouped


def _day_count(trip: Trip) -> int:
    return (trip.end_date - trip.start_date).days + 1


def to_trip_out(trip: Trip, my_role: MemberRole, members: list[MemberOut]) -> TripOut:
    return TripOut(
        id=trip.id,
        title=trip.title,
        country=trip.country,
        base_city=trip.base_city,
        base_lat=trip.base_lat,
        base_lng=trip.base_lng,
        start_date=trip.start_date,
        end_date=trip.end_date,
        timezone=trip.timezone,
        day_count=_day_count(trip),
        invite_code=trip.invite_code,
        my_role=my_role,
        members=members,
    )


async def trip_out(session: AsyncSession, trip: Trip, my_role: MemberRole) -> TripOut:
    members = await members_by_trip(session, [trip.id])
    return to_trip_out(trip, my_role, members.get(trip.id, []))


async def list_trips(session: AsyncSession, user: User) -> list[TripOut]:
    rows = (
        await session.execute(
            select(Trip, TripMember.role)
            .join(TripMember, TripMember.trip_id == Trip.id)
            .where(TripMember.user_id == user.id)
            .order_by(Trip.start_date.desc(), Trip.created_at.desc())
        )
    ).all()
    members = await members_by_trip(session, [trip.id for trip, _ in rows])
    return [to_trip_out(trip, role, members.get(trip.id, [])) for trip, role in rows]


async def update_trip(session: AsyncSession, trip: Trip, data: TripUpdate) -> Trip:
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    for field in ("title", "country", "base_city"):
        if field in changes:
            setattr(trip, field, str(changes[field]).strip())
    if data.base_lat is not None and data.base_lng is not None:
        trip.base_lat = data.base_lat
        trip.base_lng = data.base_lng
        trip.timezone = timezone_for(data.base_lat, data.base_lng)
    await session.commit()
    await session.refresh(trip)
    return trip


async def delete_trip(session: AsyncSession, trip: Trip) -> None:
    # Days, stops, photos, feelings and share cards go with it (ON DELETE CASCADE).
    await session.execute(delete(Trip).where(Trip.id == trip.id))
    await session.commit()


async def find_by_invite_code(session: AsyncSession, invite_code: str) -> Trip | None:
    return await session.scalar(select(Trip).where(Trip.invite_code == invite_code))


async def join_preview(session: AsyncSession, trip: Trip) -> JoinPreviewOut:
    members = await members_by_trip(session, [trip.id])
    return JoinPreviewOut(
        title=trip.title,
        country=trip.country,
        base_city=trip.base_city,
        start_date=trip.start_date,
        end_date=trip.end_date,
        day_count=_day_count(trip),
        members=members.get(trip.id, []),
    )


async def join_trip(session: AsyncSession, trip: Trip, user: User) -> MemberRole:
    """Join as an editor. Joining a trip you're already on keeps your current role."""
    role = await session.scalar(
        select(TripMember.role).where(TripMember.trip_id == trip.id, TripMember.user_id == user.id)
    )
    if role is not None:
        return role
    session.add(TripMember(trip_id=trip.id, user_id=user.id, role=MemberRole.EDITOR))
    await session.commit()
    return MemberRole.EDITOR
