# Display Server — Design (v1)

Status: draft · Date: 2026-12-11 · Replaces: `tools/fake_server.py` (kept for firmware dev)

## 1. Goal

A FastAPI server (runs on CasaOS in Docker) that:

1. Serves `GET /api/display` to the Arduino in **contract-v1** format — byte-compatible
   with what `tools/fake_server.py` returns today.
2. Fetches **real weather + timezone** for the configured cities.
3. Lets an **authenticated admin** choose which cities are shown (1–2) and which
   layout (1 or 2), plus `rotate` and `poll` timing.
4. Lets only **known devices** read the display endpoint.

Non-goals for v1: multiple users with roles, multiple display profiles, internet
exposure, forecasts beyond today.

## 2. Contract v1 (must not break)

```json
{
  "v": 1,
  "layout": 1,
  "rotate": 8,
  "poll": 15,
  "utc": 1765490000,
  "places": [
    {"city": "AMSTERDAM", "tz": 3600, "temp": 7, "hi": 9, "lo": 3,
     "hum": 82, "icon": "04d", "status": "CLOUDY"}
  ]
}
```

| Field | Type | Source |
|---|---|---|
| `v` | int, always `1` | constant |
| `layout` | `1` or `2` | admin setting |
| `rotate` | int seconds | admin setting (2–60) |
| `poll` | int seconds | admin setting (5–300) |
| `utc` | int unix seconds | server clock at response time |
| `places` | list, length 1–2, ordered | admin setting + weather |
| `city` | str, UPPERCASE, ≤ 16 chars | admin's display label |
| `tz` | int, UTC offset in seconds (DST-aware) | OpenWeatherMap `timezone` |
| `temp`/`hi`/`lo` | int °C, rounded | OpenWeatherMap |
| `hum` | int % | OpenWeatherMap |
| `icon` | OWM icon code, e.g. `04d` | OpenWeatherMap `weather[0].icon` |
| `status` | short UPPERCASE word | mapped from `weather[0].main` (§6) |

JSON is compact (`separators=(",", ":")`) and sent with `Connection: close` and
`Content-Length`, same as the fake server — the firmware's HTTP client relies on it.

## 3. Architecture

```
Arduino ──GET /api/display (X-Device-Key)──▶ FastAPI ──▶ WeatherService ──▶ OpenWeatherMap
                                              │             └─ in-memory TTL cache (10 min)
Admin (browser / Swagger / curl) ──JWT──────▶ │
                                              └─▶ SQLite (settings, places, users, devices)
```

Stack: Python 3.12, FastAPI, Pydantic v2, pydantic-settings, SQLModel (SQLite),
httpx (async), PyJWT, pwdlib[argon2], pytest + respx. Project managed with `uv`.

```
weather-time-backend/
  pyproject.toml
  app/
    main.py            # create app, include routers, lifespan (DB init, httpx client)
    config.py          # Settings from env (pydantic-settings)
    db.py              # engine, get_session dependency
    models.py          # SQLModel tables
    schemas.py         # Pydantic request/response models incl. contract v1
    security.py        # hashing, JWT, get_current_user, require_device
    weather.py         # OWM client, cache, status mapping
    routers/
      display.py       # GET /api/display
      auth.py          # POST /api/auth/token
      settings.py      # display settings + places
      devices.py       # device key management
    cli.py             # create-admin command
  tests/
  Dockerfile
  docker-compose.yml
  .env.example
```

## 4. Data model (SQLite)

- **DisplaySettings** (single row, id=1): `layout` (1|2), `rotate`, `poll`.
- **Place**: `id`, `position` (0 or 1), `label` (display name, uppercased),
  `query` (what the admin typed), `lat`, `lon`, `country`.
  Max 2 rows; `position` unique.
- **User**: `id`, `username` (unique), `password_hash`, `created_at`.
- **Device**: `id`, `name`, `key_hash` (SHA-256 of the key), `created_at`,
  `last_seen_at`, `revoked` (bool).

