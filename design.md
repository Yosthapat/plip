# Plip — design

Clickable prototype: https://claude.ai/artifact/FJ2pojvHAnm27eAqDC1S1k

The prototype is the reference for layout, spacing and behaviour. Match it, using real data and real APIs.

## Look and feel

The look is a warm paper scrapbook:

- a cream background
- black ink with 2 px outlines
- pill-shaped controls
- a serif display face for headings
- one pastel color per feature (Plan, Diary, Share)

Don't use gradients, drop shadows on cards, left-border accent cards or emoji. The only shadow is the one on the share card.

## Brand

- **Name:** Plip. In the UI, write it in `--font-display` at 26 px.
- **Logo mark:** a 30 px circle filled with `--plan`, with a 2 px `--ink` border. Inside is the folded-map glyph (`logo` in the icon list), 15 px, stroke 2.4.

## Tokens (`src/styles/tokens.css`)

```css
:root {
  /* color */
  --bg: #F8F6F1;          /* page background */
  --surface: #FFFFFF;     /* cards, inactive chips */
  --ink: #141414;         /* text, borders, active controls */
  --muted: #5F5F5F;       /* secondary text: 5.5:1 on --bg */
  --line: #E4E0D6;        /* row dividers, nav top border */
  --plan: #FFD562;        /* Plan, logo, pins, "mine" reactions */
  --remember: #D6E6F5;    /* weather card, selected day, Diary nav */
  --share: #E9E0F7;       /* Share */
  --save: #DCE8D5;
  --night: #2B2F45;       /* photo tiles shot after dark */
  --share-backdrop: #1E1E1E;

  /* category tints (stop thumbnails, photo tiles) */
  --cat-sight: #D6E6F5;
  --cat-food: #FFE6B0;
  --cat-view: #DCE8D5;
  --cat-stay: #E9E0F7;
  --cat-transport: #F1E3D3;

  /* avatars */
  --avatar-1: #E9E0F7;
  --avatar-2: #FFE1DC;

  /* type */
  --font-display: 'Instrument Serif', Georgia, serif;
  --font-ui: Inter, system-ui, sans-serif;

  /* shape */
  --radius-pill: 999px;
  --radius-card: 22px;
  --radius-tile: 14px;
  --border: 2px solid var(--ink);
  --border-thin: 1.5px solid var(--ink);

  /* spacing: 4 px scale */
  --s1: 4px; --s2: 8px; --s3: 12px; --s4: 16px; --s5: 20px; --s6: 24px; --s8: 32px;
}
```

Fonts come from Google Fonts: `Instrument Serif` (regular and italic) and `Inter` (400, 500, 600, 700).

### Type scale

| Role | Font | Size / line height | Notes |
| --- | --- | --- | --- |
| Screen title (day title, "Diary") | display | 44–48 / 1.02 | `<h1>` |
| Section title ("Day plan", group heads, sheet titles) | display | 26–30 / 1.1 | `<h2>` |
| Big number (weather temp) | display | 46 / 1 | |
| Quote (feelings, share card) | display italic | 16–22 / 1.2 | |
| Eyebrow label (`JAPAN · DAY 3 OF 8 · SAT 12 DEC`) | ui 600 | 11, letter-spacing 0.12em | uppercase, `--muted` |
| Body, stop names | ui 600 | 15 | |
| Meta, captions | ui 400 | 12–13 | `--muted` |
| Buttons, chips | ui 600 | 13–14 | |

## Components

