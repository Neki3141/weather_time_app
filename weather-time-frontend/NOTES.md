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
    Schedule.ts            which place(s) to show; rotate limit like the firmware
    OledCanvas.ts          128×64 canvas, scaled up; yellow top, blue bottom
    Layout.ts              abstract class: draw(canvas, views) + shared helpers
    OnePlaceLayout.ts      layout 1 (one place, big time)
    TwoPlaceLayout.ts      layout 2 (two columns)
    Icons.ts               simple weather icon shapes
    DisplayPreview.ts      owns canvas + layouts; draw(payload) = one snapshot per button press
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

## 6. Task 3: login, routing — and how React (SPA) differs from a classic site

### Classic website (multi-page app)
The server picks the page and sends a whole new HTML page each time.
```
 Browser ── POST /login ──────────────▶ Server  checks password
         ◀─ 303 redirect → /dashboard ─
         ── GET /dashboard ───────────▶         builds dashboard HTML
         ◀─ <html> new page </html> ───         (full reload)
```

### React (single-page app, SPA)
The server sends the HTML once; after that only JSON. React draws the pages in the browser.
```
 Browser ── GET / (first visit) ───────────▶ Server
         ◀─ index.html + app.js (ALL pages) ─
   inside the browser from now on:
   LoginPage ── POST /api/auth/token ──────▶ checks password
             ◀─ {"access_token":"eyJ…"} ───  (JSON, not HTML)
   TokenStore.set → App re-renders → Router.pushState('/dashboard')   (no request!)
   DashboardPage ── GET /api/settings ─────▶
                 ◀─ {"layout":1,...} ──────  (JSON)
```
`/dashboard` is not a page on the server any more — it is a name for a screen the
Router manages in the browser.

| | Classic | React SPA |
|---|---|---|
| Who picks the page | server | Router + App.tsx in the browser |
| Server sends | HTML per page | HTML once, then JSON |
| Changing page | full reload | swap components, no reload |
| "Logged in" | server cookie/session | token in sessionStorage + guard in App |

The old admin page was already half an SPA: one HTML file that showed/hid the login form
and the app with JS. It just never changed the address bar.

### What Router does
```
 address bar ◀──▶ Router   path        → reads location.pathname
                           navigate(p) → history.pushState (no reload) + notify()
                           Back button → "popstate" → notify()
                              │ notify()
                              ▼
                  App.tsx: resolveRoute(router.path, loggedIn) → LoginPage | DashboardPage
```
- Router = WHERE am I? · resolveRoute = WHERE SHOULD I BE? · App = if they differ → navigate.
- Redirects use `replace` (no new history entry), so Back doesn't bounce you around.
- LoginPage only saves the token; the guard in App does the redirect (one place decides).
- Tested with a fake window (`Router.test.ts`) — dependency injection again.

### SPA fallback (needed when FastAPI serves the app)
Reload on `/dashboard` → the browser DOES ask the server `GET /dashboard`.
The server must answer with the same `index.html`; then React starts and Router shows the screen.
```
 Vite dev (now):    GET /dashboard → index.html  ✓ automatic
 FastAPI (later):   GET /, /login, /dashboard → index.html   (else 404)
                    /api/...                  → the API as today
```

### SPA vs MPA: benefits and drawbacks

```
 SPA (send all at once)                  MPA (HTML per page, like before)
 1st visit: index.html + app.js (big)    every click: new full HTML page (small)
 after that: only JSON                   server builds each page
 React swaps screens in the browser      browser reloads on every click
```

