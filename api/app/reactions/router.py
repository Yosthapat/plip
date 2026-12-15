import uuid

from fastapi import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import CurrentUserDep, SessionDep, ensure_editor, membership_for
from app.errors import AppError, ErrorCode
from app.models import User
from app.reactions.const import ReactionTarget
from app.reactions.handler import ReactionClearIn, ReactionIn, ReactionStateOut
from app.reactions.service import clear_reaction, reaction_state, set_reaction, trip_id_for_target

router = APIRouter(tags=["reactions"])


async def _require_target_editor(
    session: AsyncSession, user: User, target_type: ReactionTarget, target_id: uuid.UUID
) -> None:
    trip_id = await trip_id_for_target(session, target_type, target_id)
    if trip_id is None:
        raise AppError(ErrorCode.NOT_FOUND, "Nothing to react to.")
    ensure_editor(await membership_for(session, user, trip_id))


async def _state(
    session: AsyncSession, user: User, target_type: ReactionTarget, target_id: uuid.UUID
) -> ReactionStateOut:
    count, mine = await reaction_state(session, target_type, target_id, user.id)
    return ReactionStateOut(target_type=target_type, target_id=target_id, count=count, my_reaction=mine)


@router.put("/reactions", response_model=ReactionStateOut)
async def put_reaction(data: ReactionIn, user: CurrentUserDep, session: SessionDep) -> ReactionStateOut:
    await _require_target_editor(session, user, data.target_type, data.target_id)
    await set_reaction(session, data.target_type, data.target_id, user.id, data.emoji)
    return await _state(session, user, data.target_type, data.target_id)


@router.delete("/reactions", response_model=ReactionStateOut)
async def delete_reaction(data: ReactionClearIn, user: CurrentUserDep, session: SessionDep) -> ReactionStateOut:
    await _require_target_editor(session, user, data.target_type, data.target_id)
    await clear_reaction(session, data.target_type, data.target_id, user.id)
    return await _state(session, user, data.target_type, data.target_id)
