# Frontend design — Weather Clock admin (React)

Date: 2026-12-20 · Status: awaiting owner approval
Related: `2026-12-11-server-design.md` (API), `2026-12-09-firmware-design.md` (contract v1, layouts),
`firmware_arduino/Pixel design.md` (screen layouts).

## 1. Intent

Replace the plain admin page (`weather-time-backend/app/static/index.html`) with a real
React frontend in `weather-time-frontend/` (Vite + React 19 + TypeScript scaffold, still the
template). Two pages: **/login** and **/dashboard**. The dashboard does everything the sample
page does, plus a new **Display** button that shows a drawing of the clock screen.

The owner wants the code to be **object-oriented** and easy to grow and maintain.

## 2. Goals, non-goals, anti-goals

Goals
- `/login`: username + password → token, same behaviour as the sample page.
- `/dashboard`: same features as the sample page, which the owner asked to keep:
  server health, logged-in user + logout, layout 1/2, rotate, poll, save, places list
  (2 slots, remove), city search with optional label, "→ Place 1 / → Place 2".
- **Display** button: draws what the OLED shows, using the live `GET /api/display` JSON.
  The server only sends JSON; all drawing happens in the browser.
- OOP structure: logic in TypeScript classes; React function components stay thin.

Non-goals
- Pixel-exact preview. The owner chose a **look-alike**: same elements in roughly the same
  places, no U8g2 fonts or real icon bitmaps.
- Device management UI (`/api/devices`): not on the sample page, so not in this round.
- Changes to the API or to contract v1.

Anti-goals
- Breaking contract v1 or the Arduino. The backend contract test must stay green.
- Class components (`extends React.Component`): considered and rejected (see §4).
- Secrets or tokens in logs, in `localStorage`, or committed.

## 3. Constraints

- Backend is FastAPI on port 8000 (deployed with Docker on CasaOS; not touched in this work).
  It has no CORS. All routes stay in `main.py` (owner's choice, keep the structure).
- Login is the OAuth2 password flow: `POST /api/auth/token` with a **form** body →
  `{access_token}`. Other calls use `Authorization: Bearer <token>`.
- `GET /api/display` accepts an admin JWT, so the browser can read the same JSON the device gets.
- No new runtime dependencies without asking (see §9). Current deps: `react`, `react-dom`.

## 4. Approaches considered

OOP style
1. **Classes for logic, function components for UI** — *chosen.* Services, the API client
   and the screen drawer are classes (encapsulation, inheritance:
   `Layout` → `OnePlaceLayout` / `TwoPlaceLayout`, the same shape as the firmware's
   `display/`). Components only show state and call the classes. This matches React's current
   style (hooks), so docs and libraries fit.
2. Class components everywhere. Rejected: React calls them legacy, and new features and most
   libraries are hooks-only. The owner first picked this, then switched to 1 after
   that was explained.

Preview fidelity
- A. Pixel-exact (ported fonts + icon bitmaps). Rejected by the owner.
- **B. Look-alike canvas.** *Chosen.*

Routing
- **A small `Router` class on the History API** (two routes), with no new dependency. *Chosen.*
- `react-router`: more features than two pages need, and it's a new dependency.

## 5. Structure

```
weather-time-frontend/src/
  main.tsx                    creates the services, renders <App>
  App.tsx                     picks the page from Router.path; guards /dashboard
  api/
    ApiClient.ts              class ApiClient — fetch wrapper (the sample's api() + sendJson())
    ApiError.ts               class ApiError extends Error { status }
    types.ts                  Settings, PlaceRow, CitySearchResult, DisplayPayload (contract v1)
  services/
    AuthService.ts            login(u, p), logout(), me(), token (sessionStorage), onChange()
    SettingsService.ts        get(), update(partial)
    PlacesService.ts          search(q), set(position, city, label, query), remove(position)
    HealthService.ts          check() → boolean
  routing/
    Router.ts                 class Router — path, navigate(path), subscribe(fn); popstate
  oled/
    OledCanvas.ts             class OledCanvas — 128×64 logical canvas, scaled up:
                              clear(), text(str, x, y, size), line(), rect(), textWidth()
    Layout.ts                 abstract class Layout { abstract draw(c, frame) } + shared helpers
    OnePlaceLayout.ts         extends Layout — layout 1 positions
    TwoPlaceLayout.ts         extends Layout — layout 2 positions
    Icons.ts                  class Icons — simple shapes per IconId (sun, moon, cloud, …)
    Weather.ts                iconFor(code, status) → IconId (port of Weather::icon), formatTemp()
    LocalTime.ts              utc + tz offset → "HH:MM", "WED 09 DEC 2026" / "WED 09 DEC"
    DisplayPreview.ts         class DisplayPreview — owns the canvas + layouts; setData(payload);
                              tick() each second; rotation for layout 1 with 2 places
  hooks/
    useService.ts             small helpers that connect class state to React (subscribe/rerender)
  pages/
    LoginPage.tsx
    DashboardPage.tsx         composes the sections below
  components/
    HealthBadge.tsx  SettingsForm.tsx  PlacesList.tsx  CitySearch.tsx
    DisplayPanel.tsx          the Display button + <canvas>; drives DisplayPreview
  styles/app.css
```

Services get the shared `ApiClient` through their constructor (dependency injection). Components
get services from a React context created in `main.tsx`.

## 6. Behaviour

**ApiClient** works like the sample's `api()`. It adds the Bearer token. On a 401 it tells
`AuthService` to log out, and the app goes to `/login` with "Session expired, please log in
again". On other errors it throws `ApiError` with FastAPI's `detail` (a string, or the
`msg` of each 422 item joined with "; "). A 204 returns `null`.

