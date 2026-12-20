# Weather Clock

A desk clock that shows the **time and live weather for one or two cities** on a small
0.96" OLED screen. An Arduino draws the screen. A small server picks the cities and the
layout and fetches the weather. A web app lets you change everything from a phone or laptop.

```
                ┌──────────────────────── CasaOS box (Docker) ────────────────────────┐
                │                                                                      │
 Phone/laptop ──┼─▶ web app (React)  ──JWT──▶  FastAPI backend ──▶ OpenWeatherMap      │
   /login       │                               │   └─ cache (10 min)                  │
   /dashboard   │                               └─▶ SQLite: settings, places, users,   │
                │                                            device keys               │
 Arduino ───────┼─ GET /api/display (X-Device-Key) ─▶ contract v1 JSON                  │
  + OLED        └──────────────────────────────────────────────────────────────────────┘
  128×64
```

## The four parts

| Folder | What it is | Stack | Read more |
|---|---|---|---|
| [`firmware_arduino/`](firmware_arduino/) | Arduino Uno WiFi Rev2 + SSD1315 OLED. Asks the server every few seconds and draws one of two layouts. | C++, PlatformIO, U8g2 | [README](firmware_arduino/README.md) |
| [`weather-time-backend/`](weather-time-backend/) | The display server: stores settings and places, fetches the weather, serves the Arduino, handles login and device keys. | Python 3.12, FastAPI, SQLModel/SQLite, httpx, uv | [README](weather-time-backend/README.md) |
| [`weather-time-frontend/`](weather-time-frontend/) | Admin web app: log in, choose the layout and cities, and see a preview of what the clock shows. | React 19, TypeScript, Vite, CSS Modules, Vitest | [README](weather-time-frontend/README.md) · [NOTES](weather-time-frontend/NOTES.md) |
| [`tools/`](tools/) | Fake server with no dependencies, screen preview renderer, icon generator. | Python, C++ | [README](tools/README.md) |

## Screen layouts

```
 Layout 1: one place                      Layout 2: two places
┌────────────────────────────────┐       ┌───────────────┬───────────────┐
│ AMSTERDAM           SUN 20 DEC │       │ AMSTERDAM     │ HANOI         │
│────────────────────────────────│       │ SUN 20 DEC    │ MON 21 DEC    │
│ 21:17                     ☁    │       │    21:17      │    03:17      │
│                          +7°C  │       │ ───────────── │ ───────────── │
│────────────────────────────────│       │ ☁ +7°         │ ☾ 14°         │
│ CLOUDY       H 8° L 7° HUM 97% │       │   CLOUDY      │   CLEAR       │
└────────────────────────────────┘       └───────────────┴───────────────┘
```
Top 16 rows are yellow and the rest blue on the two-colour module. With two places on
layout 1, the clock switches between them every `rotate` seconds.

## Quick start (development, on one computer)

You need: Python 3.12 + [uv](https://docs.astral.sh/uv/), Node 20.19+ (or 22.12+), an
[OpenWeatherMap](https://openweathermap.org/) API key (the free plan is enough), and for
the clock itself an Arduino Uno WiFi Rev2, an SSD1315 OLED and [PlatformIO](https://platformio.org/).

**1. Backend** (terminal 1)
```bash
cd weather-time-backend
uv sync
cp .env.example .env                    # set OWM_API_KEY and JWT_SECRET (see its README)
uv run python -m app.cli create-admin   # your login for the web app
uv run fastapi dev app/main.py --port 8000     # API docs: http://localhost:8000/docs
```

**2. Web app** (terminal 2)
```bash
cd weather-time-frontend
npm install
npm run dev                             # http://localhost:5173 → log in, pick 1–2 cities
```

**3. Clock**
1. Wire the OLED (table in [`firmware_arduino/README.md`](firmware_arduino/README.md)).
2. Create a device key (backend README, "Connect the Arduino").
3. Copy `firmware_arduino/include/secrets.example.h` to `secrets.h`. Fill in your WiFi
   (2.4 GHz only), the server's LAN IP and port 8000, and the device key.
4. Flash it:
   ```bash
   cd firmware_arduino
   pio run -t upload && pio device monitor
   ```

No backend yet? `python3 tools/fake_server.py` serves fake weather to the Arduino on :8000.

## Tests

```bash
cd weather-time-backend  && uv run pytest -q                              # API, contract v1, auth, weather (OWM mocked)
cd weather-time-frontend && npm run lint && npm test && npm run build     # API layer, routing, services, screen logic
cd firmware_arduino      && pio test -e native                            # time, contract parsing, polling (on the PC)
```

The **contract v1** test in the backend guards the JSON the Arduino depends on. Keep it green.

## Deploy (CasaOS)

The backend runs as one Docker container on port 8000 with a `./data` volume for the
SQLite file (`weather-time-backend/docker-compose.yaml`). Point the Arduino's
`secrets.h` at the box's IP.

## Status

| | |
|---|---|
| Firmware: both layouts, polling, offline handling | ✅ done, running on the desk |
| Backend: contract v1, real weather, settings and places, admin login (JWT), device keys | ✅ done, deployed on CasaOS |
| Web app: login, dashboard, places search, display preview | ✅ done (runs with `npm run dev`) |
| Web app served by FastAPI + in the Docker image | ⏳ to do: serve `dist/` with an SPA fallback, multi-stage Docker build ([frontend README](weather-time-frontend/README.md#serving-it-from-fastapi-not-done-yet)) |
| Device keys page in the web app | 💡 idea: today keys are managed via `/docs` or curl |

## Docs

- Firmware design + **device↔server contract v1**: [`docs/superpowers/specs/2026-12-09-firmware-design.md`](docs/superpowers/specs/2026-12-09-firmware-design.md)
- Server design: [`docs/superpowers/specs/2026-12-11-server-design.md`](docs/superpowers/specs/2026-12-11-server-design.md)
- Frontend design: [`docs/superpowers/specs/2026-12-20-frontend-design.md`](docs/superpowers/specs/2026-12-20-frontend-design.md)
- Pixel layouts: [`firmware_arduino/Pixel design.md`](firmware_arduino/Pixel%20design.md)
- Learning notes: [`docs/learning/`](docs/learning/) (backend) and [`weather-time-frontend/NOTES.md`](weather-time-frontend/NOTES.md) (frontend)

## Secrets

`OWM_API_KEY`, `JWT_SECRET`, WiFi passwords and device keys live in
`weather-time-backend/.env` and `firmware_arduino/include/secrets.h`. Both files are
git-ignored. Never commit them.
