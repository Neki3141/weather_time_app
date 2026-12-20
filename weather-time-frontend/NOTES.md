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
  screen/                  what the clock screen shows — pure logic, tested (was oled/)
    LocalTime.ts           utc + tz → "07:05", "WED 09 DEC"
    Weather.ts             icon code → which icon (+ emoji); temperature text
    Schedule.ts            which place(s) to show; rotate limit like the firmware
    ScreenBuilder.ts       payload → ScreenModel: every text ready to show (tested)
  hooks/useObservable.ts   connects an Observable class to React re-renders
  pages/                   one folder per page:   LoginPage/LoginPage.tsx (+ .module.css)
                                                  DashboardPage/DashboardPage.tsx
  components/              one folder per component, styles next to it:
                             Card/Card.tsx + Card.module.css
                             HealthBadge/, UserBar/, SettingsForm/, PlacesList/,
                             CitySearch/, DisplayPanel/, OledScreen/ (OledScreen, PlaceFull, PlaceColumn)
  styles/app.css           GLOBAL only: colours, dark mode, body, inputs, buttons, helpers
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

### Routing design (Task 3)

**The guard: which screen for which address**
```
                 ┌──────────── App.tsx (the guard) ─────────────┐
 address bar ───▶│  resolveRoute(path, loggedIn?)               │
 /, /dashboard,  │   logged in?  no  ──▶  LoginPage   (/login)  │
 /login, /xyz    │               yes ──▶  DashboardPage (/dashboard)
                 │   wrong URL for the state? → fix the address │
                 └──────────────────────────────────────────────┘
```
| You go to | Logged out | Logged in |
|---|---|---|
| `/` | → `/login` | → `/dashboard` |
| `/dashboard` | → `/login` | stays |
| `/login` | stays | → `/dashboard` |
| `/anything` | → `/login` | → `/dashboard` |

**Three jobs, three places**
```
 Router          = WHERE am I?        (reads/changes the URL, tells React)
 resolveRoute()  = WHERE SHOULD I BE? (pure rule: no token → /login; tested)
 App.tsx         = puts them together (if they differ → navigate(page, {replace: true}))
```

**What Router does**
```
                   ┌──────────────────────── Router ────────────────────────┐
 address bar  ◀───▶│  path          → reads location.pathname ("/login")    │
 /login            │  navigate(p)   → history.pushState(p)  (no reload!)    │
 /dashboard        │                  then notify()                         │
                   │  Back button   → browser fires "popstate" → notify()   │
                   └───────────────────────────┬────────────────────────────┘
                                               │ notify()  (it's an Observable)
                                               ▼
                         App.tsx re-renders → resolveRoute → LoginPage | DashboardPage
```

**push vs replace**
```
 navigate('/dashboard')                       navigate('/login', {replace: true})
 history: [/login] → [/login, /dashboard]     history: [/] → [/login]
 Back returns to /login                       no extra entry: Back won't land on "/"
```
Redirects by the guard use `replace`, otherwise Back → "/" → redirect forward → stuck.

**Login flow: LoginPage saves the token, the guard moves you**
```
 LoginPage ── login(u, p) ──▶ AuthService ── postForm ──▶ ApiClient ──▶ POST /api/auth/token
                                   │◀────────────── {"access_token":"eyJ…"} (form body, OAuth2)
                                   ▼
                             TokenStore.set("eyJ…") ── notify() ──▶ App re-renders
                                                                    loggedIn = yes → /dashboard
 Logout = the reverse: TokenStore.clear() → notify() → guard → /login
```
One place decides where you go (the guard), so login, logout, expired token and a typed
URL all follow the same rule.

**How React follows the classes**
```
 «abstract» Observable
     ▲             ▲
 TokenStore      Router
     └──────┬──────┘
            ▼
   App.tsx: useObservable(tokens); useObservable(router)  → re-render when either changes
```

