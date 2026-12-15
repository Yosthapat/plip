"""Load the Japan sample trip from the appendix of plan.md.

Run with `pdm run seed`. Safe to run again: the sample trip is replaced.
"""

import asyncio
from dataclasses import dataclass
from datetime import date, time, timedelta

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine, get_sessionmaker
from app.models import Day, Feeling, Stop, Trip, TripMember, User
from app.stops.const import StopCategory
from app.trips.const import MemberRole
from app.trips.service import generate_invite_code


@dataclass(frozen=True)
class SeedUser:
    key: str
    display_name: str
    email: str
    avatar_color: str
    initial: str


@dataclass(frozen=True)
class SeedStop:
    time: time
    name: str
    category: StopCategory
    lat: float
    lng: float


SEED_USERS = (
    SeedUser("you", "You", "you@example.com", "#E9E0F7", "U"),
    SeedUser("ploy", "Ploy", "ploy@example.com", "#FFE1DC", "P"),
)

TRIP_TITLE = "Japan"
START = date(2026, 12, 10)
END = date(2026, 12, 17)

S, F, V, ST, T = (
    StopCategory.SIGHT,
    StopCategory.FOOD,
    StopCategory.VIEW,
    StopCategory.STAY,
    StopCategory.TRANSPORT,
)

DAYS: tuple[tuple[str, tuple[SeedStop, ...]], ...] = (
    ("Arrive in Tokyo", (
        SeedStop(time(15, 0), "Narita Airport", T, 35.772, 140.393),
        SeedStop(time(18, 30), "Shinjuku hotel", ST, 35.690, 139.700),
        SeedStop(time(20, 0), "Omoide Yokocho", F, 35.693, 139.699),
    )),
    ("Old Tokyo", (
        SeedStop(time(10, 0), "Asakusa streets", S, 35.7148, 139.7967),
        SeedStop(time(13, 0), "Ichiran Shinjuku", F, 35.6909, 139.7027),
        SeedStop(time(16, 0), "Shibuya Sky", V, 35.6585, 139.7022),
        SeedStop(time(19, 0), "Tokyo Tower night", S, 35.6586, 139.7454),
    )),
    ("Tokyo to Fuji", (
        SeedStop(time(8, 30), "Tokyo Tower", S, 35.6586, 139.7454),
        SeedStop(time(10, 30), "Oshino Hakkai", V, 35.4606, 138.8330),
        SeedStop(time(19, 0), "Late-night ramen", F, 35.4875, 138.8075),
    )),
    ("Lake Kawaguchi", (
        SeedStop(time(9, 0), "Kawaguchiko lakeside", V, 35.5167, 138.7516),
        SeedStop(time(12, 30), "Hoto lunch", F, 35.4988, 138.7686),
        SeedStop(time(15, 0), "Onsen hotel", ST, 35.4870, 138.7796),
    )),
    ("Rainy Hakone", (
        SeedStop(time(10, 0), "Open-Air Museum", S, 35.2446, 139.0512),
        SeedStop(time(13, 0), "Owakudani", V, 35.2440, 139.0196),
        SeedStop(time(17, 0), "Ryokan", ST, 35.2333, 139.1066),
    )),
    ("Back to the city", (
        SeedStop(time(10, 0), "Odawara Station", T, 35.2564, 139.1551),
        SeedStop(time(14, 0), "Yanaka Ginza", F, 35.7275, 139.7660),
        SeedStop(time(17, 0), "Ueno Park", S, 35.7156, 139.7745),
    )),
    ("Kamakura day", (
        SeedStop(time(9, 30), "Great Buddha", S, 35.3167, 139.5358),
        SeedStop(time(12, 30), "Komachi-dori", F, 35.3194, 139.5502),
        SeedStop(time(15, 30), "Enoshima", V, 35.2994, 139.4803),
    )),
    ("Fly home", (
        SeedStop(time(9, 0), "Tsukiji Outer Market", F, 35.6655, 139.7707),
        SeedStop(time(14, 0), "Haneda Airport", T, 35.5494, 139.7798),
    )),
)

# (day_index, user key, text)
FEELINGS: tuple[tuple[int, str, str], ...] = (
    (2, "you", "Clear broth, perfect egg."),
    (2, "ploy", "Fuji finally came out at 10:40. Worth the early train."),
    (1, "you", "Shibuya at dusk was worth the queue."),
    (1, "ploy", "Ichiran booths are my new personality."),
    (0, "ploy", "Tiny bar, smoky skewers, no regrets."),
)


async def _upsert_user(session: AsyncSession, seed: SeedUser) -> User:
    user = await session.scalar(select(User).where(User.email == seed.email))
    if user is None:
        user = User(email=seed.email)
        session.add(user)
    user.display_name = seed.display_name
    user.avatar_color = seed.avatar_color
    user.initial = seed.initial
    await session.flush()
    return user


async def seed(session: AsyncSession) -> Trip:
    users = {s.key: await _upsert_user(session, s) for s in SEED_USERS}
    owner = users["you"]

    await session.execute(delete(Trip).where(Trip.owner_id == owner.id, Trip.title == TRIP_TITLE))

    trip = Trip(
        owner_id=owner.id,
        title=TRIP_TITLE,
        country="Japan",
        base_city="Tokyo",
        base_lat=35.6762,
        base_lng=139.6503,
        start_date=START,
        end_date=END,
        timezone="Asia/Tokyo",
        invite_code=generate_invite_code(),
    )
    session.add(trip)
    await session.flush()

    session.add_all([
        TripMember(trip_id=trip.id, user_id=owner.id, role=MemberRole.OWNER),
        TripMember(trip_id=trip.id, user_id=users["ploy"].id, role=MemberRole.EDITOR),
    ])

    days: list[Day] = []
    for index, (title, stops) in enumerate(DAYS):
        day = Day(trip_id=trip.id, day_index=index, date=START + timedelta(days=index), title=title)
        session.add(day)
        await session.flush()
        days.append(day)
        session.add_all(
            Stop(
                day_id=day.id,
                position=position,
                time=s.time,
                name=s.name,
                category=s.category,
                lat=s.lat,
                lng=s.lng,
            )
            for position, s in enumerate(stops)
        )

    session.add_all(
        Feeling(day_id=days[day_index].id, user_id=users[key].id, text=text)
        for day_index, key, text in FEELINGS
    )
    await session.commit()
    return trip


async def main() -> None:
    async with get_sessionmaker()() as session:
        trip = await seed(session)
        print(f"Seeded trip '{trip.title}' ({trip.id}) with {len(DAYS)} days. Invite code: {trip.invite_code}")
    await get_engine().dispose()


if __name__ == "__main__":
    asyncio.run(main())
