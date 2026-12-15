import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.const import SESSION_COOKIE
from app.auth.service import InvalidSessionError, get_user, read_session_token
from app.config import Settings, get_settings
from app.db import get_session
from app.errors import AppError, ErrorCode
from app.models import Day, Stop, Trip, TripMember, User
from app.trips.const import MemberRole

SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


async def current_user(request: Request, session: SessionDep, settings: SettingsDep) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise AppError(ErrorCode.UNAUTHORIZED, "Sign in to continue.")
    try:
        user_id = read_session_token(token, settings.secret_key)
    except InvalidSessionError:
        raise AppError(ErrorCode.UNAUTHORIZED, "Your session has expired. Sign in again.") from None
    user = await get_user(session, user_id)
    if user is None:
        raise AppError(ErrorCode.UNAUTHORIZED, "Sign in to continue.")
    return user


CurrentUserDep = Annotated[User, Depends(current_user)]


@dataclass(frozen=True)
class Membership:
    trip: Trip
    user: User
    role: MemberRole

    @property
    def can_edit(self) -> bool:
        return self.role != MemberRole.VIEWER


async def membership_for(session: AsyncSession, user: User, trip_id: uuid.UUID) -> Membership:
    """404 if the trip is gone, 403 not_member if the user isn't on it."""
    trip = await session.get(Trip, trip_id)
    if trip is None:
        raise AppError(ErrorCode.NOT_FOUND, "Trip not found.")
    role = await session.scalar(
        select(TripMember.role).where(TripMember.trip_id == trip_id, TripMember.user_id == user.id)
    )
    if role is None:
        raise AppError(ErrorCode.NOT_MEMBER, "You're not a member of this trip.")
    return Membership(trip=trip, user=user, role=role)


def ensure_editor(membership: Membership) -> Membership:
    """Write routes: viewers are read-only."""
    if not membership.can_edit:
        raise AppError(ErrorCode.READ_ONLY, "Viewers can't change this trip.")
    return membership


# --- Routes keyed by trip_id -------------------------------------------------


async def require_member(trip_id: uuid.UUID, user: CurrentUserDep, session: SessionDep) -> Membership:
    """Every trip-scoped route depends on this (or on a day/stop variant below)."""
    return await membership_for(session, user, trip_id)


MemberDep = Annotated[Membership, Depends(require_member)]


async def require_editor(membership: MemberDep) -> Membership:
    return ensure_editor(membership)


EditorDep = Annotated[Membership, Depends(require_editor)]


async def require_owner(membership: EditorDep) -> Membership:
    if membership.role != MemberRole.OWNER:
        raise AppError(ErrorCode.READ_ONLY, "Only the trip's owner can do that.")
    return membership


OwnerDep = Annotated[Membership, Depends(require_owner)]


# --- Routes keyed by day_id --------------------------------------------------


@dataclass(frozen=True)
class DayAccess:
    day: Day
    membership: Membership


async def require_day_member(day_id: uuid.UUID, user: CurrentUserDep, session: SessionDep) -> DayAccess:
    day = await session.get(Day, day_id)
    if day is None:
        raise AppError(ErrorCode.NOT_FOUND, "Day not found.")
    return DayAccess(day=day, membership=await membership_for(session, user, day.trip_id))


DayMemberDep = Annotated[DayAccess, Depends(require_day_member)]


async def require_day_editor(access: DayMemberDep) -> DayAccess:
    ensure_editor(access.membership)
    return access


DayEditorDep = Annotated[DayAccess, Depends(require_day_editor)]


# --- Routes keyed by stop_id -------------------------------------------------


@dataclass(frozen=True)
class StopAccess:
    stop: Stop
    day: Day
    membership: Membership


async def require_stop_editor(stop_id: uuid.UUID, user: CurrentUserDep, session: SessionDep) -> StopAccess:
    stop = await session.get(Stop, stop_id)
    if stop is None:
        raise AppError(ErrorCode.NOT_FOUND, "Stop not found.")
    day = await session.get(Day, stop.day_id)
    if day is None:
        raise AppError(ErrorCode.NOT_FOUND, "Day not found.")
    membership = ensure_editor(await membership_for(session, user, day.trip_id))
    return StopAccess(stop=stop, day=day, membership=membership)


StopEditorDep = Annotated[StopAccess, Depends(require_stop_editor)]
