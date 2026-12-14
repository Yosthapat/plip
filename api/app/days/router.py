from fastapi import APIRouter

from app.days.handler import DayDetailOut, DaySummaryOut, DayUpdate
from app.days.service import day_detail, list_days, update_day
from app.deps import DayEditorDep, DayMemberDep, MemberDep, SessionDep

router = APIRouter(tags=["days"])


@router.get("/trips/{trip_id}/days", response_model=list[DaySummaryOut])
async def get_trip_days(membership: MemberDep, session: SessionDep) -> list[DaySummaryOut]:
    return await list_days(session, membership.trip.id)


@router.get("/days/{day_id}", response_model=DayDetailOut)
async def get_day(access: DayMemberDep, session: SessionDep) -> DayDetailOut:
    return await day_detail(session, access.day, access.membership)


@router.patch("/days/{day_id}", response_model=DayDetailOut)
async def patch_day(data: DayUpdate, access: DayEditorDep, session: SessionDep) -> DayDetailOut:
    day = await update_day(session, access.day, data)
    return await day_detail(session, day, access.membership)
