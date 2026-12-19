# Pixel design — 0.96" OLED SSD1315 (128 × 64)

Weather clock with two screen layouts:

- **Option 1** — one place, full screen
- **Option 2** — two places, side by side (vertical split)

Every screen shows **time, date, weather icon, weather status and temperature**.

> Drawing scale: 1 character ≈ 2 px wide. The exact positions are in the tables.
> Two-colour modules: y 0–15 is **yellow**, y 16–63 is **blue**. Headers sit in the yellow zone in both layouts.

---

## Option 1 — one place

The time is the hero element: tall 20 × 32 digits fill most of the screen.

```
 x=0                                                          x=127
+----------------------------------------------------------------+
| AMSTERDAM                                      WED 09 DEC 2026 |  y=2   city + date, 6x8
|----------------------------------------------------------------|  y=13  line
|     ██     ██████████        ██     ██████████       .--.      |  y=16
|   ████     ██         ▪▪   ████             ██       .(    ).  |        TIME 20x32 digits
|     ██     ██████████        ██           ██         (___.__)  |        x=0..93
|     ██     ██      ██ ▪▪     ██         ██                     |        icon 24x24 @ x=101,y=16
|   ██████   ██████████      ██████       ██             +7°C    |  y=42  temp 6x8 under icon
|----------------------------------------------------------------|  y=51  line
| CLOUDY                                    H 9°  L 3°   HUM 82% |  y=54  status + details, 6x8
+----------------------------------------------------------------+
```

| Element | Font | x | y | Size (px) |
|---|---|---|---|---|
| City | 6×8 | 0 | 2 | ≤ 10 chars = 60 × 8 |
| Date | 6×8 | right-aligned (127) | 2 | "WED 09 DEC 2026" = 90 × 8 |
| Line | – | 0–127 | 13 | 128 × 1 |
| **Time HH:MM** | **20×32** (e.g. `u8g2_font_logisoso32_tn`) | 0 | 16 | ≈ 94 × 32 |
| Weather icon | bitmap | 101 | 16 | 24 × 24 |
| Temperature | 6×8 | centred under icon (≈ 101) | 42 | "+7°C" = 24 × 8 |
| Line | – | 0–127 | 51 | 128 × 1 |
| **Weather status** | 6×8 | 0 | 54 | ≤ 8 chars |
| High / low + humidity | 6×8 | right-aligned (127) | 54 | ≈ 78 × 8 |

---

## Option 2 — two places, vertical split

Each half is 63 px wide. To make the time stand out, it is drawn **inverted**: a white bar with black digits.

> **Amended 2026-12-12:** the time is no longer inverted (the always-lit white bar would burn in). Blue zone of each column, as glyph tops: time `logisoso18` at y 20, separator line at y 42 (x+2, 58 px), 16 px icon at (x+1, 44), temperature in `6x10` at (x+20, 44), status in `5x7` at (x+20, 53). The lowest pixel is row 59, leaving room for the burn-in shift down. The yellow header (city y 0, date y 8) shifts sideways only. It uses 12 × 20 digits, taller than the earlier 12 × 16 ones.

```
 x=0                       x=63 x=64                       x=127
+-------------------------------+-------------------------------+
| AMSTERDAM                     | NEW YORK                      |  y=0   city, 6x8
| WED 09 DEC                    | WED 09 DEC                    |  y=8   date, 6x8
|-------------------------------+-------------------------------|  y=16  (yellow → blue)
| ┌───────────────────────────┐ | ┌───────────────────────────┐ |  y=17  INVERTED BAR
| │   █   █████     █   █████ │ | │   █   █████     █   █████ │ |        filled white box
| │  ██   █     ▪  ██       █ │ | │  ██   █   █ ▪  ██       █ │ |        61 x 22 px
| │   █   █████     █      █  │ | │   █   █   █     █      █  │ |        black digits 12x20
| │   █   █   █ ▪   █     █   │ | │   █   █   █ ▪   █     █   │ |
| │  ███  █████    ███    █   │ | │  ███  █████    ███    █   │ |
| └───────────────────────────┘ | └───────────────────────────┘ |  y=38
|  .--.                         | \ | /                         |  y=40  icon 16x16
| (____)  +7°                   | -(_)-  -2°                    |        temp 12x16 (size 2)
|          CLOUDY               | \ | /   SUNNY                 |
|                               |                               |  
+-------------------------------+-------------------------------+  y=63
```

Both columns use the same layout. Left: `col_x = 0`. Right: `col_x = 65`.

| Element | Font | x | y | Size (px) |
|---|---|---|---|---|
| City | 6×8 | col_x + 1 | 0 | ≤ 10 chars = 60 × 8 |
| Date | 6×8 | col_x + 1 | 8 | "WED 09 DEC" = 60 × 8 |
| Vertical line | – | 63 | 0–63 | 1 × 64 |
| **Time bar** (filled white) | – | col_x + 0 | 17 | 62 × 22 |
| **Time HH:MM** (black on white) | **12×20** (e.g. `u8g2_font_logisoso20_tn`) | col_x + 4 | 18 | ≈ 55 × 20 |
| Weather icon | bitmap | col_x + 1 | 40 | 16 × 16 |
| Temperature | 12×16 (size 2) | col_x + 22 | 40 | "+7°" = 36 × 16 |
| **Weather status** | 6×8 | col_x + 1 | 57 | ≤ 10 chars |

> Temperature uses 3 characters at size 2 ("+7°", "-2°", "23°"). For values like "-12°", draw the temperature at 6×8 so it fits.

---

## Weather status → icon map

Short labels that fit both layouts (≤ 8 chars). The icon codes match OpenWeatherMap's `weather[0].main` / icon IDs.

| Status text | Icon (16×16 and 24×24) | OpenWeatherMap |
|---|---|---|
| `CLEAR` / `SUNNY` | sun | 01d |
| `CLEAR` (night) | moon | 01n |
| `P.CLOUDY` | sun + cloud | 02d / 02n |
| `CLOUDY` | cloud | 03x / 04x |
| `DRIZZLE` | cloud + dots | 09x (Drizzle) |
| `RAIN` | cloud + drops | 10x / 09x |
| `STORM` | cloud + bolt | 11x |
| `SNOW` | snowflake | 13x |
| `FOG` / `MIST` | horizontal lines | 50x |
| `NO DATA` | `?` box | fetch failed |

---

## Implementation notes

- **Inverted time (Option 2):** draw the box first, then flip the draw colour:
  - U8g2: `drawBox(x, 17, 62, 22)` → `setDrawColor(0)` → `drawStr(...)` → `setDrawColor(1)`
  - Adafruit GFX: `fillRect(x, 17, 62, 22, WHITE)` → `setTextColor(BLACK)`
- **Degree sign:** the default Adafruit font has no `°`. Use CP437 char 247, or draw `drawCircle(x, y, 1)`.
- **Colon:** steady, not blinking.
- **Date per column (Option 2):** the date is shown in each column on purpose, because two time zones can be on different dates.
- **Switching layouts:** long-press a button, or rotate the two screens every 5–10 s.
- **Burn-in:** OLEDs burn in static content. The firmware keeps the screen dim all the time with `setContrast()` and shifts the drawing 1 px every 3 minutes (layout 2's yellow header sideways only).
