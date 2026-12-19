# Learning progress — Display Server

Run `/lesson` in Claude Code to continue. Spec: `docs/superpowers/specs/2026-12-11-server-design.md`. Notes by topic: `docs/learning/NOTES.md`.

## ▶ Next session (handover, written 2026-12-18)

**Where we are:** Lesson 3, all 5 steps done. `uv run pytest -q` → 15 passed, also with
`OWM_API_KEY=wrongkey` (no test touches the internet). Notes: `NOTES.md` §21–29.

**Finish Lesson 3:**
- [ ] "Done when" part 2 on the real board: cut the server's internet → OLED keeps showing weather
  (skipped for now. **Known issue:** if OWM hangs instead of refusing, `fetch_weather` waits 5 s per place
  but the Arduino only waits 3 s (`HTTP_TIMEOUT_MS`), so the stale data arrives too late.
  Fix idea: shorter httpx timeout, e.g. 2 s, or fetch both places at once.)
- [ ] Write 1–3 "What I learned" lines for Lesson 3 (bottom of this file)
- [x] Commit Lesson 3 on `backend` (done in 45320d2)

**Small cleanup (optional):**
- [x] `weather.py` logs: use `%s` + arguments instead of f-strings; "OWM down" = `warning`, not `error`
- [x] `weather.py`: cache size limit added (`CACHE_MAX_SIZE`)
- [x] Remove leftover `# TODO` comments and `...` lines

**Lesson 4 done 2026-12-18** (43 tests). Optional cleanup: leftover `# TODO` / `...` lines in
`security.py`, `cli.py`, `main.py`, `test_auth.py`; login's duplicated `HTTPException` → one `bad_login`.

**Lesson 5 done 2026-12-19** (55 tests). Smoke test on the running server: no key → 401, wrong key → 401, real key → 200; Arduino works with `DEVICE_AUTH_REQUIRED=true`. Optional cleanup: leftover `# TODO` labels in `require_device` + its tests, half-true comment above `require_device`. Spec §5 still doesn't mention that `/api/display` also accepts an admin JWT.

**Lesson 6 done 2026-12-19** (57 tests). Checked in headless Chromium at phone width; not yet tried on the real phone + OLED.

Structure review 2026-12-19: B+. Owner keeps the structure as is (all routes in `main.py`); refactor ideas (APIRouter, `WeatherUnavailable`) parked. Must fix in Lesson 7: `db.py` creates `data/` relative to the working dir, not from `DATABASE_URL`.

**Lesson 7 done 2026-12-19.** Server runs on CasaOS (port 8000, `./data` volume, `restart: unless-stopped`,
healthcheck); admin created inside the container; Arduino points at the box; survives a reboot (owner-confirmed).
Docker notes: `NOTES.md` §33. Docker files not committed yet on `docker_build`.

**Next:** the real frontend (`frontend/`), starting with a design session + its own spec.

Cleanup for later:
- [x] **Fail fast on missing secrets** (2026-12-19, written by Claude on request): `owm_api_key` / `jwt_secret` required
  (`min_length` 1 / 32), `hide_input_in_errors=True`; conftest sets fake secrets; `tests/test_config.py` (63 tests,
  also pass with secrets blanked). ⚠ Box's `.env` needs `JWT_SECRET` ≥ 32 chars before redeploying.
- [x] `.dockerignore`: add `tests/`
- [x] Least privilege on the laptop (2026-12-19): `USER app` (uid 1000) in Dockerfile — code read-only, `data/`
  writable; laptop `data/` 700, `display.db` 600. Notes §33.
- [ ] **On the box before redeploying:** `ls -ln data` → `sudo chown -R 1000:1000 data` if owner is 0, then
  `chmod 700 data && chmod 600 data/display.db`; `JWT_SECRET` ≥ 32 chars; then `git pull` + `up -d --build`.
