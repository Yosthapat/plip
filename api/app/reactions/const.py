from enum import StrEnum


class ReactionTarget(StrEnum):
    STOP = "stop"
    PHOTO = "photo"


class ReactionEmoji(StrEnum):
    """Stored in reactions.emoji. The UI draws these as icons (no emoji in the UI)."""

    SMILE = "smile"
    HEART = "heart"
