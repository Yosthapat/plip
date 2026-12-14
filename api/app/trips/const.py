from enum import StrEnum

INVITE_CODE_LENGTH = 10


class MemberRole(StrEnum):
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"

MAX_TRIP_DAYS = 60
