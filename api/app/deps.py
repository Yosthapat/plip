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
from app.models import Trip, TripMember, User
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


async def require_member(trip_id: uuid.UUID, user: CurrentUserDep, session: SessionDep) -> Membership:
    """Every trip-scoped route depends on this: 404 if the trip is gone, 403 if you're not on it."""
    trip = await session.get(Trip, trip_id)
    if trip is None:
        raise AppError(ErrorCode.NOT_FOUND, "Trip not found.")
    role = await session.scalar(
        select(TripMember.role).where(TripMember.trip_id == trip_id, TripMember.user_id == user.id)
    )
    if role is None:
        raise AppError(ErrorCode.NOT_MEMBER, "You're not a member of this trip.")
    return Membership(trip=trip, user=user, role=role)


MemberDep = Annotated[Membership, Depends(require_member)]


async def require_editor(membership: MemberDep) -> Membership:
    """Write routes: viewers are read-only."""
    if membership.role == MemberRole.VIEWER:
        raise AppError(ErrorCode.READ_ONLY, "Viewers can't change this trip.")
    return membership


EditorDep = Annotated[Membership, Depends(require_editor)]


async def require_owner(membership: EditorDep) -> Membership:
    if membership.role != MemberRole.OWNER:
        raise AppError(ErrorCode.READ_ONLY, "Only the trip's owner can do that.")
    return membership


OwnerDep = Annotated[Membership, Depends(require_owner)]
