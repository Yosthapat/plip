from fastapi import APIRouter

from app.deps import CurrentUserDep, EditorDep, MemberDep, OwnerDep, SessionDep
from app.errors import AppError, ErrorCode
from app.trips import service
from app.trips.handler import JoinPreviewOut, TripCreate, TripOut, TripUpdate
from app.trips.const import MemberRole

router = APIRouter(tags=["trips"])


@router.get("/trips", response_model=list[TripOut])
async def list_my_trips(user: CurrentUserDep, session: SessionDep) -> list[TripOut]:
    return await service.list_trips(session, user)


@router.post("/trips", response_model=TripOut, status_code=201)
async def create_trip(body: TripCreate, user: CurrentUserDep, session: SessionDep) -> TripOut:
    trip = await service.create_trip(session, user, body)
    return await service.trip_out(session, trip, MemberRole.OWNER)


@router.get("/trips/join/{invite_code}", response_model=JoinPreviewOut)
async def preview_invite(invite_code: str, session: SessionDep) -> JoinPreviewOut:
    trip = await service.find_by_invite_code(session, invite_code)
    if trip is None:
        raise AppError(ErrorCode.NOT_FOUND, "This invite link doesn't work any more.")
    return await service.join_preview(session, trip)


@router.post("/trips/join/{invite_code}", response_model=TripOut)
async def join(invite_code: str, user: CurrentUserDep, session: SessionDep) -> TripOut:
    trip = await service.find_by_invite_code(session, invite_code)
    if trip is None:
        raise AppError(ErrorCode.NOT_FOUND, "This invite link doesn't work any more.")
    role = await service.join_trip(session, trip, user)
    return await service.trip_out(session, trip, role)


@router.get("/trips/{trip_id}", response_model=TripOut)
async def read_trip(membership: MemberDep, session: SessionDep) -> TripOut:
    return await service.trip_out(session, membership.trip, membership.role)


@router.patch("/trips/{trip_id}", response_model=TripOut)
async def edit_trip(body: TripUpdate, membership: EditorDep, session: SessionDep) -> TripOut:
    trip = await service.update_trip(session, membership.trip, body)
    return await service.trip_out(session, trip, membership.role)


@router.delete("/trips/{trip_id}", status_code=204)
async def remove_trip(membership: OwnerDep, session: SessionDep) -> None:
    await service.delete_trip(session, membership.trip)
