NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_MIN_INTERVAL_SECONDS = 1.0
SEARCH_RESULT_LIMIT = 6
SEARCH_CACHE_TTL_SECONDS = 24 * 3600
SEARCH_CACHE_MAX_ENTRIES = 500
QUERY_MIN_LENGTH = 2
QUERY_MAX_LENGTH = 120

# Travel gaps between stops (plan.md, "Computed values")
EARTH_RADIUS_KM = 6371.0088
WALK_MAX_KM = 1.5
WALK_SPEED_KMH = 4.5
RIDE_SPEED_KMH = 45.0
MIN_GAP_MINUTES = 3

# Search bias around the trip's base: half-size of the viewbox, in degrees.
NEAR_VIEWBOX_DEGREES = 1.0
