from fastapi import APIRouter

from app.days.handler import DayDetailOut, ReorderOut
from app.days.service import day_detail
from app.deps import DayEditorDep, SessionDep, StopEditorDep
from app.errors import AppError, ErrorCode
from app.stops.handler import RetimedStopOut, StopCreate, StopOrderIn, StopUpdate
from app.stops.service import OrderMismatchError, create_stop, delete_stop, format_hhmm, reorder, update_stop

router = APIRouter(tags=["stops"])


@router.post("/days/{day_id}/stops", response_model=DayDetailOut, status_code=201)
async def post_stop(data: StopCreate, access: DayEditorDep, session: SessionDep) -> DayDetailOut:
    await create_stop(session, access.day, data)
    return await day_detail(session, access.day, access.membership)


@router.patch("/stops/{stop_id}", response_model=DayDetailOut)
async def patch_stop(data: StopUpdate, access: StopEditorDep, session: SessionDep) -> DayDetailOut:
    await update_stop(session, access.stop, data)
    return await day_detail(session, access.day, access.membership)


@router.delete("/stops/{stop_id}", response_model=DayDetailOut)
async def remove_stop(access: StopEditorDep, session: SessionDep) -> DayDetailOut:
    await delete_stop(session, access.stop)
    return await day_detail(session, access.day, access.membership)


@router.put("/days/{day_id}/stops/order", response_model=ReorderOut)
async def put_stop_order(data: StopOrderIn, access: DayEditorDep, session: SessionDep) -> ReorderOut:
    """The list stays sorted by time, so a stop dragged out of place gets a new time."""
    try:
        retimed = await reorder(session, access.day, data.stop_ids, data.moved_stop_id)
    except OrderMismatchError:
        raise AppError(ErrorCode.VALIDATION, "Send every stop of the day exactly once.") from None
    return ReorderOut(
        day=await day_detail(session, access.day, access.membership),
        retimed=[RetimedStopOut(stop_id=r.stop.id, name=r.stop.name, time=format_hhmm(r.stop.time)) for r in retimed],
    )
