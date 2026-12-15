"""SQLAlchemy models for every table in plan.md.

Enums and constants live in each domain module's const.py.
"""

import uuid
from datetime import date, datetime, time
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.feelings.const import FEELING_MAX_LENGTH
from app.reactions.const import ReactionTarget
from app.share.const import ShareMode
from app.stops.const import StopCategory
from app.trips.const import INVITE_CODE_LENGTH, MemberRole


def _pg_enum(enum_cls: type[StrEnum], name: str) -> Enum:
    return Enum(enum_cls, name=name, values_callable=lambda e: [m.value for m in e])


class User(Base):
    __tablename__ = "users"

    display_name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    avatar_color: Mapped[str] = mapped_column(String(7))
    initial: Mapped[str] = mapped_column(String(2))


class Trip(Base):
    __tablename__ = "trips"

    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    country: Mapped[str] = mapped_column(String(80))
    base_city: Mapped[str] = mapped_column(String(120))
    base_lat: Mapped[float] = mapped_column(Double)
    base_lng: Mapped[float] = mapped_column(Double)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    timezone: Mapped[str] = mapped_column(String(64))
    cover_photo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("photos.id", ondelete="SET NULL", use_alter=True, name="fk_trips_cover_photo_id"),
        nullable=True,
    )
    invite_code: Mapped[str] = mapped_column(String(INVITE_CODE_LENGTH), unique=True)

    __table_args__ = (CheckConstraint("end_date >= start_date", name="ck_trips_date_range"),)


class TripMember(Base):
    __tablename__ = "trip_members"

    trip_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[MemberRole] = mapped_column(_pg_enum(MemberRole, "member_role"))

    __table_args__ = (UniqueConstraint("trip_id", "user_id", name="uq_trip_members_trip_user"),)


class Day(Base):
    __tablename__ = "days"

    trip_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"))
    day_index: Mapped[int] = mapped_column(Integer)
    date: Mapped[date] = mapped_column(Date)
    title: Mapped[str | None] = mapped_column(String(120), nullable=True)

    __table_args__ = (UniqueConstraint("trip_id", "day_index", name="uq_days_trip_day_index"),)


class Stop(Base):
    __tablename__ = "stops"

    day_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("days.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    time: Mapped[time] = mapped_column(Time)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[StopCategory] = mapped_column(_pg_enum(StopCategory, "stop_category"))
    lat: Mapped[float] = mapped_column(Double)
    lng: Mapped[float] = mapped_column(Double)
    place_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class Photo(Base):
    __tablename__ = "photos"

    stop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stops.id", ondelete="CASCADE"), index=True)
    uploader_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    storage_key: Mapped[str] = mapped_column(String(512), unique=True)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    taken_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    caption: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class Reaction(Base):
    __tablename__ = "reactions"

    target_type: Mapped[ReactionTarget] = mapped_column(_pg_enum(ReactionTarget, "reaction_target"))
    target_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    emoji: Mapped[str] = mapped_column(String(32))

    __table_args__ = (
        UniqueConstraint("target_type", "target_id", "user_id", name="uq_reactions_target_user"),
    )


class Feeling(Base):
    __tablename__ = "feelings"

    day_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("days.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(FEELING_MAX_LENGTH))

    __table_args__ = (
        CheckConstraint(f"char_length(text) <= {FEELING_MAX_LENGTH}", name="ck_feelings_text_length"),
    )


class ShareCard(Base):
    __tablename__ = "share_cards"

    day_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("days.id", ondelete="CASCADE"), unique=True)
    mode: Mapped[ShareMode] = mapped_column(_pg_enum(ShareMode, "share_mode"))
    stop_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stops.id", ondelete="SET NULL"), nullable=True
    )
    hero_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stops.id", ondelete="SET NULL"), nullable=True
    )
    excluded_stop_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), default=list, server_default=text("'{}'::uuid[]")
    )