**SPA**
| Benefits | Drawbacks |
|---|---|
| fast after the first load (only JSON travels) | slower first visit (download + start all JS) |
| smooth: no white flash, state survives between screens | needs JavaScript (off/broken → blank page) |
| rich interaction is easy (OLED preview) | more complexity: Node, build, routing, SPA fallback |
| backend is just an API: website, phone app, Arduino share it | SEO harder (doesn't matter behind a login) |
| frontend/backend built and deployed apart | duplicated knowledge (`types.ts` vs `schemas.py`) |
| | **Back button breaks unless you add a router** (see below) |
| | easy to fool yourself about security (backend must still check) |

**MPA**
| Benefits | Drawbacks |
|---|---|
| simple: one project, no build | full reload on every click: flash, scroll + unsaved edits lost |
| fast first view, works without JS | more server work + traffic (whole page every time) |
| great for SEO | rich interaction needs JS bolted on |
| one source of truth (validation only on server) | HTML pages don't serve a phone app / Arduino (still need an API) |
| Back button + links work for free (every page is a real URL) | |

```
 content, SEO matters       → MPA    (blog, news, shop, docs)
 interactive, behind login  → SPA    (dashboards, editors, Gmail, admin tools)
 both                       → hybrid (Next.js, Remix)
```
Here: behind a login, home LAN, backend already a JSON API, interactive preview → SPA fits
(but with only 2 screens an MPA would also be fine).

### The Back button problem — and our fix

An SPA never really leaves the page, so the browser has no history to go back through:
```
 SPA WITHOUT a router (like the old admin page):
   [login form] → log in → JS hides form, shows app     (URL stays "/")
   press Back → browser leaves the whole site ✗
   reload → always starts at the beginning ✗, can't bookmark a screen ✗
```
**Fix = the History API**, which our `Router` uses:
```
 navigate('/dashboard') → history.pushState()  → a real history entry + URL, no reload
 press Back            → browser fires "popstate" → Router.notify() → App shows that screen
 reload / bookmark     → URL is real → SPA fallback returns index.html → Router shows it
```
How it behaves in this app:
- Redirects by the guard use `replace`, so Back never lands on a screen that would bounce
  you forward again (no "Back trap").
- Logged in, at `/dashboard`, press Back → you leave the site (the login screen isn't in
  history — you can't "go back" to logging in). Log out → `/login`.
- Things inside a screen (search results, the opened preview) are not in the URL, so Back
  doesn't undo them. If that ever matters: put them in the URL, e.g. `/dashboard?q=hanoi`.
- Tested: `Router.test.ts` → "Back button (popstate) notifies so React re-renders".

### Is it good design that the frontend decides so much?

Frontend decides what to **show**; backend decides what is **allowed**.
```
 FRONTEND (browser) — presentation          BACKEND (FastAPI) — truth + rules
 which screen (/login, /dashboard)          who you are (password, JWT)
 how the dashboard looks                    what you may do (every /api needs a token)
 the OLED preview drawing                   what is valid (layout 1|2, rotate 2..60)
 friendly messages                          the data (SQLite) + weather + contract v1
```
- `/login` and `/dashboard` are screen names now, not server endpoints. The server
  endpoints are still `/api/...` and FastAPI owns them.
- The dashboard layout lives in the frontend like the OLED layout lives in the firmware:
  the server sends `{"layout": 2, ...}`, the client decides where things go.
- The guard in App.tsx is **not security** — only comfort. Skip it with DevTools and the
  dashboard's first `GET /api/settings` gets 401: empty screen, no data.

Honest downsides:
| Downside | Here |
|---|---|
| Duplicated knowledge (`types.ts` copies `schemas.py`, form copies min/max) | real; backend still validates. Later: generate types from `/openapi.json` |
| More moving parts (Node, Vite, build) | real; for forms only, the old single HTML was enough |
| SPA fallback needed in FastAPI | small, one-time |

```
 A) one HTML + script (old)         → simplest; fine for forms
 B) server-rendered (Jinja)          → server picks pages; classic site
 C) React SPA (this)                 → most work; best for interactive parts (OLED preview)
```

### Big sites: 100 pages, 2 are admin

**Download size → code splitting / lazy loading.** By default Vite puts every page in one file:
```
 default:  app.js = [home][shop]...[page 100][ADMIN][ADMIN]   ← everyone downloads all
 split:    main.js = [router][home]  + shop.js, blog.js, admin.js on demand
```
```ts
const AdminPage = lazy(() => import('./pages/AdminPage'))   // fetched only when opened
```
Not worth it for our 2 screens (~60 KB zipped), one line per page if it grows.

**"Can a normal user force the admin page?" → yes, always, and that's OK.** `admin.js` is a
public file; you cannot hide frontend code. The data is what's protected:
```
 user forces /admin → admin.js runs → GET /api/users (normal-user token)
                                          → FastAPI: admin only → 403 ✗ → empty screen
```
```
 1. Frontend code is PUBLIC — never put secrets in it (no API keys, no OWM_API_KEY, no passwords).
 2. Every protected thing is checked on the BACKEND, on every request.
```
With normal users the backend would need **roles** (admin/user) checked per route.
Search terms: *code splitting*, *lazy loading*, *never trust the client*.

### Decision: OLED preview = snapshot (2026-12-20)
```
 press "Display"         → 1 × GET /api/display → draw 1 frame (no timers)
 press "Refresh display" → 1 × GET /api/display → draw 1 frame
```
No polling, no ticking clock. `DisplayPreview.draw(payload)` instead of setData + render each second.