## 5. API

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /api/display` | device key | Contract v1 payload |
| `GET /health` | none | Liveness for Docker |
| `POST /api/auth/token` | form username+password | Returns JWT (OAuth2 password flow) |
| `GET /api/me` | JWT | Who am I |
| `GET /api/settings` | JWT | Current layout/rotate/poll + places |
| `PATCH /api/settings` | JWT | Change layout/rotate/poll |
| `GET /api/places/search?q=` | JWT | Geocode a city name → candidates |
| `PUT /api/places/{position}` | JWT | Set place 0 or 1 (from a search result + label) |
| `DELETE /api/places/{position}` | JWT | Remove a place (must keep ≥ 1) |
| `POST /api/devices` | JWT | Create device → returns key **once** |
| `GET /api/devices` | JWT | List devices (no keys) |
| `DELETE /api/devices/{id}` | JWT | Revoke |

Validation rules: layout ∈ {1,2}; rotate 2–60; poll 5–300; label 1–16 chars,
stored uppercase; at most 2 places, at least 1 before the display endpoint returns 200
(otherwise `503` with a clear error).

## 6. Weather

- **Geocoding** (only when admin adds a place): OWM Geocoding API
  `/geo/1.0/direct?q=...&limit=5` → store lat/lon so lookups are unambiguous.
- **Current weather**: `/data/2.5/weather?lat&lon&units=metric` gives `main.temp`,
  `main.humidity`, `weather[0].icon`, `weather[0].main`, `timezone`.
- **hi/lo**: v1 uses `main.temp_max/temp_min` (simple). Stretch: compute today's real
  min/max from `/data/2.5/forecast` in the city's local day.
- **Cache**: per (lat, lon), TTL 10 min. The device polls every 15 s; we must not call
  OWM on every poll (free tier ≈ 60 calls/min, 1M/month).
- **Failure**: if OWM fails, serve the last cached value (stale is better than blank);
  if there's never been a value, return `503`.
- **Status mapping** (align with firmware's expected words):

| OWM `main` | status |
|---|---|
| Clear | `SUNNY` (icon ends `d`) / `CLEAR` (ends `n`) |
| Clouds | `CLOUDY` |
| Rain | `RAIN` |
| Drizzle | `DRIZZLE` |
| Thunderstorm | `STORM` |
| Snow | `SNOW` |
| Mist, Fog, Haze, Smoke, Dust | `FOG` |
| anything else | `main.upper()[:8]` |

## 7. Authentication

Two separate kinds of caller, two mechanisms:

**Admin (humans) — JWT bearer tokens**
- Passwords hashed with Argon2 (`pwdlib`). Never stored or logged in plain text.
- `POST /api/auth/token` (OAuth2 password form, so Swagger's "Authorize" button works)
  → JWT signed HS256 with `JWT_SECRET`, `sub=username`, `exp` = 60 min.
- `get_current_user` dependency decodes + verifies the token; every admin route uses it.
- Same error for "unknown user" and "wrong password" (no username enumeration).
- First admin is created with a CLI command (`python -m app.cli create-admin`),
  not an open signup endpoint.
- Stretch: simple login rate-limit (e.g. 5 failures / 5 min per IP).

**Device (Arduino) — static API key**
- Arduino can't do a login flow comfortably, so it sends `X-Device-Key: <key>`.
- Key = `secrets.token_urlsafe(24)`, shown once at creation; DB stores only SHA-256.
- `require_device` dependency: hash incoming key, look it up, reject revoked, update
  `last_seen_at`.
- **Firmware change needed**: one extra header line in the HTTP request.
  Transition option: env `DEVICE_AUTH_REQUIRED=false` during firmware migration.

**Threat notes (home LAN)**
- The device uses plain HTTP, so the key is visible to anyone sniffing your LAN.
  Acceptable for home use; do **not** port-forward this server to the internet.
- If you want remote admin access, put it behind CasaOS's reverse proxy / Tailscale
  with HTTPS.
- Secrets (`JWT_SECRET`, `OWM_API_KEY`) live in `.env`, which is git-ignored.

## 8. Configuration (env)

| Var | Example | Notes |
|---|---|---|
| `OWM_API_KEY` | `abc…` | from openweathermap.org |
| `JWT_SECRET` | 64 random chars | `python -c "import secrets;print(secrets.token_hex(32))"` |
| `JWT_EXPIRE_MINUTES` | `60` | |
| `DATABASE_URL` | `sqlite:///./data/display.db` | volume-mounted in Docker |
| `WEATHER_CACHE_SECONDS` | `600` | |
| `OWM_TIMEOUT_SECONDS` | `2.0` | hard total per OWM call; must stay under the Arduino's 3 s `HTTP_TIMEOUT_MS` |
| `DEVICE_AUTH_REQUIRED` | `true` | |

## 9. Testing

- Contract test: response from real server has exactly the same keys/types as
  `tools/fake_server.py`'s `build_payload`.
- Weather mapping/caching tests with OWM mocked (`respx`) — tests never hit the network.
- Auth tests: no token → 401, bad token → 401, expired → 401, good → 200;
  no/invalid/revoked device key → 401.
- Validation tests: layout 3 → 422, third place → 409, label too long → 422.

## 10. Deployment (CasaOS)

- `Dockerfile` (python:3.12-slim, uv, run `fastapi run app/main.py --port 8000`).
- `docker-compose.yml` with `env_file: .env`, volume `./data:/app/data`,
  port `8000:8000`, healthcheck on `/health`. Import into CasaOS as a custom app.
- Give the CasaOS box a fixed LAN IP (DHCP reservation) so the firmware URL is stable.

## 11. Build order (= lessons, see docs/learning/PROGRESS.md)

0. Tooling + hello FastAPI
1. Contract v1 with Pydantic, hard-coded data (FastAPI clone of the fake server)
2. Database + admin settings/places CRUD (no auth yet)
3. Real weather: httpx, geocoding, mapping, caching
4. Admin auth: hashing, JWT, protected routes, create-admin CLI
5. Device keys + firmware header
6. (optional) Tiny admin web page
7. Docker + CasaOS deploy

## 12. Open questions

- Exact `status` words the firmware can render — confirm against firmware spec.
- Max city label length the display can fit (assumed 16).
- Should `poll`/`rotate` be admin-editable or fixed? (Assumed editable.)
