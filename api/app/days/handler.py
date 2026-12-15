import uuid
from datetime import date

from pydantic import BaseModel, Field

from app.stops.handler import GapOut, RetimedStopOut, StopOut
from app.weather.handler import WeatherOut


class DaySummaryOut(BaseModel):
    id: uuid.UUID
    day_index: int
    date: date
    title: str | None
    stop_count: int
    weather: WeatherOut


class DayDetailOut(BaseModel):
    id: uuid.UUID
    trip_id: uuid.UUID
    day_index: int
    date: date
    title: str | None
    can_edit: bool
    stops: list[StopOut] = Field(description="Sorted by time, then position")
    gaps: list[GapOut] = Field(description="gaps[i] is between stops[i] and stops[i + 1]")
    distance_km: float
    distance_label: str
    weather: WeatherOut


class DayUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=120)


class ReorderOut(BaseModel):
    day: DayDetailOut
    retimed: list[RetimedStopOut]
