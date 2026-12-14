import uuid
from datetime import date
from typing import Self

from pydantic import BaseModel, Field, model_validator

from app.trips.const import MAX_TRIP_DAYS, MemberRole


class MemberOut(BaseModel):
    user_id: uuid.UUID
    display_name: str
    initial: str
    avatar_color: str
    role: MemberRole


class TripOut(BaseModel):
    id: uuid.UUID
    title: str
    country: str
    base_city: str
    base_lat: float
    base_lng: float
    start_date: date
    end_date: date
    timezone: str
    day_count: int
    invite_code: str
    my_role: MemberRole
    members: list[MemberOut]


class TripCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=1, max_length=80)
    base_city: str = Field(min_length=1, max_length=120)
    base_lat: float = Field(ge=-90, le=90)
    base_lng: float = Field(ge=-180, le=180)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        if (self.end_date - self.start_date).days + 1 > MAX_TRIP_DAYS:
            raise ValueError(f"a trip can be at most {MAX_TRIP_DAYS} days")
        return self


class TripUpdate(BaseModel):
    """Dates can't change yet (see Later in plan.md)."""

    title: str | None = Field(default=None, min_length=1, max_length=120)
    country: str | None = Field(default=None, min_length=1, max_length=80)
    base_city: str | None = Field(default=None, min_length=1, max_length=120)
    base_lat: float | None = Field(default=None, ge=-90, le=90)
    base_lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def check_coordinates(self) -> Self:
        if (self.base_lat is None) != (self.base_lng is None):
            raise ValueError("base_lat and base_lng must change together")
        return self


class JoinPreviewOut(BaseModel):
    title: str
    country: str
    base_city: str
    start_date: date
    end_date: date
    day_count: int
    members: list[MemberOut]
