# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A desk weather clock. A CasaOS Docker app (`backend/`, `frontend/` — not built yet) serves time-zone + weather data for 1–2 places; an Arduino Uno WiFi Rev2 (`firmware_arduino/`) polls it and draws it on a 0.96" 128×64 SSD1315 OLED. The web UI also picks the screen layout.

- Design: `docs/superpowers/specs/2026-12-09-firmware-design.md` — includes the **device↔server JSON contract v1** (`GET /api/display`) the backend must serve, and the wiring table.
- Pixel spec: `firmware_arduino/Pixel design.md` (the design doc lists 3 amendments; layout 2's time font is `logisoso18`, not 20, because 20 doesn't fit the 62 px bar).

## Firmware architecture

Split so most logic is host-testable:

- `firmware_arduino/lib/core/` — no `Arduino.h`; compiled for both board and host. Contract parsing (`Contract`, clamps/truncation, a failed parse never touches the last good data), epoch→local date (`CivilTime`), and view decisions (`View`: wrap-safe clock, layout fallback, rotation, 30-min staleness, burn-in shift, icon mapping, temperature text).
- `firmware_arduino/src/` — hardware:
  - `ServerClient` — WiFi (WiFiNINA) + HTTP only.
  - `Renderer` — owns `OnePlaceLayout` (Option 1) and `TwoPlaceLayout` (Option 2), both subclasses of abstract `Layout`; a bool picks which draws. Knows nothing about WiFi.
  - `main.cpp` coordinates: poll → `parseDisplayJson` → `renderer.setTwoPlaces(effectiveLayout(...) == 2)`; once per second builds a `Frame` and calls `renderer.draw`.
- U8g2 runs in page-buffer mode (`_1_` constructor, software SPI) — 6 KB RAM board; never switch to the `_F_` full buffer.
- `src/IconData.h` is generated — edit `tools/gen_icons.py` and rerun it instead.

## Commands

From `firmware_arduino/`:

```bash
pio test -e native                    # host unit tests (lib/core)
pio test -e native -f test_contract   # one suite (test_civil_time, test_contract, test_view)
pio run                               # build for the board; check RAM/Flash summary
pio run -t upload && pio device monitor   # flash + serial log (115200)
```

Before building for the board, copy `include/secrets.example.h` to `include/secrets.h` (git-ignored) and fill in WiFi + server host/port.

From the repo root:

```bash
python3 tools/fake_server.py --layout 2 --places 2   # stand-in for the CasaOS app on :8080
python3 tools/fake_server.py --city1 "VERY LONG CITY NAME" --temp1 -12
tools/preview/run.sh                                 # render real layouts to tools/preview/out/*.png (needs `pio run` once)
python3 tools/gen_icons.py [--preview]               # regenerate src/IconData.h
```

`tools/preview` compiles the real layout classes against U8g2's C core through a small `U8G2` shim (`tools/preview/shim/U8g2lib.h`); if layouts start using a new U8G2 method, add it to the shim.
