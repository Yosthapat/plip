import uuid

from pydantic import BaseModel

from app.reactions.const import ReactionEmoji, ReactionTarget


class ReactionIn(BaseModel):
    target_type: ReactionTarget
    target_id: uuid.UUID
    emoji: ReactionEmoji


class ReactionClearIn(BaseModel):
    target_type: ReactionTarget
    target_id: uuid.UUID


class ReactionStateOut(BaseModel):
    target_type: ReactionTarget
    target_id: uuid.UUID
    count: int
    my_reaction: ReactionEmoji | None
