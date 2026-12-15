# Plip — build plan

A mobile-first web app with three parts:

- **Plan:** a day-by-day trip planner.
- **Diary:** a photo diary of the trip, shared with everyone on it.
- **Share:** turns any day into a postcard-style image.

The clickable prototype is listed in `design.md`.

## MVP scope

**In:**

- Create a trip with a date range. The app creates one Day per date.
- Invite people with a link.
- Day plan for each day:
  - stops with times
  - per-day weather
  - straight-line distance and estimated travel time between stops
  - links that open Google Maps
- Upload photos to a stop. They show up in the Diary.
- Emoji reactions on stops and photos.
- Pin photos.
- Short "feelings" notes for each day.
- Share a day, or a single place, as a 1080 × 1350 PNG.

**Later (not MVP):** interactive map, real routing, native apps, push notifications, offline mode, expenses, packing lists.

- **Weather at each stop's own place:** M4 uses the trip's base city for the whole day, so a day trip far from it (Hakone from Tokyo) shows the city's weather.

- **Deploy, free plans only (no paid services):**
  - Web app: Cloudflare Pages, on its free `*.pages.dev` domain.
  - Same-origin API: a Cloudflare Pages Function on `/api/*` forwards to the API. That keeps the JWT cookie first-party, which browsers need now that they block third-party cookies.
  - API: Render free web service. It sleeps after 15 min idle, and the first request then takes about 1 min.
  - Postgres: Neon free plan (1 GB, scales to zero, no card). Not Render's free Postgres, which expires after 30 days.
  - Photos: Cloudflare R2 free tier (10 GB, free egress). Cloudflare may ask for a payment method to enable R2. If that's not acceptable, use Supabase Storage (S3-compatible, 1 GB free) instead.
  - Sign-in: a Google OAuth client ID from Google Cloud Console (free). Add the production origin to its authorized JavaScript origins.
- **Change a trip's dates after it's created:** adding or removing days, and what happens to the stops on a removed day.

## Data model

Every table has `id` (UUID), `created_at` and `updated_at`.

Relationships:

- Trip 1–n TripMember
- Trip 1–n Day
- Day 1–n Stop
- Stop 1–n Photo
- Day 1–n Feeling
- Reactions target either a Stop or a Photo

| Table | Fields | Notes |
| --- | --- | --- |
| `users` | `display_name`, `email`, `avatar_color`, `initial` | Sign in with Google. Users are matched by their verified Google email. |
| `trips` | `owner_id`, `title`, `country`, `base_city`, `base_lat`, `base_lng`, `start_date`, `end_date`, `timezone`, `cover_photo_id?`, `invite_code` | `invite_code`: 10 random URL-safe characters |
| `trip_members` | `trip_id`, `user_id`, `role` (`owner` \| `editor` \| `viewer`) | unique (`trip_id`, `user_id`) |
| `days` | `trip_id`, `day_index`, `date`, `title?` | Created automatically from the date range. unique (`trip_id`, `day_index`) |
| `stops` | `day_id`, `position`, `time` (HH:MM), `name`, `category` (`sight` \| `food` \| `view` \| `stay` \| `transport`), `lat`, `lng`, `place_url?`, `note?` | List order comes from `time`; `position` breaks ties |
| `photos` | `stop_id`, `uploader_id`, `storage_key`, `width`, `height`, `taken_at?`, `caption?`, `is_pinned` | |
| `reactions` | `target_type` (`stop` \| `photo`), `target_id`, `user_id`, `emoji` | unique (`target_type`, `target_id`, `user_id`): one per user per target |
| `feelings` | `day_id`, `user_id`, `text` (≤ 280 chars) | Shown on the Feelings tab and as the quote on share cards |
| `share_cards` | `day_id`, `mode` (`day` \| `place`), `stop_id?`, `hero_stop_id?`, `excluded_stop_ids` (uuid[]) | Stores the last choice. The image itself is rendered on the client. |

### Computed values (not stored)

- **Day distance:** sum of the haversine distances between consecutive stops, in km.
  - Label: `≈ 93 km in straight lines`
- **Travel gap between two stops:**
  - Under 1.5 km: walking at 4.5 km/h, labelled `≈ 12 min walk`.
  - Otherwise: riding at 45 km/h, labelled `≈ 2 h 6 min ride`.
  - The minimum is 3 min.
