SESSION_COOKIE = "plip_session"
SESSION_ALGORITHM = "HS256"

GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = frozenset({"accounts.google.com", "https://accounts.google.com"})
GOOGLE_CERTS_TTL_SECONDS = 3600

# Avatar fills, all from tokens.css (--avatar-1, --avatar-2, --save, --remember, --cat-food, --cat-transport).
AVATAR_COLORS = ("#E9E0F7", "#FFE1DC", "#DCE8D5", "#D6E6F5", "#FFE6B0", "#F1E3D3")

DISPLAY_NAME_MAX = 80
