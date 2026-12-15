from datetime import date, timedelta
from typing import Any


def open_meteo_payload(start: date, days: int, code: int = 0) -> dict[str, Any]:
    """An Open-Meteo /v1/forecast answer: highs 11°, lows 3°, warmest at 14:00."""
    dates = [start + timedelta(days=i) for i in range(days)]
    hours = [f"{d.isoformat()}T{h:02d}:00" for d in dates for h in range(24)]
    temps = [3 + 8 * max(0.0, 1 - abs(h - 14) / 8) for _ in dates for h in range(24)]
    return {
        "daily": {
            "time": [d.isoformat() for d in dates],
            "weather_code": [code] * days,
            "temperature_2m_max": [11.2] * days,
            "temperature_2m_min": [2.8] * days,
            "precipitation_probability_max": [10] * days,
            "sunset": [f"{d.isoformat()}T16:31" for d in dates],
        },
        "hourly": {"time": hours, "temperature_2m": temps},
    }
