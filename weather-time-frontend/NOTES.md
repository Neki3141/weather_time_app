# Frontend notes

My notes on how the React frontend is put together. Full design:
`docs/superpowers/specs/2026-12-20-frontend-design.md`.

---

## 1. The big idea: classes for logic, functions for UI

- **Classes** (`.ts`) hold the logic: talking to the server, login state, drawing the OLED.
  They don't know about React.
- **Function components** (`.tsx`) are thin. They show data and call the classes.
- The same shape as the firmware: `Renderer` → abstract `Layout` → `OnePlaceLayout` /
  `TwoPlaceLayout`.
- Why not class components (`extends React.Component`)? React calls them legacy. New
  features and most libraries only work with hooks.

Real-world names: **separation of concerns**, **dependency injection** (services get
`ApiClient` through their constructor), **inheritance** (`Layout`).

## 2. Folder structure

```
src/
  main.tsx                 creates AppServices, renders <App>
  App.tsx                  picks the page from the Router; sends you to /login if no token
  core/Observable.ts       base class: subscribe() + notify(), so React can re-render on change
  app/
    AppServices.ts         builds every class once and wires them together (dependency injection)
    ServicesContext.ts     React context + useServices()
  api/
    ApiClient.ts           one door for every server call: adds the token, handles errors
    ApiError.ts            error with the HTTP status + FastAPI's "detail" message
    types.ts               shapes of the JSON (contract v1, settings, places)
  auth/
    TokenStore.ts          keeps the token (sessionStorage) + why you were logged out
    AuthService.ts         login, logout, who am I
  services/
    HealthService.ts       is the server up?
    SettingsService.ts     get / update layout, rotate, poll
    PlacesService.ts       search a city, set place 1/2, remove
    DisplayService.ts      GET /api/display (the same JSON the Arduino gets)
  routing/
    Router.ts              /login and /dashboard, no extra library
    routes.ts              resolveRoute(): where should this path + login state go?
  oled/                    the Display preview (look-alike, not pixel-exact)
    LocalTime.ts           utc + tz → "07:05", "WED 09 DEC"
    Weather.ts             icon code → which icon; temperature text
    Schedule.ts            which place(s) to show now; rotate/poll limits like the firmware
    OledCanvas.ts          128×64 canvas, scaled up; yellow top, blue bottom
    Layout.ts              abstract class: draw(canvas, views) + shared helpers
    OnePlaceLayout.ts      layout 1 (one place, big time)
    TwoPlaceLayout.ts      layout 2 (two columns)
    Icons.ts               simple weather icon shapes
    DisplayPreview.ts      owns canvas + layouts; ticks each second
  hooks/useObservable.ts   connects an Observable class to React re-renders
  pages/                   LoginPage, DashboardPage
  components/              Card, HealthBadge, UserBar, SettingsForm, PlacesList,
                           CitySearch, DisplayPanel
  styles/app.css
```

## 3. Build order: what comes first, and why

| # | Step | Why at this point |
|---|------|-------------------|
| 1 | Clean template, folders, base CSS, Vite proxy, vitest | every file has a place to go |
| 2 | `types`, `ApiError`, `ApiClient` + tests | every page talks to the server through it: the foundation |
| 3 | `AuthService`, `Router`, `LoginPage`, guard in `App` | nothing else can be reached without a login |
| 4 | Dashboard frame: health, user, logout, cards | the skeleton the features go into |
| 5 | `SettingsService` + `SettingsForm` | the simplest real feature |
| 6 | `PlacesService` + `PlacesList` + `CitySearch` | the same pattern again, a bit bigger |
| 7 | `LocalTime`/`Weather` → `OledCanvas` → `Layout` → `OnePlaceLayout` → `TwoPlaceLayout` → `Icons` → `DisplayPreview` → `DisplayPanel` | the new feature; uses all the data above; built from the inside out |
| 8 | Polish: phone width, lint, build | looks come after things work |

**Rule of thumb:** foundation (server talk) → gate (login) → frame → features from
simplest to hardest → looks last.

## 4. Dev setup

- `npm run dev` → http://localhost:5173. Vite forwards `/api` and `/health` to the backend
  on :8000 (a **proxy**), so the backend needs no CORS.
- All paths in the code are relative (`/api/...`), so the same build works later when
  FastAPI serves it.
- `API_TARGET=http://<box>:8000 npm run dev` points the proxy at another backend.
- Why the proxy? The page on `:5173` and the API on `:8000` are two different "origins".
  The browser blocks calls between origins unless the server allows them (**CORS**).
  Through the proxy, the browser only ever talks to `:5173`.

## 5. Task 2: the API layer (the one door)

From now on no page calls `fetch` itself. Every page asks `ApiClient`, and only
`ApiClient` talks to FastAPI.

```
 ┌───────────────────── Browser (React app) ─────────────────────┐
 │   LoginPage   SettingsForm   PlacesList   DisplayPanel        │  ← pages
 │       └────────────┴──────┬──────┴─────────────┘              │
 │                           ▼                                   │
 │                  ┌─────────────────┐     ┌──────────────┐     │
 │                  │    ApiClient    │────▶│  TokenStore  │     │
 │                  │  (the one door) │     │ (the token)  │     │
 │                  └────────┬────────┘     └──────┬───────┘     │
 │                           │              sessionStorage       │
 └───────────────────────────┼───────────────────────────────────┘
                             │  HTTP  /api/...
                             ▼
                 ┌───────────────────────┐
                 │  FastAPI backend :8000│
                 └───────────────────────┘
```