**Where the objects are created (one place)**
```
 main.tsx
   └─ new AppServices()                     ← builds everything once
        tokens = new TokenStore(sessionStorage)
        api    = new ApiClient(tokens)
        router = new Router()
        auth   = new AuthService(api, tokens)
        health = new HealthService()
   └─ <ServicesContext value={services}>    ← hands them to every component
        <App/>  → useServices() → { router, tokens, auth, ... }
```

**Files**
```
 main.tsx, App.tsx               start + guard
 app/AppServices.ts              builds and wires all services (dependency injection)
 app/ServicesContext.ts          React context + useServices()
 hooks/useObservable.ts          re-render when an Observable changes
 routing/routes.ts (+ test)      resolveRoute(): the pure rule
 routing/Router.ts (+ test)      History API wrapper; tested with a fake window
 auth/AuthService.ts (+ test)    login / logout / me
 services/HealthService.ts (+ test)  GET /health, plain fetch
 pages/LoginPage.tsx, pages/DashboardPage.tsx
```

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


## 7. Task 4: the dashboard frame

The skeleton the features go into. Tasks 5–8 only fill the cards.
```
 DashboardPage
 ┌──────────────────────────────────────┐
 │ Weather Clock                        │
 │ Server: OK            ◀── HealthBadge│── GET /health (once, no token)
 │ Logged in as demo [Log out] ◀ UserBar│── GET /api/me (once, with token)
 │ ┌─ Card "Display" ─────────────────┐ │
 │ │ (Task 5: settings form)          │ │
 │ └──────────────────────────────────┘ │
 │ ┌─ Card "Places" ──────────────────┐ │
 │ │ (Task 6: list + search)          │ │
 │ └──────────────────────────────────┘ │
 │ ┌─ Card "Preview" ─────────────────┐ │
 │ │ (Task 8: Display button + OLED)  │ │
 │ └──────────────────────────────────┘ │
 └──────────────────────────────────────┘
```
| File | Job |
|---|---|
| `components/Card.tsx` | titled box; takes `title` + `children`; reused 3× |
| `components/HealthBadge.tsx` | `health.check()` once: checking… → OK / down |
| `components/UserBar.tsx` | `auth.me()` once → "Logged in as name" + Log out |
| `pages/DashboardPage.tsx` | puts the pieces together |

**Expired token is now caught — with no new code**
```
 bad token → DashboardPage → UserBar → auth.me() → ApiClient → GET /api/me
                                                     FastAPI: 401
             ApiClient: TokenStore.clear("Session expired, please log in again")
             guard (App): no token → /login + message
```
The 401 rule (Task 2) + the guard (Task 3) already handle it.

**Pattern in every component: load once, ignore the answer if gone**
```tsx
useEffect(() => {                         // runs once, when the component appears
  let alive = true
  health.check().then((up) => { if (alive) setState(up ? 'up' : 'down') })
  return () => { alive = false }          // runs when the component disappears
}, [health])
```
If you log out while a request is still running, the answer arrives after the component
is gone; `alive` stops it from updating something that no longer exists.

**Why HealthBadge doesn't use ApiClient:** ApiClient treats a 401 as "session expired"
and logs you out. A health check needs no token and must never log anyone out —
it only answers "is the server up?".


## 8. Structure: component folders + CSS Modules (company style)

**Logic is grouped by layer, UI by component.**
```
src/
├── styles/app.css            GLOBAL only: colour tokens, dark mode, body, inputs, buttons,
│                             helpers used everywhere (.row .stack .muted .error .ok)
├── api/ auth/ routing/ services/ screen/   logic classes — no UI, no CSS
├── components/
│   ├── Card/         Card.tsx + Card.module.css
│   ├── HealthBadge/  HealthBadge.tsx + HealthBadge.module.css
│   └── UserBar/      UserBar.tsx + UserBar.module.css
└── pages/
    ├── LoginPage/    LoginPage.tsx + LoginPage.module.css
    └── DashboardPage/DashboardPage.tsx          (no own CSS needed → no file)
```
A section-based tree (About/, Projects/ …) suits mostly-UI sites; here most code is logic
(ApiClient has no screen), so logic gets layer folders and only UI gets component folders.

