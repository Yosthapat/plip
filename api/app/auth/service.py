import hashlib
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.const import AVATAR_COLORS, DISPLAY_NAME_MAX, SESSION_ALGORITHM
from app.models import User


class InvalidSessionError(Exception):
    pass


def issue_session_token(user_id: uuid.UUID, secret: str, days: int, now: datetime | None = None) -> str:
    issued = now or datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": issued, "exp": issued + timedelta(days=days)}
    return jwt.encode(payload, secret, algorithm=SESSION_ALGORITHM)


def read_session_token(token: str, secret: str) -> uuid.UUID:
    try:
        claims = jwt.decode(token, secret, algorithms=[SESSION_ALGORITHM], options={"require": ["exp", "sub"]})
        return uuid.UUID(str(claims["sub"]))
    except (jwt.PyJWTError, ValueError) as exc:
        raise InvalidSessionError(str(exc)) from exc


def avatar_color_for(email: str) -> str:
    digest = hashlib.sha256(email.encode()).digest()
    return AVATAR_COLORS[digest[0] % len(AVATAR_COLORS)]


def display_name_for(email: str, name: str | None) -> str:
    cleaned = (name or "").strip() or email.split("@", 1)[0]
    return cleaned[:DISPLAY_NAME_MAX]


def initial_for(display_name: str) -> str:
    first = next((ch for ch in display_name if ch.isalnum()), "?")
    return first.upper()


async def get_or_create_user(session: AsyncSession, email: str, name: str | None) -> User:
    email = email.strip().lower()
    user = await session.scalar(select(User).where(User.email == email))
    if user is not None:
        return user
    display_name = display_name_for(email, name)
    user = User(
        email=email,
        display_name=display_name,
        initial=initial_for(display_name),
        avatar_color=avatar_color_for(email),
    )
    session.add(user)
    await session.commit()
    return user


async def get_user(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    return await session.get(User, user_id)
