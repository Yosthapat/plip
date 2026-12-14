from enum import StrEnum

TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"
NAME_MAX = 200

# When a drag puts a stop at the very top or bottom of the day, it lands this far from its neighbour.
EDGE_STEP_MINUTES = 60
# New times snap to this many minutes.
SNAP_MINUTES = 5
LAST_MINUTE_OF_DAY = 23 * 60 + 55


class StopCategory(StrEnum):
    SIGHT = "sight"
    FOOD = "food"
    VIEW = "view"
    STAY = "stay"
    TRANSPORT = "transport"