- **Reordering (drag changes the time):** the list is always sorted by time, so dropping a stop between two others gives it a time between theirs:
  - halfway between its new neighbours, rounded to 5 min (10:00 and 13:00 → 11:30);
  - dropped first: 1 h before the next stop (not before 00:00); dropped last: 1 h after the previous one (not after 23:55);
  - if it already fits where it was dropped, it keeps its time. Stops with the same time keep the dragged order (`position`).
  - The toast says the new time: "Moved to 11:30".
- **Stop temperature:** the hourly temperature from Open-Meteo at the stop's time. With no hourly data, interpolate: `lo + (hi − lo) × max(0, 1 − |hour − 14| / 8)`.

## API (`/api/v1`)

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/auth/config` | The Google client ID, and whether dev sign-in is on |
| POST | `/auth/google` | Sign in with Google. Body `{ "credential": "<Google ID token>" }`. Sets a JWT in an httpOnly cookie. |
| POST | `/auth/dev-login` | Dev only (`APP_ENV=dev`): sign in by email without Google. 404 otherwise. |
| POST | `/auth/logout` | Clear the cookie |
| GET | `/me` | The current user |
| GET, POST | `/trips` | List my trips; create a trip (creates its days) |
| GET, PATCH, DELETE | `/trips/{trip_id}` | Read, edit or delete a trip. Only the owner can delete. |
| GET | `/trips/join/{invite_code}` | Trip preview for the join page (title, dates, members). No sign-in needed. |
| POST | `/trips/join/{invite_code}` | Join a trip as an editor |
| GET | `/trips/{trip_id}/days` | All days, each with a weather summary (for the D1–Dn strip) |
| GET, PATCH | `/days/{day_id}` | Day detail with stops, distance, gaps and weather; rename the day |
| POST | `/days/{day_id}/stops` | Add a stop |
| PATCH, DELETE | `/stops/{stop_id}` | Edit or delete a stop |
| PUT | `/days/{day_id}/stops/order` | Reorder the day's stops; body `{ "stop_ids": [...], "moved_stop_id": "…" }`. Stops stay sorted by time, so a stop dropped out of time order gets a new time (see "Reordering" below). Returns the day and the stops whose time changed. |
| POST | `/stops/{stop_id}/photos/upload-url` | Get a presigned PUT URL |
| POST | `/stops/{stop_id}/photos` | Confirm an upload and save its metadata |
| PATCH, DELETE | `/photos/{photo_id}` | Edit the caption or pin; delete a photo |
| GET | `/trips/{trip_id}/diary?sort=day\|newest\|loved` | Photos with reaction counts, grouped by day when `sort=day` |
| PUT, DELETE | `/reactions` | Set or clear my reaction. Body `{target_type, target_id, emoji}` |
| GET, POST | `/days/{day_id}/feelings` | List or write feelings for a day |
| GET, PUT | `/days/{day_id}/share-card` | Read or save the share-card settings |
| GET | `/geo/search?q=&near_lat=&near_lng=` | Place search, proxied to Nominatim. `near_*` (the trip's base city) puts nearby results first. |

Errors always use `{"error": {"code": "...", "message": "..."}}`. The codes are:

- `unauthorized` (401: not signed in)
- `not_member`
- `read_only`
- `not_found`
- `validation`
- `upstream_unavailable`

## External services

| Service | Use | Notes |
| --- | --- | --- |
| Open-Meteo `/v1/forecast` | Daily: `weather_code`, `temperature_2m_max`, `temperature_2m_min`, `precipitation_probability_max`, `sunset`. Hourly: `temperature_2m`. | Free, no key. Forecasts cover about 16 days. Days further out show "Forecast closer to the date". Cache by (lat, lng, date) for 3 h. |
| Google Identity Services | The "Sign in with Google" button in the browser | Free. The browser gets an ID token; the API checks its signature against Google's public keys (`https://www.googleapis.com/oauth2/v3/certs`, cached), plus `aud`, `iss`, expiry and `email_verified`. |
| Nominatim (OpenStreetMap) | Place search for the trip's base city and when adding a stop | 1 request/s at most. Send a real `User-Agent`. Call it from the backend only. |
| Google Maps URLs | Open one stop, or the whole day as a route | `https://www.google.com/maps/search/?api=1&query=lat,lng` and `https://www.google.com/maps/dir/?api=1&travelmode=transit&origin=…&destination=…&waypoints=a%7Cb`. No key needed. |
| S3-compatible storage | Photos | Uploads go straight from the browser through a presigned PUT. The client resizes to ≤ 2048 px on the long side (JPEG 0.85) first. |