**Routing.** `/` → `/dashboard` if there is a token, else `/login`. `/dashboard` without a
token → `/login`. After login → `/dashboard`. Logout → `/login`. Unknown path → `/`.

**Dashboard**, the same as the sample:
- Health badge: `GET /health`, "OK" / "down".
- Settings form: loads from `GET /api/settings`, saves with `PATCH` (numbers, not strings).
  Messages: "Saving…", "Saved ✓", or the error.
- Places: 2 slots (position 0/1), "LABEL (CC)" + Remove, or "empty". After a change only the
  list is reloaded, so unsaved settings edits are kept. Errors show inline (e.g. 409 last place).
- Search: results list "Name, CC (lat, lon)" with → Place 1 / → Place 2; the label is
  optional, max 16 chars, and defaults to the city name; `query` = the last search text.
- City names are rendered as React text, never as HTML.

**Display button** opens a panel with the canvas; pressing it again closes it.
- On open, and then every `poll` seconds while open: `GET /api/display`.
- The clock ticks once a second on the browser side from `utc` (corrected for the time
  between fetch and now) + each place's `tz`, like the device's `DeviceClock`.
- `layout` 1 with 2 places rotates like the firmware: the place index is
  `floor(utc / rotate) % count` from the ticking utc (`DisplayData.cpp:49-50`), not a local timer.
- `layout` 2 with 2 places: two columns. With only 1 place it draws layout 1, like the
  firmware (`WeatherClockApp.cpp:62`, `:84-91`).
- The preview clamps `rotate` to 3..60 and `poll` to 10..600 like the firmware
  (`DisplayData.cpp:33`, `DisplayData.h:16`), not the server's 2..60 / 5..300.
- The look follows `Pixel design.md`. Rows 0–15 are yellow and rows 16–63 are blue on
  black (the two-colour module). The canvas is scaled up (e.g. ×4) with smoothing off.
  Text is a monospace canvas font sized to fit the same boxes: the big time in layout 1,
  the 18 px-tall time in layout 2, small text for city/date/status. Lines are at the same y
  values (13, 51 in layout 1; divider at x 63, rule at y 42 in layout 2).
- On fetch error the panel shows the message under the canvas and keeps the last drawing.
- Burn-in shift is **not** simulated.

**Look.** Plain CSS. It stays close to the sample (simple, readable on a phone, max ~34 rem
wide), a little tidier with cards for the sections. It is not a redesign.

## 7. Scope: frontend folder only

- **Only `weather-time-frontend/` is changed.** No backend, Docker or `static/index.html` changes.
  The owner connects the frontend to the backend and Docker later, on their own.
- Dev: `npm run dev` (Vite :5173). `vite.config.ts` proxies `/api` and `/health` to
  `http://localhost:8000`, so the backend needs no CORS. All API paths in the code are relative
  (`/api/...`), so the same build also works when FastAPI serves it later.
- Done when: `npm run lint`, `npm test` and `npm run build` pass, and the app works in the
  browser against `uv run fastapi dev` (or `tools/fake_server.py` for the Display preview).

## 7b. Build order (shown step by step)

The owner wants to watch it being built and see which part comes first and why. Each step
ends with something visible in the browser or a passing test, and a short note on why it
comes at that point.

1. **Clean the template + skeleton.** Remove the Vite demo, create the folders, base CSS,
   Vite proxy, vitest. *Why first:* every later file has a place to go. → blank app runs.
2. **API layer:** `types.ts`, `ApiError`, `ApiClient` + tests. *Why:* every page talks to the
   server through it — it is the foundation. → tests pass.
3. **Login:** `AuthService`, `Router`, `App` guard, `LoginPage`. *Why:* nothing else is
   reachable without a token. → log in, land on an empty `/dashboard`; logout works.
4. **Dashboard shell:** `HealthBadge`, user + logout, section cards. → the page frame.
5. **Settings:** `SettingsService` + `SettingsForm`. → change layout and see the Arduino switch.
6. **Places:** `PlacesService` + `PlacesList` + `CitySearch`. → full parity with the sample page.
7. **Display preview, inside out:** `LocalTime` + `Weather` (+ tests) → `OledCanvas` →
   `Layout` + `OnePlaceLayout` → `TwoPlaceLayout` → `Icons` → `DisplayPreview` → `DisplayPanel`.
   *Why last:* it is the only new feature and depends on all the data above.
8. **Polish:** styles, phone width, lint, build.

## 8. Left to the builder

- Exact CSS, colours other than the OLED yellow/blue, and the icon shapes.
- Canvas font sizes and small position tweaks, as long as it reads like the real screen.
- How `useService` connects classes to React (`useSyncExternalStore` is fine).

## 9. Owner decisions (2026-12-20)

- **Who writes it:** Claude builds it. The owner reviews the class structure (not tutor mode).
- **Unit tests:** `vitest` is approved as a dev-only dependency. It covers `LocalTime`,
  `Weather.iconFor`, the rotation index, `ApiClient` error handling and the routing guards.