**Folder layout = style. CSS scope = real difference.**
```
 global .css:   .title in Card.css ─┐
                .title in Modal.css ┴─▶ both apply everywhere → clash, last one wins
 CSS Modules:   .title → ._title_a1 / ._title_b2 ─▶ never clash
```
In Vite, `import './Card.css'` is still GLOBAL. `Card.module.css` is scoped:
```tsx
import styles from './Card.module.css'    // { card: "_card_15763_1", title: "..." }
<section className={styles.card}>          // unique name in the browser
<p className={`${styles.badge} ${styles.up}`}>   // two classes
<div className="row">                      // global helper from app.css — still a plain string
```

**When to use which**
| Situation | Use |
|---|---|
| colours, fonts, body, buttons, inputs, dark mode | global file (any size) |
| tiny app, 1 person, < ~10 components | one global file is fine |
| mostly UI, small team, careful names | folder per component + plain `.css` |
| growing app / team / many components | folder per component + **CSS Modules** |
| reusable component library | CSS Modules (must never leak) |

Rule: whole app → `app.css`; one component → `Component.module.css` next to it.
Deleting a component = deleting its folder; nothing left behind in a global file.

**Reuse instead of copy:** the login box now uses `<Card title="Log in">` instead of
copying the card look with a `card` class.

## 9. Task 5: the settings form

```
 page opens
   DashboardPage ── settings.get() ──▶ ApiClient ──▶ GET /api/settings
        │◀──────────── {layout:1, rotate:8, poll:15, places:[...]} ─┘
        ├─▶ <SettingsForm initial={...}/>     the form's starting values
        └─▶ places (kept for Task 6)

 press Save
   SettingsForm ── settings.update({layout:2, rotate:8, poll:15}) ──▶ PATCH /api/settings
        "Saving…" → "Saved ✓"   or   server message ("Input should be less than or equal to 60")
```

**The pattern (Task 6 repeats it): service → component → page**
```
 services/SettingsService.ts     LOGIC: which URL, method, shape   (tested, no UI)
        ▲ uses
 components/SettingsForm/        UI: inputs, Save, messages        (no fetch, no URLs)
        ▲ gets `initial` from
 pages/DashboardPage/            loads data ONCE, passes it down
```
| Layer | Knows about | Doesn't know about |
|---|---|---|
| SettingsService | `/api/settings`, PATCH, JSON | buttons, React |
| SettingsForm | inputs, messages | URLs, tokens, HTTP |
| DashboardPage | which component goes where | how saving works |

**Why the page loads and passes `initial` down:** one `GET /api/settings` returns both the
settings AND the places. The page loads it once and hands each part to the component that
needs it (form now, places list in Task 6) — no double request, one source of truth.
This is called **lifting state up** (the parent owns the data, children get props).

**Inputs hold text, the server wants numbers**
```
 <input type="number"> value is always a STRING: "8"
 server: rotate: int, layout: Literal[1, 2] → "2" is rejected (422)
 so: settings.update({ rotate: Number(rotate), ... })   ← converted in one place (tested)
```

**Two layers of checking: browser first, server always**
```
 rotate = 99
   browser: <input min=2 max=60> → blocks it, tooltip         (comfort, can be bypassed)
   bypassed? server: rotate le=60 → 422 "Input should be less than or equal to 60"  (the real rule)
```

**Files**
```
 services/SettingsService.ts (+ test)     get(), update(patch)
 components/SettingsForm/                 SettingsForm.tsx + SettingsForm.module.css
 pages/DashboardPage/DashboardPage.tsx    loads settings once, shows the form
 app/AppServices.ts                       + settings = new SettingsService(api)
 testing/apiWith.ts                       test helper: logged-in ApiClient + fake server
```
Check on the real thing: change layout → Save → the Arduino switches at its next poll.

