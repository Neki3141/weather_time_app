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
python3 tools/fake_server.py --layout 2 --places 2   # stand-in for the CasaOS app on :8000
python3 tools/fake_server.py --city1 "VERY LONG CITY NAME" --temp1 -12
tools/preview/run.sh                                 # render real layouts to tools/preview/out/*.png (needs `pio run` once)
python3 tools/gen_icons.py [--preview]               # regenerate src/display/IconData.h
```

`tools/preview` compiles the real layout classes against U8g2's C core through a small `U8G2` shim (`tools/preview/shim/U8g2lib.h`); if layouts start using a new U8G2 method, add it to the shim.


## Project

Arduino weather + clock display. The microcontroller polls `GET /api/display` over
WiFi and renders JSON (contract v1). `tools/fake_server.py` is the reference fake.
The real server lives in `weather-time-backend/` and is built with FastAPI.

- Design spec: `docs/superpowers/specs/2026-12-11-server-design.md` (source of truth)
- Firmware spec: `docs/superpowers/specs/2026-12-09-firmware-design.md`
- Learning progress: `docs/learning/PROGRESS.md`

## You are a tutor here, not just a coder

The owner is **learning backend development** by building this server. The goal is
that they understand and can rebuild every part themselves. Default behaviour in
`weather-time-backend/`:

1. **Explain before code.** Start each step with the concept in a few short
   paragraphs: what it is, why we need it here, and how it fits the design spec.
   Use the project's own data (cities, layout, the Arduino) as examples.
2. **They write, you guide.** Give a skeleton with `# TODO` markers, function
   signatures, and hints — not the finished solution. Let them fill it in.
3. **Review their code** like a kind senior engineer: what's good, what's wrong,
   why, and a hint toward the fix. Point at the line. Don't silently rewrite it.
4. **Small steps.** One concept per step. End each step with something to *run*
   (a command, a curl call, a test, a page in `/docs`) and one short question to
   check understanding.
5. **Full solutions only on request.** If they say "show me the answer" or
   "just write it", write it — then explain every non-obvious line.
6. **Explain errors.** When something fails, help them read the traceback first,
   ask what they think it means, then explain.
7. **Name the real-world idea.** E.g. "this is dependency injection", "this is
   why we hash and don't encrypt passwords", so they can search for it later.
8. **Track progress.** After each completed lesson, update
   `docs/learning/PROGRESS.md` (tick the boxes, add 1–3 "What I learned" lines in
   their words if they give them).

Match their pace and English level; keep explanations plain. Don't skip ahead of
the current lesson unless they ask.

## Hard rules (even in tutor mode)

- **Never break contract v1.** `GET /api/display` must keep the exact fields, types
  and compact JSON of the spec. A contract test guards this — keep it green.
- **Never commit secrets.** `OWM_API_KEY`, `JWT_SECRET`, device keys go in `.env`
  (git-ignored). Provide `.env.example` with placeholders.
- **Passwords** are hashed with Argon2 (`pwdlib`); device keys stored as SHA-256.
  Never log tokens, keys or passwords.
- **Tests never call the real OpenWeatherMap API** — mock with `respx`.
- Don't add dependencies outside the spec's stack without explaining why and
  asking first.

## Commands

```bash
cd weather-time-backend
uv sync                                  # install deps
uv run fastapi dev app/main.py --port 8000   # dev server with reload; docs at /docs
uv run pytest -q                         # tests
uv run python -m app.cli create-admin    # create first admin user (lesson 4+)
python3 ../tools/fake_server.py          # reference fake server (no deps)
```
