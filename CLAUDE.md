# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A desk weather clock. A CasaOS Docker app (`backend/`, `frontend/` — not built yet) serves time-zone + weather data for 1–2 places; an Arduino Uno WiFi Rev2 (`firmware_arduino/`) polls it and draws it on a 0.96" 128×64 SSD1315 OLED. The web UI also picks the screen layout.

- Design: `docs/superpowers/specs/2026-12-09-firmware-design.md` — includes the **device↔server JSON contract v1** (`GET /api/display`) the backend must serve, and the wiring table.
- Pixel spec: `firmware_arduino/Pixel design.md` (the design doc lists 3 amendments; layout 2's time font is `logisoso18`, not 20, because 20 doesn't fit the 62 px column; the time is plain white-on-black, no inverted bar; temperature + status stack beside the icon — see the 2026-12-12 amendment).

## Firmware architecture

C++ classes throughout, no heap (`new`, `std::string`, STL) — 6 KB RAM; text lives in fixed `char[]` buffers. Split so most logic is host-testable:

- `firmware_arduino/lib/core/` — no `Arduino.h`; compiled for both board and host (one PlatformIO library, sorted into subfolders; include as `"clock/LocalTime.h"` etc. — `lib/core` is the include root):
  - `contract/DisplayData`, `contract/Place` — contract v1 parsing; `parse()` clamps/truncates and leaves the object untouched on failure.
  - `clock/LocalTime` — epoch + UTC offset → local date/time and its text.
  - `clock/DeviceClock` — wrap-safe clock anchored to server time; `rebase()` hourly survives long outages.
  - `schedule/PollPolicy` — retry backoff (failed polls block ~10 s inside WiFiNINA) and the latched 30-min NO DATA state.
  - `schedule/BurnIn` (1 px shift; layout 2 header shifts sideways only), `weather/Weather` (icon mapping, temperature text, `IconId`).
- `firmware_arduino/src/` — only `main.cpp` at the top (creates one `WeatherClockApp`); everything else in subfolders, included as `"app/…"`, `"net/…"`, `"display/…"` (`build_flags = -I src`):
  - `app/WeatherClockApp` — owns everything and coordinates: poll → `DisplayData::parse` → `renderer.setTwoPlaces(data.twoPlaces())`; once per second builds a `Frame` and calls `renderer.draw`.
  - `net/ServerClient` — WiFi (WiFiNINA) + HTTP only.
  - `display/Renderer` — owns `OnePlaceLayout` (Option 1) and `TwoPlaceLayout` (Option 2), both subclasses of abstract `Layout` (which also holds shared protected draw helpers); a bool picks which draws. Knows nothing about WiFi.
  - `display/Icons` + generated `display/IconData.h` — edit `tools/gen_icons.py` and rerun it instead of editing the header.
- U8g2 runs in page-buffer mode (`_1_` constructor, software SPI); never switch to the `_F_` full buffer.

## Commands

From `firmware_arduino/`:

```bash
pio test -e native                    # host unit tests (lib/core)
pio test -e native -f test_contract   # one suite (test_local_time, test_contract, test_view)
pio run                               # build for the board; check RAM/Flash summary
pio run -t upload && pio device monitor   # flash + serial log (9600 baud)
```

Before building for the board, copy `include/secrets.example.h` to `include/secrets.h` (git-ignored) and fill in WiFi + server host/port.

From the repo root:

```bash
python3 tools/fake_server.py --layout 2 --places 2   # stand-in for the CasaOS app on :8080
python3 tools/fake_server.py --city1 "VERY LONG CITY NAME" --temp1 -12
tools/preview/run.sh                                 # render real layouts to tools/preview/out/*.png (needs `pio run` once)
python3 tools/gen_icons.py [--preview]               # regenerate src/display/IconData.h
```

`tools/preview` compiles the real layout classes against U8g2's C core through a small `U8G2` shim (`tools/preview/shim/U8g2lib.h`); if layouts start using a new U8G2 method, add it to the shim.
