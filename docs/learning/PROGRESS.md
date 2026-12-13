# Learning progress — Display Server

Run `/lesson` in Claude Code to continue. Spec: `docs/superpowers/specs/2026-12-11-server-design.md`. Notes by topic: `docs/learning/NOTES.md`.

## ▶ Next session (handover, written 2026-12-13)

**Where we are:** Lesson 2, all 6 steps done, `uv run pytest -q` → 10 passed (also on an empty DB).
Notes for today: `NOTES.md` §15–20 (sessions/yield, HTTP methods, PATCH, DB patterns, two `Place`s, tests).

**Finish Lesson 2 (5 min):**
- [ ] On the real board: `PATCH /api/settings {"layout":1}` → wait 15 s → OLED switches; then back to 2
- [ ] Write 1–3 "What I learned" lines for Lesson 2 (bottom of this file)

**Small cleanup (optional, before Lesson 3):**
- [ ] `app/db.py:23-27`: `session = Session(engine)` … `session.close()` → use `with Session(engine) as session:`
      (if `commit()` raises, the manual `close()` is skipped)
- [ ] Remove leftover `...` lines (`app/main.py:117`, and in `tests/*.py`) and old `# TODO` comments
- [ ] Commit Lesson 2 on the `backend` branch

**Prepare for Lesson 3 (real weather):**
- [ ] Make a free account at openweathermap.org → copy the API key into `.env` as `OWM_API_KEY=...`
      (new keys can take up to ~2 hours to start working, so do this **before** class)
- [ ] Never commit the key: check `git status` doesn't show `.env`
- [ ] Try it once in the terminal (replace KEY):
      `curl "https://api.openweathermap.org/data/2.5/weather?lat=52.37&lon=4.89&units=metric&appid=KEY"`
      and look at `main.temp`, `main.humidity`, `weather[0].icon`, `weather[0].main`, `timezone`
- Lesson 3 starts with: why `async def` + `httpx` for calling another server (`NOTES.md` §14 is the warm-up)

## Lesson 0 — Tooling and your first endpoint
Concepts: what an HTTP server is, request/response, ASGI, uv, virtual envs.
- [x] Install `uv`, create `weather-time-backend/` with `uv init`, add `fastapi[standard]`
- [x] `app/main.py` with `GET /health` → `{"ok": true}`
- [x] Run `fastapi dev`, open `/docs`, call it from the browser and with `curl`
- [x] Add a path parameter and a query parameter to a test route, see validation errors
**Done when:** you can explain what happens between `curl` and your function returning.

## Lesson 1 — Contract v1 with Pydantic
Concepts: schemas, type validation, response models, JSON serialization.
- [x] `schemas.py`: `Place` and `DisplayPayload` models matching the contract table
- [x] `GET /api/display` returning hard-coded data via `response_model`
- [x] Return compact JSON + `Connection: close` (custom Response) like the fake server — skipped: uvicorn already closes because the Arduino asks for it (tested)
- [x] First pytest with `TestClient`; contract test comparing keys/types with `fake_server.build_payload`
- [x] Point the real Arduino at it — it should look identical to the fake
**Done when:** the device can't tell the difference and the contract test passes.

## Lesson 2 — Database and admin settings (no auth yet)
Concepts: SQLite, ORM, SQLModel tables, sessions, dependency injection (`Depends`), CRUD, status codes.
- [x] `config.py` with pydantic-settings and `.env` / `.env.example`
- [x] `db.py` + `models.py` (DisplaySettings, Place), create tables in `lifespan`
- [x] `GET/PATCH /api/settings` with validation (layout 1|2, rotate, poll ranges)
- [x] `PUT/DELETE /api/places/{position}` with label rules and max 2 places (409)
- [x] `/api/display` now reads layout + places from the DB (weather still fake)
- [x] Tests using a temporary test database
**Done when:** you change layout in `/docs` and the Arduino switches layout.

## Lesson 3 — Real weather
Concepts: calling external APIs, async/await, httpx, API keys, caching, failure handling, mocking.
- [ ] Get an OpenWeatherMap key; put it in `.env`
- [ ] `GET /api/places/search?q=` using the Geocoding API
- [ ] `weather.py`: fetch current weather, map to contract fields, status mapping table
- [ ] TTL cache per place; serve stale data when OWM is down
- [ ] Tests with `respx` (success, OWM error, cache hit)
**Done when:** your real city's temperature shows on the display, and turning off WiFi on the server doesn't blank the screen.

## Lesson 4 — Admin authentication
Concepts: hashing vs encryption, Argon2, OAuth2 password flow, JWT (header/payload/signature, exp), 401 vs 403.
- [ ] `User` model + `create-admin` CLI
- [ ] `security.py`: hash/verify password, create/decode JWT
- [ ] `POST /api/auth/token`, `GET /api/me`
- [ ] `get_current_user` dependency on every settings/places route
- [ ] Use the "Authorize" button in `/docs`
- [ ] Tests: no token, bad token, expired token, wrong password
**Done when:** settings can't be changed without logging in, and you can explain why the server never stores your password.

## Lesson 5 — Device keys
Concepts: API keys, storing secrets as hashes, revocation, headers.
- [ ] `Device` model; `POST/GET/DELETE /api/devices`
- [ ] `require_device` dependency on `/api/display` (+ `DEVICE_AUTH_REQUIRED` switch)
- [ ] Add the `X-Device-Key` header to the firmware
- [ ] Tests: missing, wrong, revoked key
**Done when:** `curl /api/display` without a key gets 401, and the Arduino still works.

## Lesson 6 — Tiny admin page (optional)
Concepts: serving static files, fetch() with a Bearer token, CORS (and why you don't need it here).
- [ ] One `static/index.html`: login, pick cities, toggle layout
**Done when:** you can change the display from your phone on the LAN.

## Lesson 7 — Deploy to CasaOS
Concepts: Docker images, volumes, env files, healthchecks, fixed LAN IP.
- [ ] `Dockerfile` and `docker-compose.yml`
- [ ] Run on CasaOS with data on a volume; create admin inside the container
- [ ] Point firmware at the CasaOS IP
**Done when:** you reboot the CasaOS box and everything comes back by itself.

---

## What I learned
<!-- 1–3 lines per lesson, in your own words -->
