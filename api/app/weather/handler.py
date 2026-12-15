from pydantic import BaseModel

from app.weather.const import WeatherIcon, WeatherStatus


class WeatherOut(BaseModel):
    """A day's weather at the trip's base city. Only `status` is set unless it's "ok"."""

    status: WeatherStatus
    icon: WeatherIcon | None = None
    label: str | None = None
    place: str | None = None
    high: int | None = None
    low: int | None = None
    rain_chance: int | None = None
    sunset: str | None = None
