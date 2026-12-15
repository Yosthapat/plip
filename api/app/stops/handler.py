import uuid

from pydantic import BaseModel, Field, model_validator

from app.geo.distance import TravelMode
from app.stops.const import NAME_MAX, TIME_PATTERN, StopCategory


class StopOut(BaseModel):
    id: uuid.UUID
    position: int
    time: str = Field(description="HH:MM")
    name: str
    category: StopCategory
    lat: float
    lng: float
    place_url: str | None
    note: str | None
    reaction_count: int
    my_reaction: str | None
    temperature: int | None = Field(description="°C at the stop's time; null without a forecast")


class GapOut(BaseModel):
    """The trip from one stop to the next."""

    km: float
    mode: TravelMode
    minutes: int
    label: str


class StopCreate(BaseModel):
    time: str = Field(pattern=TIME_PATTERN)
    name: str = Field(min_length=1, max_length=NAME_MAX)
    category: StopCategory
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    place_url: str | None = Field(default=None, max_length=2000)
    note: str | None = Field(default=None, max_length=500)


class StopUpdate(BaseModel):
    time: str | None = Field(default=None, pattern=TIME_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=NAME_MAX)
    category: StopCategory | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    place_url: str | None = Field(default=None, max_length=2000)
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def check_coordinates(self) -> "StopUpdate":
        if (self.lat is None) != (self.lng is None):
            raise ValueError("lat and lng must change together")
        return self


class StopOrderIn(BaseModel):
    stop_ids: list[uuid.UUID]
    # The stop that was dragged. If its time no longer fits between its new neighbours, it gets a new one.
    moved_stop_id: uuid.UUID | None = None


class RetimedStopOut(BaseModel):
    stop_id: uuid.UUID
    name: str
    time: str