| Component | Spec |
| --- | --- |
| `PillButton` | Min height 44 (primary actions 50–52). `--border`, `--radius-pill`. Variants: primary (`--ink` bg, `--bg` text), secondary (`--surface` bg). Optional leading icon, 14–16 px. |
| `Segmented` | A 2-option pill with `--border`, 3 px padding and a 3 px gap. The active option has an `--ink` background and `--bg` text; the inactive one is transparent. Used for Scrapbook/Feelings and Whole day/One place. |
| `Chip` | Min height 44, 14–16 px horizontal padding, `--border-thin` or `--border`. Selected: `--ink` bg. Unselected: `--surface`. In "excluded" state: struck through, `--muted` text. |
| `DayStrip` cell | 54 × 86, `--border`, radius 16, scrolls horizontally with the scrollbar hidden. Shows `D3`, `12 Dec`, an 18 px weather icon and the high temperature. Selected: `--remember` bg. The selected cell scrolls into view. |
| `WeatherCard` | `--remember` bg, `--radius-card`, 18 px padding. Left: a 40 px icon, the temperature (46 px display) and "Clear · Tokyo". Right, aligned right at 13 px: "H 11° · L 3°", "Sunset 16:31", "Rain 10%". Without a forecast it shows one quiet line with the calendar icon: "Forecast closer to the date", or "Weather isn't available for this day". The DayStrip cell then shows "–" instead of the icon and temperature. |
| `StopRow` | Grid `46px 52px 1fr auto 44px`, 8 px gap, 1 px `--line` bottom border. Columns: time (13/600) · 52 px tinted thumbnail (radius 14) with a 26 px category icon · name (15/600, one line, ellipsis) over "Sight · 7°" · reaction button · ↗ maps link. |
| Reaction button | 44 × 44 minimum, `--border-thin`, pill. A smile icon plus a count, hidden when 0. Reacted by me: `--plan` bg. |
| `TravelGap` | Between rows, indented 58 px. A 14 px bus icon and "≈ 2 h 6 min ride", 12 px `--muted`. |
| `PhotoTile` | Square, radius 14, tinted by category (`--night` after dark, with a light icon). Pin button top right: 44 px hit area, 28 px circle, `--plan` when pinned. Love pill bottom left: heart and count, `--plan` when I loved it. Caption below: name (13/600) and time, or `D2 · 13:00` when not sorted by day. |
| `FeelingCard` | `--surface`, `--border-thin`, radius 20, 16 px padding. A 32 px avatar, the name and "Day 3 · Tokyo to Fuji", then the text in display italic at 22. |
| `BottomNav` | Fixed bottom, `--bg`, 1 px `--line` top border, padding `12 16 22`. Three equal pills (Plan, Diary, Share), 48 high. The active one is filled: Plan `--plan`, Diary `--remember`. Share opens the ShareSheet for the current day. |
| `BottomSheet` | Scrim `rgba(20,20,20,.45)`. The sheet is `--bg` with a 26 px top radius and padding `20 20 28`. Title in display at 30, and a close button. |
| `Toast` | Centered, 104 px above the bottom. `--ink` bg, `--bg` text, pill, 13/600. `role="status"`. Hides after 1.8 s. |

## Icons