Open-Meteo's WMO `weather_code` maps to four icons, defined in `weather/const.py`:

| Codes | Icon |
| --- | --- |
| 0–1 | `sun` |
| 2 | `part` |
| 3, 45, 48 | `cloud` |
| 51 and above | `rain` |

## Repo layout

```text
plip/
  .env.example        one .env at the root, read by api/ and web/
  README.md
  CLAUDE.md  plan.md  design.md
  api/
    pyproject.toml
    app/
      main.py  config.py  db.py  deps.py  errors.py
      auth/ trips/ days/ stops/ photos/ reactions/ feelings/ share/
      weather/   const.py  generator.py  cache.py
      geo/       generator.py  distance.py
      storage/   s3.py
    migrations/
    tests/
      unit/
      integration/
  web/
    src/
      api/  types/  stores/  composables/  styles/
      pages/        TripListPage, DayPlanPage, DiaryPage, JoinPage
      components/
        trip/       TripHeader, MemberAvatars, DayStrip, WeatherCard
        plan/       StopRow, TravelGap, AddStopSheet
        diary/      DiaryTabs, SortChips, PhotoGrid, PhotoTile, FeelingCard
        share/      ShareSheet, ShareCard, StopChips, StarPicker
        ui/         PillButton, Segmented, Chip, BottomSheet, BottomNav, Toast, Icon
```

Routes:

- `/signin`
- `/trips`
- `/trips/new`
- `/trips/:tripId/days/:dayIndex` (the default tab)
- `/trips/:tripId/diary`
- `/join/:inviteCode`

## Milestones

### M1 — Scaffold

Build:

- The monorepo, run locally without Docker: Postgres 16, the API (`pdm run dev`) and the web app (`npm run dev`, proxying `/api` to the API).
- PDM and npm scripts as listed in `CLAUDE.md`.
- The first Alembic migration, covering every table.
- `tokens.css`, the `Icon` component and `/health`.
- A seed script that loads the sample trip in the appendix.

Acceptance:

- [x] `pdm run dev` and `npm run dev` serve the web app, and `GET /api/v1/health` returns 200 (directly and through the Vite proxy).
- [x] `pdm run seed` creates the Japan sample trip with 8 days.

### M2 — Auth and trips

Build:

- Sign in with Google (the Google Identity Services button). In dev, `/auth/dev-login` signs in without Google.
- The trip list and the create-trip form. The base city comes from `/geo/search` (Nominatim), and the trip's timezone is worked out from its coordinates.
- Automatic Day creation, the invite link and the join page.
- `require_member` on every trip-scoped route.

Acceptance:

- [x] A trip from 10–17 Dec gets exactly 8 days, with `day_index` 0–7.
- [x] A non-member calling any trip-scoped route gets 403 `not_member`.
- [x] A viewer making any write call gets 403 `read_only`.

### M3 — Day plan

Build:

