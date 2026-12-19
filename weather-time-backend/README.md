# weather-time-backend

The display server for the desk weather clock. It stores which cities and which screen
layout to show, fetches real weather from OpenWeatherMap, and serves it to the Arduino
as **contract v1** JSON on `GET /api/display`.

```
Arduino ──GET /api/display (X-Device-Key)──▶ FastAPI ──▶ weather.py ──▶ OpenWeatherMap
                                              │            └─ in-memory cache (10 min)
Browser (admin page, /docs, curl) ──JWT─────▶ │
                                              └─▶ SQLite: data/display.db
```

- Design (source of truth): [`docs/superpowers/specs/2026-12-11-server-design.md`](../docs/superpowers/specs/2026-12-11-server-design.md)
- Firmware side: [`docs/superpowers/specs/2026-12-09-firmware-design.md`](../docs/superpowers/specs/2026-12-09-firmware-design.md)
- Stand-in server with no dependencies: `python3 ../tools/fake_server.py`

Stack: Python 3.12, FastAPI, SQLModel (SQLite), httpx, PyJWT, pwdlib (Argon2),
pytest + respx. Managed with [uv](https://docs.astral.sh/uv/).

## First-time setup

Run everything from this folder (`weather-time-backend/`). The database path in `.env`
is relative to where you start the server.

```bash
uv sync                          # install dependencies into .venv
cp .env.example .env             # then edit .env (see below)
uv run python -m app.cli create-admin    # asks for a username + password (min 8 chars)
```

In `.env`, set at least:

| Variable | What to put |
|---|---|
| `OWM_API_KEY` | Your key from openweathermap.org (free plan is enough) |
| `JWT_SECRET` | A long random string: `python3 -c "import secrets; print(secrets.token_hex(32))"` |

`.env` is git-ignored. Never commit it, and never paste it into chats or issues.

## Run

```bash
uv run fastapi dev app/main.py --host 0.0.0.0 --port 8000
```

- Admin page: `http://<this-computer's-LAN-IP>:8000/` (works on your phone, same WiFi)
- API docs: `http://localhost:8000/docs` ("Authorize" button = log in)
- `--host 0.0.0.0` makes the server reachable from the Arduino and your phone; without
  it, only this computer can connect.

## Connect the Arduino

1. Log in on the admin page (or `/docs`) and pick 1–2 cities.
2. Create a device key. Only via `/docs` or curl for now:

   ```bash
   TOKEN=$(curl -s -X POST localhost:8000/api/auth/token \
             -d username=YOUR_ADMIN -d password=YOUR_PASSWORD | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
   curl -s -X POST localhost:8000/api/devices \
        -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
        -d '{"name": "desk-clock"}'
   ```

   The response contains `"key"`. It is shown **only once**; the server keeps just its
   SHA-256 hash. Lost it? Revoke the device and create a new one.
3. In `firmware_arduino/include/secrets.h` set `SERVER_HOST` (this computer's LAN IP),
   `SERVER_PORT` (8000) and `DEVICE_KEY`, then flash the board.
4. Check: `GET /api/devices` shows a fresh `last_seen_at` for "desk-clock".

## Configuration (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `OWM_API_KEY` | (empty) | OpenWeatherMap key. Secret. |
| `JWT_SECRET` | (empty) | Signs login tokens. Secret; login fails while it's empty. |
| `JWT_EXPIRE_MINUTES` | `60` | How long a login lasts. |
| `DATABASE_URL` | `sqlite:///./data/display.db` | SQLite file, relative to the start folder. |
| `WEATHER_CACHE_SECONDS` | `600` | How long weather counts as fresh. |
| `DEVICE_AUTH_REQUIRED` | `true` | `false` = migration mode: `/api/display` also lets in callers without a valid key (a valid key still updates `last_seen_at`). |

A real environment variable overrides the same key in `.env`.

## API

| Method & path | Auth | Purpose |
|---|---|---|
| `GET /` | none | Admin web page (`app/static/index.html`) |
| `GET /health` | none | `{"ok": true}` if the server runs |
| `GET /api/display` | device key or admin JWT | Contract v1 payload for the Arduino |
| `POST /api/auth/token` | form `username` + `password` | Log in → JWT |
| `GET /api/me` | JWT | Who am I |
| `GET /api/settings` | JWT | layout / rotate / poll + places |
| `PATCH /api/settings` | JWT | Change layout (1\|2), rotate (2–60 s), poll (5–300 s) |
| `GET /api/places/search?q=` | JWT | City name → up to 5 candidates |
| `PUT /api/places/{0\|1}` | JWT | Set a slot (label 1–16 chars, stored uppercase) |
| `DELETE /api/places/{0\|1}` | JWT | Clear a slot (404 if empty, 409 if it's the last place) |
| `POST /api/devices` | JWT | Create a device → key shown **once** |
| `GET /api/devices` | JWT | List devices (never shows keys) |
| `DELETE /api/devices/{id}` | JWT | Revoke a device (row is kept, key stops working) |

Every route is documented in `/docs`, with status codes.

**Contract v1 must not change.** `GET /api/display` keeps exactly the fields and types of
spec §2; the firmware depends on them. `tests/test_contract.py` compares it with
`tools/fake_server.py` and must stay green.

## Tests

```bash
uv run pytest -q                       # all tests (in-memory DB, OWM mocked: works offline)
uv run pytest -q tests/test_auth.py    # one file
uv run pytest -q -k migration          # tests whose name contains "migration"
```

Tests never call the real OpenWeatherMap and never touch `data/display.db`.

## Where things are

```
app/
  main.py      app startup + every HTTP route
  config.py    settings from .env (one shared `settings` object)
  db.py        SQLite engine, table creation, SessionDep
  models.py    database tables: DisplaySettings, Place, User, Device
  schemas.py   request/response shapes, incl. contract v1 (DisplayPayload)
  security.py  passwords (Argon2), JWT, device keys, CurrentUser / CurrentDevice
  weather.py   OpenWeatherMap calls, status mapping, cache
  cli.py       `create-admin` command
  static/index.html   admin page (plain HTML + fetch)
tests/
  conftest.py  shared fixtures: in-memory DB, `client` with auth switched off
data/          SQLite database (git-ignored)
```

Every file starts with a docstring saying what it's for, and every function has a
header (hover in VS Code).

## Troubleshooting

- **`no such column: ...` after adding a field to a model** — `create_all` only creates
  missing *tables*, it never adds columns. For a dev database: delete `data/display.db`
  (then run `create-admin` again), or add the column by hand with `ALTER TABLE`.
- **Arduino gets 401** — key typo, device revoked, or a key from another database.
  Check `GET /api/devices`; temporarily set `DEVICE_AUTH_REQUIRED=false` to test.
- **`/api/display` gives 503** — no place configured yet, or OpenWeatherMap is down and
  nothing is cached (check `OWM_API_KEY`).
- **Phone/Arduino can't connect** — started without `--host 0.0.0.0`, wrong IP, or a
  firewall blocking port 8000.
- **Login always fails with 500** — `JWT_SECRET` is empty in `.env`.

## Deploy

Docker / CasaOS: coming in Lesson 7 (`Dockerfile`, `docker-compose.yml`).