Inline SVG with `viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, round caps and joins. Stroke width is 1.5–2.4, depending on size. Wrap them in one `<Icon name>` component.

| Name | Path `d` |
| --- | --- |
| logo | `M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15` |
| sun | `M12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10M12 1v3M12 20v3M1 12h3M20 12h3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1` |
| part | `M8 2v1.5M2.5 7H1M3.8 3.8l1 1M11.8 7.6A4 4 0 1 0 4.6 10M9 20h8a3.5 3.5 0 0 0 .4-7A5 5 0 0 0 8 13a3.5 3.5 0 0 0 1 7z` |
| cloud | `M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 9.5 4.3 4.3 0 0 0 7 18z` |
| rain | `M7 15h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 6.5 4.3 4.3 0 0 0 7 15zM8 18l-1 3M12 18l-1 3M16 18l-1 3` |
| sight | `M12 2v3M8.5 22L12 5l3.5 17M10 14h4M6 22h12M10.6 10h2.8` |
| food | `M3 11h18a9 9 0 0 1-18 0zM8 22h8M9 3c-1 1.5 1 2.5 0 4.5M13 3c-1 1.5 1 2.5 0 4.5` |
| view | `M2 20l7-12 4 6 3-4 6 10z` |
| stay | `M3 6v14M3 14h18v6M21 14v-2a3 3 0 0 0-3-3h-7v5M7 10.5h.01` |
| transport | `M6 3h12a2 2 0 0 1 2 2v10a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V5a2 2 0 0 1 2-2zM4 11h16M8 21l2-3M16 21l-2-3` |
| smile | `M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M8.5 14a4 4 0 0 0 7 0M9 9.5h.01M15 9.5h.01` |
| heart | `M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z` |
| pin | `M12 17v5M8 3h8l-1 5 3 3v2H6v-2l3-3z` |
| bus | `M5 4h14v12H5zM5 11h14M7 19v2M17 19v2M5 16h14v3H5z` |
| external | `M7 17L17 7M8 7h9v9` |
| plus | `M12 5v14M5 12h14` |
| close | `M6 6l12 12M18 6L6 18` |
| calendar | `M4 5h16v16H4zM4 10h16M8 3v4M16 3v4` |
| book | `M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11` |
| share | `M12 15V3M7 8l5-5 5 5M5 13v7h14v-7` |
| download | `M12 3v12M7 10l5 5 5-5M5 21h14` |
| pencil | `M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4` |

## Screens

### Day plan (`/trips/:tripId/days/:dayIndex`)

From top to bottom, with 20 px side padding and an 18 px gap between blocks:

1. **Header row:** the logo and "Plip" on the left. Member avatars on the right: 34 px, overlapping by 10 px, with a 2 px `--bg` ring.
2. **Eyebrow:** `JAPAN · DAY 3 OF 8 · SAT 12 DEC`.
3. **Day title:** the `<h1>`. Tap the pencil to rename the day.
4. **Summary:** "3 stops · ≈ 93 km in straight lines".
5. **DayStrip:** bleeds to the screen edges. Tapping a day changes the route and everything below it.
6. **WeatherCard.**
7. **Heading row:** "Day plan" with a 2 px `--ink` rule under it, and a primary "+ Add" pill on the right.
8. **Stop list:** a StopRow per stop, with a TravelGap between each pair.
9. **Full-width primary link:** "Open the whole day in Google Maps ↗".

Interactions:

- Tapping a reaction toggles it (optimistic update).
- ↗ opens Google Maps in a new tab.
- "+ Add" opens `AddStopSheet`:
  - Place search field (Nominatim results in a list under the field)
  - Time input
  - Category chips: Sight, Food, View, Stay, Transport
  - "Add to Day N" button, disabled until a place is chosen
- After adding, the list re-sorts by time and the toast says "Added to Day N".
- Long-press a row, or drag its time (the drag handle), to reorder (M3). The time also works as a keyboard handle: ↑/↓ move the stop one place.
  - The list stays sorted by time, so the dropped stop gets a time between its new neighbours, and the toast says "Moved to 11:30" (rules in `plan.md`, "Reordering").
  - While a row is lifted it gets a `--surface` background and a 2 px `--ink` outline (no shadow), and the travel gaps hide until the new order is saved.
- Tapping a row opens the same sheet to edit the stop, with "Remove stop" (tap twice to confirm).
- Viewers see the list without Add, rename, drag or reaction buttons.

### Diary (`/trips/:tripId/diary`)

1. **Eyebrow:** `JAPAN · 2 TRAVELERS · 13 PHOTOS`.
2. **Title:** "Diary" (`<h1>`).
3. **Segmented control:** Scrapbook / Feelings.
4. **Scrapbook:**
   - Sort chips: By day / Newest / Most loved. The active chip is filled.
   - **By day:** one group per day that has photos. The heading reads `Day 2 — Old Tokyo`, with the title part in italic `--muted`. A "Share day" pill sits on the right. Below is a 3-column grid, gaps 10 × 8.
   - **Newest / Most loved:** a single group with no share button.
5. **Feelings:** a list of FeelingCards, newest day first, with a composer at the top (M5).

### Share as image (full-screen overlay)

- `--share-backdrop` background, with a close button at the top right.
- **Share card preview:**
  - 286 px wide on screen, rotated −1.5°, white, with padding `18 16 14`.
  - Eyebrow: `JAPAN · DAY 3 · SAT 12 DEC` (9 px).
  - Title: the day title in display at 28, or the place name in One place mode.
  - Hero tile: 170 px tall, with a caption tag at the bottom right ("Tokyo Tower · 08:30").
  - Thumbnails: the other included stops, in a 4-column grid.
  - The first feeling of the day as the quote (Whole day mode only).
  - The route on a dashed top rule: "08:30 Tokyo Tower → 10:30 Oshino Hakkai → …".
  - "Plip" centered at the bottom.
  - The export renders the same card at 1080 × 1350.
- **Controls panel** (`--bg`, 26 px top radius):
  1. "Share as image" (`<h2>`).
  2. Segmented: Whole day / One place.
  3. Day chips D1–D8: 44 px circles that scroll horizontally. Changing the day resets the exclusions and the star.
  4. Hint: "TAP TO LEAVE ONE OUT", or "TAP A PLACE TO FEATURE IT" in One place mode.
  5. Stop chips:
     - Whole day: toggles exclusion. The last remaining stop can't be excluded, and a toast says so.
     - One place: picks the single place.
  6. Whole day mode only: "TAP ONE TO MAKE IT THE STAR", with 56 px tiles. The star tile gets a double ring: 3 px `--bg`, then 3 px `--ink`.
  7. Two buttons: "Download PNG" (secondary) and "Share" (primary, Web Share API).

## Accessibility

- Text contrast must be at least 4.5:1. `--muted` on `--bg` and on `--surface` passes; don't go lighter.
- Every icon-only control has an `aria-label`. Examples: "React to Tokyo Tower", "Pin Oshino Hakkai", "Close".
- Stop chips use `aria-pressed`. Segmented controls use `role="tablist"` / `aria-selected` in production.
- Every touch target is at least 44 × 44, including the pin and love buttons on photo tiles (the visual is smaller; the hit area isn't).
- Respect `prefers-reduced-motion`: no tilt animation on the share card.
