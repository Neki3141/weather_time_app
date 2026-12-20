# Weather Clock — admin frontend

React + TypeScript (Vite) web app for the desk weather clock. It talks to the FastAPI
backend in `../weather-time-backend/` and does what the old admin page did, plus a preview
of what the clock shows.

- **`/login`** — log in with the admin account (created with `uv run python -m app.cli create-admin`).
- **`/dashboard`** — server status, layout 1/2, rotate + poll seconds, the two places
  (city search, set, remove), and a **Display** button that shows a snapshot of the clock
  screen (one `GET /api/display` per press).

How it is built and why: [`NOTES.md`](NOTES.md). Design: `../docs/superpowers/specs/2026-12-20-frontend-design.md`.

## Run

Needs Node 20.19+ (or 22.12+) and the backend running (default `http://localhost:8000`).

```bash
npm install
npm run dev          # http://localhost:5173 — /api and /health are proxied to the backend
```

Point the dev proxy at another backend, e.g. the CasaOS box:

```bash
API_TARGET=http://192.168.1.50:8000 npm run dev
```

## Check

```bash
npm test             # unit tests (vitest): API layer, auth, routing, services, screen logic
npm run lint         # oxlint
npm run build        # type-check + production build → dist/
```

## Structure

```
src/
├── main.tsx, App.tsx       start; App is the login guard (picks /login or /dashboard)
├── styles/app.css          global only: colour tokens, dark mode, element basics, helpers
├── core/                   Observable base class (lets React follow class state)
├── api/                    ApiClient (the one door to the backend), ApiError, JSON types
├── auth/                   TokenStore (token in sessionStorage), AuthService
├── routing/                Router (History API), resolveRoute (the guard rule)
├── services/               Health, Settings, Places, Display — one class per backend area
├── screen/                 pure logic for the preview: LocalTime, Weather, Schedule, ScreenBuilder
├── app/                    AppServices (wires every class once), ServicesContext
├── hooks/                  useObservable
├── components/<Name>/      one folder per UI component: <Name>.tsx + <Name>.module.css
├── pages/<Name>/           LoginPage, DashboardPage
└── testing/                fakes for the tests (never shipped)
```

Logic lives in classes (`.ts`, tested without a browser); React function components stay thin.
Styles: CSS Modules next to each component, shared basics in `styles/app.css`.

## Serving it from FastAPI (not done yet)

`npm run build` writes static files to `dist/`. To serve them from the backend (one port,
no Node at runtime):

1. Serve `dist/assets/` as static files.
2. Return `dist/index.html` for `/`, `/login` and `/dashboard` (**SPA fallback** — without
   it, reloading `/dashboard` gives 404).
3. Keep `/api/...` and `/health` as they are.
4. Docker: build the frontend in a Node stage and copy `dist/` into the backend image.

All API paths in the code are relative (`/api/...`), so nothing in the frontend changes.