## 10. Task 6: places list and city search

```
 Places card
 ┌──────────────────────────────────────────┐
 │ 1  AMSTERDAM (NL)              [Remove]  │ ◀─ PlacesList  ── DELETE /api/places/0
 │ 2  HOME (VN)                   [Remove]  │
 │ [ amsterdam                ]             │ ◀─ CitySearch
 │ [ Label (optional, max 16) ]  [Search]   │    ── GET /api/places/search?q=amsterdam
 │ ┌ Amsterdam, NL (52.37, 4.89) ─────────┐ │
 │ │ [→ Place 1] [→ Place 2]              │ │    ── PUT /api/places/0 {label, query, lat, lon, country}
 │ └──────────────────────────────────────┘ │
 │ Place 1 is now AMSTERDAM ✓               │ ◀─ one message line, owned by the page
 └──────────────────────────────────────────┘
```

**Which button calls what — and what changes**
```
 [Search]       GET    /api/places/search?q=…   READ only: asks OWM for candidates.
                                                 Results live only in CitySearch's state —
                                                 nothing is saved, the clock doesn't change.
 [→ Place 1/2]  PUT    /api/places/{0|1}         WRITE: saves that city in the slot (DB).
                                                 The Arduino shows it at its next poll.
 [Remove]       DELETE /api/places/{0|1}         WRITE: clears the slot (409 if it's the last).
```
Searching is "window shopping"; only → Place 1/2 buys.

**Data down, events up (lifting state up)**
```
                     DashboardPage  (owns: places[], placesMsg)
   places ↓         ╱                ╲        ↑ onChanged / onMessage
   onChanged ↑     ╱                  ╲
          PlacesList                  CitySearch
          Remove → service.remove     search + choose → service.set
               └──── "something changed" ───┘
                            ▼
          page: placesChanged(msg) → settings.get() → setPlaces(new list)
                (ONLY the list — the settings form keeps unsaved edits)
```
Children never change the list themselves; they tell the page, the page reloads from the server.

**Label rules — two layers + the server**
```
 input maxLength={16}       stops normal typing                     (comfort)
 PlacesService.set()        empty → city name; cut to 16 (tested)   (our code)
 server PlaceIn             1..16 chars, stores UPPERCASE           (the real rule)
```

**`lastQuery` vs `q`:** `q` is whatever is in the box right now; `lastQuery` is what was
typed when the shown results were fetched. If you type something new but don't press
Search, the results on screen still belong to the old text — so `PUT` sends `lastQuery`
(the `query` field that matches those results).

**Security:** city names come from OWM (outside data) and are rendered as React text
(`{p.label}`), never as HTML — a city named `<script>` shows as text and can't run.

**Checked in the browser:** search → 5 results; → Place 1 with no label → AMSTERDAM (NL);
unsaved rotate edit kept; long label → "HOME SWEET HOME!" (16); "No city found";
remove; remove last → "Cannot delete the last place".

**Files**
```
 services/PlacesService.ts (+ 6 tests)   search(q), set(slot, city, label, query), remove(slot)
 components/PlacesList/                  PlacesList.tsx + .module.css
 components/CitySearch/                  CitySearch.tsx + .module.css
 pages/DashboardPage/DashboardPage.tsx   owns places + message, reloads only the list
 app/AppServices.ts                      + places = new PlacesService(api)
```
After Task 6 the dashboard does everything the old admin page did.

## 11. Task 7: the preview's logic (pure, tested — no drawing)

