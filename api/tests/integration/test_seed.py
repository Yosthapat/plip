import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Day, Feeling, Stop, Trip, TripMember
from app.seed import seed

pytestmark = pytest.mark.ii


async def test_seed_creates_japan_trip_with_8_days(session: AsyncSession) -> None:
    await seed(session)
    trip = await seed(session)  # running twice replaces the trip

    trips = (await session.scalars(select(Trip).where(Trip.title == "Japan"))).all()
    assert [t.id for t in trips] == [trip.id]

    days = (await session.scalars(select(Day).where(Day.trip_id == trip.id).order_by(Day.day_index))).all()
    assert [d.day_index for d in days] == list(range(8))
    assert days[0].title == "Arrive in Tokyo"
    assert days[-1].date.isoformat() == "2026-12-17"

    stop_count = await session.scalar(
        select(func.count()).select_from(Stop).join(Day).where(Day.trip_id == trip.id)
    )
    assert stop_count == 24

    member_count = await session.scalar(
        select(func.count()).select_from(TripMember).where(TripMember.trip_id == trip.id)
    )
    assert member_count == 2

    feeling_count = await session.scalar(
        select(func.count()).select_from(Feeling).join(Day).where(Day.trip_id == trip.id)
    )
    assert feeling_count == 5
