# Weather-clock firmware — design

Date: 2026-12-09
Scope: `firmware_arduino/` only. The CasaOS backend/frontend are separate, later projects; this doc fixes the contract they must serve.

## Intent

A desk weather clock. A CasaOS Docker app (later) fetches time zone + weather for one or two places the user picks in a web UI. An Arduino Uno WiFi Rev2 pulls that data over WiFi and draws it on a 0.96" 128×64 SSD1315 OLED (SPI). The web UI also chooses which screen layout the device shows. The firmware is a thin display: all weather fetching, place lookup and text shaping happen on the server.

## Goals

- Draw both layouts from `firmware_arduino/Pixel design.md` (the pixel spec — follow its tables), with the amendments below.
  - Layout 1: one place, full screen. With two places configured, rotate between them.
  - Layout 2: two places side by side.
- Layout, places and rotation interval are controlled by the server; changes appear on the next poll.
- The clock keeps ticking locally between polls and through WiFi/server outages.
- Recover by itself from WiFi drops and server restarts, with no reset.

## Non-goals

- No weather API calls, geocoding, or JSON from third parties on the device.
- No on-device configuration UI, buttons, or captive portal (WiFi creds are compile-time).
- No night dimming / brightness control (possible later via an extra JSON field).
- No OTA updates.

## Anti-goals

- Clock freezing or blanking when the network is down.
- Text overflowing / overlapping on screen for any valid server value.
- Running out of RAM (6 KB) — no full-frame buffer, no large JSON documents.

## Constraints

- Board: Arduino Uno WiFi Rev2 (ATmega4809: 48 KB flash, 6 KB SRAM), PlatformIO env `uno_wifi_rev2`, WiFi via the on-board NINA-W102 (`WiFiNINA`).
- Display: SSD1315 0.96" 128×64, 7-pin SPI module (GND VCC D0 D1 RES DC CS). SSD1315 is command-compatible with SSD1306.
- Module may be two-colour (rows 0–15 yellow); the pixel spec already accounts for this.

## Approaches considered (transport)

| | How | Trade-off |
|---|---|---|
| **A — device polls HTTP (chosen)** | Device GETs a small JSON from the server every `poll` seconds | Simplest, self-healing, no extra containers. Changes appear with up to one poll interval delay. |
| B — MQTT push | Broker container; device subscribes | Instant updates, but extra container, extra library, persistent connection on 6 KB RAM. |
| C — device runs HTTP server | Server POSTs to device | Instant, but server must track the device's (DHCP) IP. |

User picked **A**.

## Decisions

### Wiring (my call)

Software SPI on header pins, so the OLED is independent of the NINA module's SPI bus and wires to the normal digital header:

| OLED | Uno WiFi Rev2 |
|---|---|
| GND | GND |
| VCC | 5V (module has regulator; use 3.3V if the module says 3.3V-only) |
| D0 (SCK) | D13 |
| D1 (MOSI) | D11 |
| RES | D8 |
| DC | D9 |
| CS | D10 |

Pins live in one config header so they can be changed. Software SPI is fast enough for ~1 redraw/s with a page buffer.

### Libraries

- `olikraus/U8g2` — constructor `U8G2_SSD1306_128X64_NONAME_1_4W_SW_SPI` (page buffer, 128 B).
- `arduino-libraries/WiFiNINA`.
- `bblanchon/ArduinoJson` v7 — parse from the stream with a filter-free, size-bounded document (payload < 512 B).

Fonts: `u8g2_font_logisoso32_tn` (layout 1 time), `u8g2_font_logisoso20_tn` (layout 2 time), a 6×8 font (e.g. `u8g2_font_6x10_tr` / `u8g2_font_5x8_tr`, must contain `°` or draw a 1-px circle), and a 12×16 font for layout-2 temperature. If flash gets tight, drop to `_tn`/`_tr` variants first.

### Device ↔ server contract (v1)

Device sends `GET http://<SERVER_HOST>:<SERVER_PORT>/api/display` (plain HTTP/1.0 or 1.1 with `Connection: close`).

Response `200`, `Content-Type: application/json`, body < 512 bytes:

```json
{
  "v": 1,
  "layout": 1,
  "rotate": 8,
  "poll": 60,
  "utc": 1765280000,
  "places": [
    { "city": "AMSTERDAM", "tz": 3600, "temp": 7, "hi": 9, "lo": 3, "hum": 82, "icon": "04d", "status": "CLOUDY" },
    { "city": "NEW YORK",  "tz": -18000, "temp": -2, "hi": 1, "lo": -5, "hum": 60, "icon": "01d", "status": "SUNNY" }
  ]
}
```

