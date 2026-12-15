from enum import StrEnum

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
HTTP_TIMEOUT_SECONDS = 10.0

# Open-Meteo forecasts today plus 15 days, and looks back at most 92 days.
FORECAST_DAYS = 16
PAST_DAYS = 92

CACHE_TTL_SECONDS = 3 * 3600
# After a failed call, don't ask again for this long (page loads stay fast while it's down).
FAILURE_BACKOFF_SECONDS = 5 * 60
CACHE_MAX_ENTRIES = 5000

# Stop temperature without hourly data: lo + (hi − lo) × max(0, 1 − |hour − PEAK_HOUR| / SPREAD_HOURS)
PEAK_HOUR = 14
SPREAD_HOURS = 8

DAILY_FIELDS = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunset"
HOURLY_FIELDS = "temperature_2m"


class WeatherIcon(StrEnum):
    SUN = "sun"
    PART = "part"
    CLOUD = "cloud"
    RAIN = "rain"


class WeatherStatus(StrEnum):
    OK = "ok"
    # More than FORECAST_DAYS ahead: "Forecast closer to the date".
    TOO_FAR = "too_far"
    # Open-Meteo is down, or the day is too far back.
    UNAVAILABLE = "unavailable"


ICON_LABELS: dict[WeatherIcon, str] = {
    WeatherIcon.SUN: "Clear",
    WeatherIcon.PART: "Partly cloudy",
    WeatherIcon.CLOUD: "Cloudy",
    WeatherIcon.RAIN: "Rain",
}


def icon_for_code(code: int) -> WeatherIcon:
    """WMO weather_code → icon (plan.md): 0–1 sun, 2 part, 3/45/48 cloud, 51+ rain."""
    if code <= 1:
        return WeatherIcon.SUN
    if code == 2:
        return WeatherIcon.PART
    if code < 51:
        return WeatherIcon.CLOUD
    return WeatherIcon.RAIN