### A normal call

```
 SettingsForm ── get('/api/settings') ──▶ ApiClient ── asks token ──▶ TokenStore
                                              │
                                              │ GET /api/settings
                                              │ Authorization: Bearer eyJhb...
                                              ▼
                                           FastAPI ── 200 {"layout":1,...} ──▶ back to the form
```

### Errors: two FastAPI shapes → one message

```
 409 {"detail": "Cannot delete the last place"}  →  ApiError(409, "Cannot delete the last place")
 422 {"detail": [{"msg":"a"}, {"msg":"b"}]}      →  ApiError(422, "a; b")
 500  oops   (not JSON)                          →  ApiError(500, "Error 500")
 204  (empty, after DELETE)                      →  no error, returns nothing
```
A page only needs `catch (e) { show(e.message) }`.

### 401 = not logged in / token expired

```
  get / send / delete  ── 401 ──▶ TokenStore.clear("Session expired, please log in again")
                                   └─▶ notify() ─▶ React re-renders ─▶ LoginPage + message
  postForm (login)     ── 401 ──▶ just throw → "Wrong username or password"
```
Login is the exception: there a 401 means a wrong password, not an expired session.

### Classes

```
 «abstract» Observable      subscribe(fn) / notify() / version
        ▲ extends
 TokenStore  ◀── uses ──  ApiClient  ── throws ──▶  ApiError extends Error (status)
 token, message            get, send, delete, postForm
 set(), clear()
```

### Why the tests need no server: dependency injection

```
 Real app:                              Tests:
 new TokenStore(sessionStorage)         new TokenStore(new MemoryStore())        ← fake storage
 new ApiClient(tokens, fetch)           new ApiClient(tokens, fakeFetch(409,…))  ← fake server
```
The class is the same; only the parts plugged in change.

### Why `Observable` is an abstract class

- **Abstract** = never used on its own (`new Observable()` makes no sense). It is only
  a shared base for classes whose changes React must follow.
- Right now only `TokenStore` extends it, but `Router` (Task 3) extends it too:
  both need "tell React when I change". One base class → one way to do it, and
  one hook (`useObservable`) works for both.
- If only one class ever used it, putting `subscribe`/`notify` straight into that
  class would be simpler. A base class pays off from the second user on.

### Does FastAPI only talk to ApiClient?

Almost. Every `/api/...` call goes through `ApiClient`. One exception:
`GET /health` (Task 3, `HealthService`) uses plain `fetch`, because it needs no
token, and a failure there must not log you out. Later, when FastAPI serves the
built app, the browser also loads the page itself from FastAPI (`/`, `/login`,
`/dashboard`). That is the browser downloading files, not `ApiClient`.

```
 Browser ── loads page (/, /login, /dashboard) ──────────▶ FastAPI   (later, after you connect it)
 ApiClient ── /api/auth/token, /api/me, /api/settings,
              /api/places/..., /api/display ─────────────▶ FastAPI
 HealthService ── /health (no token) ────────────────────▶ FastAPI
```

### Why have an API layer at all? (vs `fetch` in every page)

The old admin page used one `<script>` with `fetch` — fine for one page. Its `api()`
helper was already a tiny API layer; `ApiClient` is the same idea as a class.
In React the components *are* the script, so "call the API directly" means `fetch`
inside every component:

```
 Without:                                           With:
 LoginPage     fetch + token + "detail" + 401       LoginPage ─┐
 SettingsForm  fetch + token + "detail" + 401       Settings  ─┤
 PlacesList    fetch + token + "detail" + 401       Places    ─┼─▶ ApiClient ─▶ FastAPI
 CitySearch    fetch + token + "detail" + 401       Search    ─┤   (written once)
 DisplayPanel  fetch + token + "detail" + 401       Display   ─┘
```

| Situation | `fetch` everywhere | `ApiClient` |
|---|---|---|
| Token expires | each page must handle it; forget one → it breaks | one place, every page |
| 422 error | "a; b" here, `[object Object]` there | same message everywhere |
| Change URL prefix / add a header | edit 5+ files | edit 1 file |
| Tests | need browser + server | fake server, milliseconds |

Cost: a few more files. Worth it from ~2 pages and many API calls.

### Where the token lives: sessionStorage vs localStorage

Both the old page and the new one use **sessionStorage** (for now).

```
 sessionStorage (now)                    localStorage (option)
 Tab A: logged in  ✓                     Tab A: logged in  ✓
 New tab B: log in again ✗               New tab B: logged in ✓
 Reload: still logged in ✓               Reload: still logged in ✓
 Close tab: token gone                   Close browser: token stays until the JWT expires
```
("Duplicate tab" copies sessionStorage, so that tab stays logged in.)

- sessionStorage: safer — closing the tab logs you out; a bad script could only grab a
  short-lived token.
- localStorage: handier on a home-network admin page; the JWT still expires on its own.
- Switching is one line in `main.tsx`: `new TokenStore(localStorage)` — possible because
  TokenStore gets its storage through the constructor (dependency injection).