| Field | Meaning |
|---|---|
| `v` | Contract version; device ignores responses with an unknown `v`. |
| `layout` | `1` or `2`. |
| `rotate` | Seconds per place when layout 1 has two places (clamp 3–60). |
| `poll` | Seconds until next poll (clamp 10–600; default 60 before first success). |
| `utc` | Current Unix time, seconds. |
| `places` | 1 or 2 entries. Extra entries ignored. |
| `city` | Uppercase, server pre-shortened to ≤ 10 chars. Device truncates anyway. |
| `tz` | Current UTC offset in seconds **including DST** (server recomputes every poll, so DST changes apply automatically). |
| `temp`/`hi`/`lo` | Integer °C. |
| `hum` | Integer %. |
| `icon` | OpenWeatherMap icon id (`01d`, `04n`, …). Device maps to a bitmap per the spec's icon table; unknown → `?` box. |
| `status` | Uppercase label ≤ 8 chars (e.g. `P.CLOUDY`). Server chooses it; device truncates. |

The server owns uppercase/shortening; the device only defends against overflow.

### Device behaviour

- **Time:** on each successful poll store `utc` and `millis()`; current time = stored utc + elapsed. Per place, local time = utc + `tz`. Date (weekday, day, month) computed on device from epoch (civil-from-days), English 3-letter names.
- **Redraw:** once per second. The colon is steady (blinking dropped 2026-12-12).
- **Layout fallback:** `layout: 2` with only one place → draw layout 1. Layout 1 with two places → rotate every `rotate` s.
- **Startup:** splash screen showing state: `WIFI...` → `SERVER...` → first data. Before any data, nothing else is shown.
- **Failures:** WiFi lost → reconnect attempts in the background (non-blocking, don't freeze the clock for long; HTTP timeout ≤ 3 s). Failed poll → keep last data, retry after `poll`. If no successful poll for 30 min, weather area shows the `NO DATA` icon/status but the clock keeps running.
- **Burn-in:** the screen runs dimmed all the time (`OLED_CONTRAST` in `config.h`), and the drawing shifts by an offset cycling through (0,0),(1,0),(1,1),(0,1) every 3 minutes. Layout 2 (2026-12-12): its yellow-zone header (city, date) has no spare row, so it shifts sideways only — the old full shift pushed the date into the blue zone and cut off the status line. Its blue zone keeps the bottom rows free; `tools/preview/run.sh` fails if an unshifted frame lights row 63.

### Amendments to `Pixel design.md`

1. **Layout 1 header:** date is `WED 09 DEC` (no year). City (≤ 60 px) + date (60 px) fits 128 px; the spec's `WED 09 DEC 2026` would not.
2. **Layout 2 status row:** y = 56 (top) instead of 57, so 8-px text ends at row 63.
3. **Layout 2 temperature:** size-2 font when the text is ≤ 3 chars (`+7°`, `-2°`, `23°`), else 6×8 (per spec note).

### Code structure

- Everything is C++ classes (user request, 2026-12-09): `lib/core` holds `DisplayData`/`Place`, `LocalTime`, `DeviceClock`, `PollPolicy`, `Weather`, `BurnIn`; `src/` has only `main.cpp` plus `app/`, `net/`, `display/` subfolders.
- Hardware-free logic (contract parsing into `DisplayData`, clamping, epoch→date, icon-code→icon-id, text truncation, layout choice/rotation) in plain C++ under `lib/` so it compiles for both the board and the host.
- Hardware code in `src/`: a `ServerClient` class (WiFi + HTTP only) and the drawing classes below; `main.cpp` coordinates them.
- Drawing is object-oriented (user's request): an abstract `Layout` base class with two subclasses, `OnePlaceLayout` (Option 1) and `TwoPlaceLayout` (Option 2). A `Renderer` class owns one of each as members and a `bool twoPlaces_` that picks which one draws; `main` sets the bool from the server's `layout` after each poll.
- `include/secrets.h` (git-ignored) holds `WIFI_SSID`, `WIFI_PASS`, `SERVER_HOST`, `SERVER_PORT`; `include/secrets.example.h` is committed.
- `[env:native]` in `platformio.ini` for host unit tests (`pio test -e native`) of the logic layer.
- `tools/fake_server.py`: a tiny Python HTTP server returning sample JSON (switchable layout/places) so the firmware can be developed before the CasaOS app exists.

## Left to the builder

- Exact icon bitmap art (16×16 and 24×24 for each row in the spec's icon table).
- Exact choice of the 6×8 / 12×16 fonts within the size constraints.
- Module internals: splitting into files, naming.
- Verify flash/RAM fit after first full build; trim fonts if needed.
