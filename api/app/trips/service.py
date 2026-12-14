import secrets
import string

from app.trips.const import INVITE_CODE_LENGTH

_INVITE_ALPHABET = string.ascii_letters + string.digits + "-_"


def generate_invite_code() -> str:
    """10 random URL-safe characters."""
    return "".join(secrets.choice(_INVITE_ALPHABET) for _ in range(INVITE_CODE_LENGTH))