- The DayStrip, the day header (with an editable title) and the stop list.
- `AddStopSheet`: place search through Nominatim, time and category.
- Edit and delete stops; drag to reorder. Dragging changes the stop's time (see "Reordering").
- TravelGap labels and the day distance.
- Reactions on stops (a smile; viewers see the count but can't react).
- Google Maps links for one stop and for the whole day.

Acceptance:

- [x] Stops always show sorted by time, and the order survives a reload.
- [x] Unit test: the haversine distance from Tokyo Tower (35.6586, 139.7454) to Oshino Hakkai (35.4606, 138.8330) is between 80 and 90 km.
- [x] Unit test: a 0.8 km gap shows as a walk, and an 85 km gap shows as `≈ 1 h 53 min ride`.
- [x] Tapping a reaction again removes it. Each user has one reaction per stop.

### M4 — Weather

Build:

- The weather icon and high temperature on each DayStrip cell.
- The WeatherCard: high/low, sunset and chance of rain.
- A temperature on each stop.
- A 3-hour cache.
- Weather is for the trip's base city (the card reads "Clear · Tokyo"). One Open-Meteo call covers every uncached date of the trip, in the trip's time zone.
- After a failed call, the API waits 5 min before asking Open-Meteo again, so pages stay fast while it's down. Days more than 92 days back show the same quiet fallback.

Acceptance:

- [x] A day more than 16 days ahead shows "Forecast closer to the date", without an error.
- [x] A second request inside 3 h doesn't call Open-Meteo. The integration test checks this with `respx` call counts.
- [x] If Open-Meteo is down, the plan still loads and the weather card shows a quiet fallback.

### M5 — Photos and diary

Build:

- Presigned uploads, with client-side resizing and EXIF `DateTimeOriginal` read through `exifr`.
- The Scrapbook grid.
- Sorting: By day, Newest and Most loved.
- Pinning, and the love reaction on photos.
- The Feelings tab, with a composer.
- Each day group's "Share day" button.

Acceptance:

- [ ] A 12 MB phone photo is stored at ≤ 2048 px on its long side.
- [ ] "Most loved" sorts by reaction count, highest first. "Newest" sorts by day, then time, newest first.
- [ ] Feelings longer than 280 characters are rejected with 422 `validation`.

### M6 — Share as image

Build:

- The ShareSheet:
  - the Whole day / One place switch
  - day chips
  - stop chips that leave a stop out (or, in One place mode, pick the place)
  - the star picker
- ShareCard rendering at 1080 × 1350 with `html-to-image`.
- Download PNG, and the Web Share API where the browser has it.
- Saving the last settings to `share_cards`.

Acceptance:

- [ ] The PNG is exactly 1080 × 1350 px and leaves out every excluded stop.
- [ ] The last stop can't be excluded. A toast says "Keep at least one place".
- [ ] Reopening the sheet for the same day restores the last settings.

## Appendix — seed data

This is the sample trip used by the prototype and `pdm run seed`.

- Trip: Japan, base city Tokyo, 2026-12-10 to 2026-12-17.
- Members:
  - U "You" (`#E9E0F7`)
  - P "Ploy" (`#FFE1DC`)

The table's coordinates are rounded. Real places should come from Nominatim.

| Day | Date | Title | Stops (time · name · category · lat, lng) |
| --- | --- | --- | --- |
| D1 | Thu 10 Dec | Arrive in Tokyo | 15:00 Narita Airport · transport · 35.772, 140.393 / 18:30 Shinjuku hotel · stay · 35.690, 139.700 / 20:00 Omoide Yokocho · food · 35.693, 139.699 |
| D2 | Fri 11 Dec | Old Tokyo | 10:00 Asakusa streets · sight · 35.7148, 139.7967 / 13:00 Ichiran Shinjuku · food · 35.6909, 139.7027 / 16:00 Shibuya Sky · view · 35.6585, 139.7022 / 19:00 Tokyo Tower night · sight · 35.6586, 139.7454 |
| D3 | Sat 12 Dec | Tokyo to Fuji | 08:30 Tokyo Tower · sight · 35.6586, 139.7454 / 10:30 Oshino Hakkai · view · 35.4606, 138.8330 / 19:00 Late-night ramen · food · 35.4875, 138.8075 |
| D4 | Sun 13 Dec | Lake Kawaguchi | 09:00 Kawaguchiko lakeside · view · 35.5167, 138.7516 / 12:30 Hoto lunch · food · 35.4988, 138.7686 / 15:00 Onsen hotel · stay · 35.4870, 138.7796 |
| D5 | Mon 14 Dec | Rainy Hakone | 10:00 Open-Air Museum · sight · 35.2446, 139.0512 / 13:00 Owakudani · view · 35.2440, 139.0196 / 17:00 Ryokan · stay · 35.2333, 139.1066 |
| D6 | Tue 15 Dec | Back to the city | 10:00 Odawara Station · transport · 35.2564, 139.1551 / 14:00 Yanaka Ginza · food · 35.7275, 139.7660 / 17:00 Ueno Park · sight · 35.7156, 139.7745 |
| D7 | Wed 16 Dec | Kamakura day | 09:30 Great Buddha · sight · 35.3167, 139.5358 / 12:30 Komachi-dori · food · 35.3194, 139.5502 / 15:30 Enoshima · view · 35.2994, 139.4803 |
| D8 | Thu 17 Dec | Fly home | 09:00 Tsukiji Outer Market · food · 35.6655, 139.7707 / 14:00 Haneda Airport · transport · 35.5494, 139.7798 |

Seed feelings:

| Day | Author | Text |
| --- | --- | --- |
| D3 | You | "Clear broth, perfect egg." |
| D3 | Ploy | "Fuji finally came out at 10:40. Worth the early train." |
| D2 | You | "Shibuya at dusk was worth the queue." |
| D2 | Ploy | "Ichiran booths are my new personality." |
| D1 | Ploy | "Tiny bar, smoky skewers, no regrets." |