- [x] Port leftovers 8080 → 8000: `secrets.example.h`, `CLAUDE.md`, `tools/fake_server.py` default, backend `README.md`
- [x] `weather.py` logs: `%s` args instead of f-strings; OWM request failures = `warning`
- [x] Login: one `bad_login` exception instead of two copies
- [x] **OWM timeout (real bug, from Lesson 3)** (2026-12-19, written by Claude on request): `OWM_TIMEOUT_SECONDS=2.0`
  setting + `asyncio.timeout` hard limit in `fetch_weather`; `get_display` fetches places with `asyncio.gather`.
  3 tests (stale in < 3 s, fast 503, two places in parallel); 66 tests. Optional: test that reads firmware
  `HTTP_TIMEOUT_MS` and checks the budget.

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
- [x] Get an OpenWeatherMap key; put it in `.env`
- [x] `GET /api/places/search?q=` using the Geocoding API
- [x] `weather.py`: fetch current weather, map to contract fields, status mapping table
- [x] TTL cache per place; serve stale data when OWM is down
- [x] Tests with `respx` (success, OWM error, cache hit)
**Done when:** your real city's temperature shows on the display, and turning off WiFi on the server doesn't blank the screen.

## Lesson 4 — Admin authentication
Concepts: hashing vs encryption, Argon2, OAuth2 password flow, JWT (header/payload/signature, exp), 401 vs 403.
- [x] `User` model + `create-admin` CLI
- [x] `security.py`: hash/verify password, create/decode JWT
- [x] `POST /api/auth/token`, `GET /api/me`
- [x] `get_current_user` dependency on every settings/places route
- [x] Use the "Authorize" button in `/docs`
- [x] Tests: no token, bad token, expired token, wrong password
**Done when:** settings can't be changed without logging in, and you can explain why the server never stores your password.

## Lesson 5 — Device keys
Concepts: API keys, storing secrets as hashes, revocation, headers.
- [x] `Device` model; `POST/GET/DELETE /api/devices`
- [x] `require_device` dependency on `/api/display` (+ `DEVICE_AUTH_REQUIRED` switch) — also accepts an admin JWT (owner's choice; spec §5 not updated yet)
  - [x] **Before commit:** `security.py` ~line 154 logs the plain key — removed; test `test_wrong_key_is_not_logged` (caplog)
  - [x] Migration mode returns before `last_seen_at` update — fixed (identify → decide → record); test `test_migration_mode_still_records_last_seen` (55 tests)
- [x] Add the `X-Device-Key` header to the firmware (works on the board with `DEVICE_AUTH_REQUIRED=true`, 2026-12-19)
- [x] Tests: missing, wrong, revoked key (+ admin JWT, bad token, migration mode — 53 tests)
**Done when:** `curl /api/display` without a key gets 401, and the Arduino still works. ✅ 2026-12-19

## Lesson 6 — Tiny admin page (optional)
Concepts: serving static files, fetch() with a Bearer token, CORS (and why you don't need it here).
- [x] One `static/index.html`: login, pick cities, toggle layout
  - [x] Step 1: `GET /` serves `app/static/index.html` (FileResponse + `Path(__file__)`), page calls `/health`
  - [x] Step 2: login form → `POST /api/auth/token` (form body) → token in `sessionStorage` → `/api/me`
  - [x] Step 3: show + switch layout (`GET/PATCH /api/settings`)
  - [x] Step 4: search + set cities (`/api/places/search`, `PUT/DELETE /api/places/{n}`)
  - Steps 3–4 written by Claude on request (2026-12-19) to move on to Lesson 7: `api()` helper, JSON vs form bodies, textContent vs innerHTML. Server: `GET /api/settings` now also returns `places` (spec §5; test `test_settings_lists_places_in_order`, 57 tests).
  - A real frontend (`frontend/`, own spec) comes later.
**Done when:** you can change the display from your phone on the LAN.

## Lesson 7 — Deploy to CasaOS
Concepts: Docker images, volumes, env files, healthchecks, fixed LAN IP.
- [x] `Dockerfile` and `docker-compose.yaml` (tested on the laptop: build, compose, volume survives `down`→`up`)
- [x] Run on CasaOS with data on a volume; create admin inside the container
- [x] Point firmware at the CasaOS IP
**Done when:** you reboot the CasaOS box and everything comes back by itself. ✅ 2026-12-19

---

## What I learned
<!-- 1–3 lines per lesson, in your own words -->