Before drawing, the preview answers three questions from the `/api/display` JSON:
```
 /api/display {"layout":1,"rotate":8,"utc":…,"places":[{"city":"AMSTERDAM","tz":3600,"temp":7,"icon":"04d",…}]}
   ├─▶ Schedule.chooseView(payload, utc)   WHICH place(s)?  → layout 1, place [0]
   ├─▶ LocalTime.fromUtc(utc, tz)          WHAT TIME there? → "08:00", "SUN 20 DEC"
   └─▶ Weather.iconFor("04d","CLOUDY")     WHICH ICON?      → 'cloud'
       Weather.formatTemp(7)               TEMP TEXT?       → "+7"
```
All three are ports of the firmware, so the preview follows the Arduino's rules.

- **LocalTime** (firmware `lib/core/clock/LocalTime`): `utc 0 + tz 3600 → "01:00" "THU 01 JAN"`;
  `tz -3600 → "23:00" "WED 31 DEC"` (rolls back a day). No year, like the OLED.
  Uses `getUTC*()` because we already added the offset ourselves — `getHours()` would add
  the laptop's own time zone on top.
- **Weather** (firmware `Weather.cpp`): `01d sun · 01n moon · 02 partlyCloudy · 03/04 cloud ·
  09+DRIZZLE drizzle · 09/10 rain · 11 storm · 13 snow · 50 fog · else unknown`;
  `7 → "+7"`, `-150 → "-99"`.
- **Schedule**: layout 2 + 2 places → both; layout 2 + 1 place → layout 1;
  layout 1 + 2 places → `floor(utc / rotate) % 2` by SERVER time, so the snapshot shows the
  place the real clock shows at that second. `rotate` clamped 3..60 like the firmware.

**Why logic is separate from drawing:** pure functions (data in → data out) are tested in
milliseconds; the canvas (Task 8) is checked by eye. If the preview is wrong, the tests say
whether logic or drawing is to blame. Term: **separating pure logic from side effects**.

Files: `screen/LocalTime.ts`, `screen/Weather.ts`, `screen/Schedule.ts` (+ 27 tests).

### Are test files sent to the browser? No.

