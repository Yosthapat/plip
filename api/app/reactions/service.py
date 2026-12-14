import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Day, Reaction, Stop
from app.reactions.const import ReactionEmoji, ReactionTarget


async def trip_id_for_target(session: AsyncSession, target_type: ReactionTarget, target_id: uuid.UUID) -> uuid.UUID | None:
    """The trip a reaction target belongs to, or None if it doesn't exist."""
    if target_type is ReactionTarget.STOP:
        return await session.scalar(
            select(Day.trip_id).join(Stop, Stop.day_id == Day.id).where(Stop.id == target_id)
        )
    return None  # photos arrive in M5


async def set_reaction(
    session: AsyncSession, target_type: ReactionTarget, target_id: uuid.UUID, user_id: uuid.UUID, emoji: ReactionEmoji
) -> None:
    stmt = insert(Reaction).values(target_type=target_type, target_id=target_id, user_id=user_id, emoji=emoji.value)
    await session.execute(
        stmt.on_conflict_do_update(
            constraint="uq_reactions_target_user", set_={"emoji": stmt.excluded.emoji, "updated_at": func.now()}
        )
    )
    await session.commit()


async def clear_reaction(
    session: AsyncSession, target_type: ReactionTarget, target_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    await session.execute(
        delete(Reaction).where(
            Reaction.target_type == target_type, Reaction.target_id == target_id, Reaction.user_id == user_id
        )
    )
    await session.commit()


async def reaction_state(
    session: AsyncSession, target_type: ReactionTarget, target_id: uuid.UUID, user_id: uuid.UUID
) -> tuple[int, ReactionEmoji | None]:
    where = (Reaction.target_type == target_type, Reaction.target_id == target_id)
    count = await session.scalar(select(func.count()).select_from(Reaction).where(*where))
    mine = await session.scalar(select(Reaction.emoji).where(*where, Reaction.user_id == user_id))
    return int(count or 0), ReactionEmoji(mine) if mine else None