`vite build` starts at `main.tsx` and follows `import`s. Nothing in the app imports a
`.test.ts` file, so tests never reach `dist/`:
```
 main.tsx ─▶ App ─▶ pages ─▶ components ─▶ services ─▶ ApiClient   ✓ in dist/assets/index-….js
 ApiClient.test.ts ─▶ fakeFetch, vitest        ✗ nobody in the app imports it → not shipped
```
```
 dist/  (what a server sends)   index.html 0.5 kB · index-….css 3 kB · index-….js 229 kB (72 kB zipped)
```
| Thing | Why not shipped |
|---|---|
| `*.test.ts` | only vitest reads them (`include` in vite.config.ts) |
| `src/testing/` | only tests import it |
| `vitest` | a devDependency (like pytest in the backend's dev group) |

Checked: built, grepped `dist/` for `vitest`, `MemoryStore`, `fakeFetch`, test names → none.
Exception: `npm run dev` serves any `src/` file on request, but only on your own machine.
Term: **bundling / tree-shaking** — unused code falls off the tree.


## 12. Task 8: the Display preview — and where its code lives

**Decision (2026-12-20):** no pixel canvas. A normal card in the site theme (light/dark),
arranged like the OLED, emoji for the weather. Snapshot: one fetch per button press.
```
 Layout 1                                   Layout 2
┌───────────────────────────────────┐     ┌────────────────┬────────────────┐
│ AMSTERDAM              SUN 20 DEC │     │ AMSTERDAM      │ HANOI          │
├───────────────────────────────────┤     │ SUN 20 DEC     │ MON 21 DEC     │
│ 21:17                      ☁️     │     │     21:17      │     03:17      │
│                           +7°C    │     │ ────────────── │ ────────────── │
├───────────────────────────────────┤     │ ☁️ +7°         │ 🌙 14°         │
│ CLOUDY       H 8° · L 7° · HUM 97%│     │    CLOUDY      │    CLEAR       │
└───────────────────────────────────┘     └────────────────┴────────────────┘
```

**Flow: logic class → model → UI**
```
 [Display] → DisplayPanel → display.get() → GET /api/display   (one fetch)
               │
               ▼
 ScreenBuilder.build(payload)            LOGIC (pure class, tested)
   ├─ Schedule.chooseView   which place(s); layout 2 + 1 place → layout 1
   ├─ LocalTime             "21:17", "SUN 20 DEC"
   └─ Weather               "04d" → cloud → ☁️ ;  7 → "+7°"
               │
               ▼ ScreenModel { layout, places: [{ city, date, time, icon, temp, status, details }] }
 <OledScreen screen={…}/>                UI (HTML + CSS Module, no logic)
   ├─ layout 1 → <PlaceFull/>            arranged like OnePlaceLayout.cpp
   └─ layout 2 → <PlaceColumn/> ×2       arranged like TwoPlaceLayout.cpp
```
The whole screen content is tested (e.g. layout 1 Amsterdam → "+7°", "☁️",
"H 9° · L 3° · HUM 82%") — a canvas could only be checked by eye.
Term: **view model** (ScreenModel = data shaped exactly for one view).

**Where the code lives: logic vs UI**
```
 src/screen/                  ← LOGIC: plain TS, no React/JSX/CSS (renamed from oled/)
   LocalTime.ts  Weather.ts  Schedule.ts  ScreenBuilder.ts   (+ tests)
 src/components/OledScreen/   ← UI: React + CSS, no logic
   OledScreen.tsx  PlaceFull.tsx  PlaceColumn.tsx  OledScreen.module.css
 src/components/DisplayPanel/ ← UI: the button, calls DisplayService + ScreenBuilder
```
- `components/` = things you can SEE (component + its styles).
- logic folders (`api/ auth/ routing/ services/ screen/`) = things that COMPUTE.
- Logic doesn't go in `components/`: it would mix tested pure code with UI code.
- `oled/` was renamed `screen/` once it stopped drawing OLED pixels — names should say
  what the code does now.

**Two company-style ways to organise folders**
```
 Layer folders (this app)                 Feature folders (big apps, many teams)
 src/api/ auth/ services/ screen/         src/features/display/
 src/components/…  src/pages/…              ├── logic/ (LocalTime, ScreenBuilder …)
                                            ├── DisplayService.ts
                                            ├── DisplayPanel/
                                            └── OledScreen/
```
| | Layer folders | Feature folders |
|---|---|---|
| all code of one feature | spread over a few folders | one folder ✓ |
| all services / all logic | one folder ✓ | spread over features |
| fits | small/medium apps | big apps, each team owns a feature |
Search: *feature-based folder structure*, *feature-sliced design*.

## 13. Task 9: polish + final review

- 360 px wide, dark + light: no sideways scroll. Label placeholder shortened to fit.
- Buttons locked while their request runs (Remove, → Place 1/2 have their own flags) → no double clicks.
- Own favicon (clock + sun), README rewritten for this project.
- Quality gate (what a company CI runs): `npm run lint && npm test && npm run build` → all green.

**Fixed after the final review (both test-first):**
```
 1. Server off → "Server not reachable" everywhere (not "Error 502" / "Failed to fetch")
      fetch throws (no network)            → ApiError(0,   "Server not reachable")
      proxy answers 502/503/504, no detail → ApiError(502, "Server not reachable")
      503 WITH detail ("no places configured") → keeps the server's message
 2. A late 401 from an OLD token no longer logs out a NEW session
      request remembers sentToken; on 401: clear only if tokens.token === sentToken
```
Term for #2: a **race condition** (two things finish in an unexpected order).

**Known small things (deferred, not fixed):** 422 messages lack the field name; a search of
only spaces reaches the server; places reloads could land out of order; the settings card
stays "Loading…" if the first load fails (error shown at the top); duplicate React key if
both places have the same label; a11y: inputs without labels, messages without
`aria-live`; "Saved ✓" stays after editing again.

**Not done (owner's part):** serving `dist/` from FastAPI + SPA fallback, Docker — see README.
