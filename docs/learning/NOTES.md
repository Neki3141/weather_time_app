# Backend notes

My notes from building the display server, grouped by topic. Short answers to things
I asked while learning. Add to it as I go.

---

## 1. HTTP basics

### What an HTTP server is
A program that waits on a **port** (we use 8080) for text messages called **requests**,
and answers each one with a **response**.

A request from the Arduino looks like:
```
GET /api/display HTTP/1.0
Host: 192.168.1.50:8080
Connection: close
```

A response has three parts:
```
HTTP/1.1 200 OK                    ← status line (status code)
content-type: application/json     ← headers
content-length: 257
                                   ← empty line
{"v":1,"layout":2,...}             ← body
```

### Status codes I've met
| Code | Meaning | Whose fault | When I saw it |
|---|---|---|---|
| 200 | OK | — | normal answer |
| 404 | Not Found | client | path has no route (`/health` before I wrote it) |
| 405 | Method Not Allowed | client | path exists but not for that method (`POST /health`) |
| 422 | Unprocessable Content | client | bad input (`/try/places/abc`) |
| 500 | Internal Server Error | **server** | my code broke (returned something that didn't fit `response_model`) |

Rule of thumb: **4xx = the client sent something wrong, 5xx = the server broke.**
A 500 shows no details to the client — the real error is in the **server terminal**.

### curl flags
- `curl -i URL` — `-i` = **include response headers** in the output (not "POST"!).
- `curl -X POST URL` — `-X` sets the **method**. Without it curl sends `GET`.

---

## 2. Who does what: uvicorn vs FastAPI

```
curl / Arduino ──TCP──▶ uvicorn ──ASGI──▶ FastAPI ──▶ my function
```

- **uvicorn** = the **ASGI server**. Listens on the port, reads raw bytes, passes the
  request to the app, sends the response bytes back. Adds network headers:
  `server: uvicorn`, `date`. Also handles closing the connection.
- **FastAPI** = the app. **Routing** (match method + path to a function), **validation**,
  turning my return value into JSON. Adds `content-type: application/json` and
  `content-length`.
- **ASGI** = the standard way a Python web server talks to a Python web app.

### What happens on `curl ".../try/places/abc?q=amsterdam"`
1. curl opens a TCP connection to port 8080 and sends `GET /try/places/abc?q=amsterdam`.
2. uvicorn reads it and hands it to the FastAPI `app`.
3. FastAPI's **router** matches the path to `read_place`.
4. Before calling it, FastAPI **validates** the parameters against my type hints.
   `"abc"` is not an `int` → it builds a **422** response itself.
   **My function never runs.**
5. uvicorn sends the response back; curl prints it.

---

## 3. Running the server

```bash
cd weather-time-backend
uv run fastapi dev app/main.py --port 8080        # file path, with a slash
uv run uvicorn app.main:app --reload --port 8080  # import string, with dots
```

### Why `uvicorn app/main:app` doesn't work
uvicorn wants an **import string** `module:variable`, written like Python's `import`
— with **dots**, not slashes.

| File | Python import | uvicorn |
|---|---|---|
| `main.py` | `import main` | `main:app` |
| `app/main.py` | `import app.main` | `app.main:app` |

- `app.main` = package `app` (a folder with `__init__.py`) → module `main`.
- `:app` = the variable `app = FastAPI(...)` inside that file.
- Run it from `weather-time-backend/` — Python looks for the `app` package from the
  current folder.
- `fastapi dev` takes a real file path and works out the import string for me.

`--reload` restarts the server when I save a file.

---

## 4. Path and query parameters

```
/api/places/1?q=amsterdam
            ↑  └────┬────┘
  path parameter   query parameter
```

- **Path parameter** = part of the path, says *which thing* (place 0 or 1).
- **Query parameter** = after `?`, an option or search term.
- In FastAPI both are just function arguments. Name in `{braces}` in the path → path
  param; otherwise → query param.
- The **type hint** makes FastAPI convert text → value (`"1"` → `1`) and reject bad input
  with **422**.
- Limits: `Annotated[int, Path(ge=0, le=1)]`, `Annotated[str, Query(min_length=2)]`.
- **Required vs optional:** no default = required (missing → 422 `"type":"missing"`).
  `= None` = optional.
- In a 422 body, `loc` says **where** (`path`, `query`, `response`), `msg` says **what**.
- `description=` does nothing at runtime — it's only documentation shown in `/docs`.

---

## 5. Pydantic models (schemas)

A **schema** describes a data shape: which fields, which types, which limits.
A Pydantic model (`class X(BaseModel)`) checks data **when the object is created** —
bad data raises `ValidationError` right away.

- Nesting: `places: list[Place]` — a model inside a model.
- `Literal[1]` → must be exactly 1. `Literal[1, 2]` → 1 or 2.
- `Field(ge=2, le=60)` → number limits.
- `Field(min_length=1, max_length=16)` → for strings **and lists**.
  (`min_items` / `max_items` are old Pydantic v1 names — deprecated.)
- `Field(...)` — `...` means "required". Without a default it's required anyway.

### Lax mode: what happens with `temp=7.0` and `temp=7.4` on an `int` field
| Input | Result |
|---|---|
| `7.0` | accepted → `7` (no information lost) |
| `"7"` | accepted → `7` |
| `7.4` | **rejected** (`int_from_float`: has a fractional part) |

Pydantic converts only when nothing is lost. ⚠️ OpenWeatherMap sends `"temp": 7.38`,
so in Lesson 3 I must `round()` it myself before building a `Place`.

### Useful methods
- `payload.model_dump()` → Python **dict**
- `payload.model_dump(mode="json")` → dict with only JSON-safe values
- `payload.model_dump_json()` → JSON **string**, compact by default

---

## 6. What a route can return

On the wire a response is **always just bytes**. FastAPI turns whatever I return into
bytes using one rule:

```
my function returns X
        │
 Is X a Response? ──yes──▶ send it exactly as is (no checks at all)
        │no
        ▼
 1. convert X to JSON-friendly data (dict, list, str, int, bool, None, model, ...)
 2. if response_model is set: validate + filter against it
 3. wrap in a JSONResponse (adds content-type: application/json)
```

In the end **every route returns a Response** — sometimes I make it, sometimes FastAPI.

### `response_model` = a promise
`@app.get("/api/display", response_model=DisplayPayload)` promises the body is
contract v1. FastAPI checks it **after** my function returns.

- Returning `["apple", "banana"]` there → **500**, `ResponseValidationError`,
  `loc: ('response',)` — the problem is in what the **server sent**, not what the
  client sent. That's why 500 and not 422.
- The same list from a route **without** `response_model` → 200. The types are fine;
  they only fail where they break a promise.
- Why it's good: the Arduino can never get anything but contract v1. A mistake becomes
  a loud 500 in **my** terminal, not weird pixels on the OLED.

### Returning a `Response` skips all checks
- `Response` and **all its subclasses** skip `response_model`: `JSONResponse`,
  `HTMLResponse`, `PlainTextResponse`, `RedirectResponse`, `FileResponse`,
  `StreamingResponse` (from `fastapi.responses`). This is **inheritance**:
  a `JSONResponse` *is a* `Response`.
- Proof: `return Response(content="banana", media_type="application/json")` with
  `response_model=DisplayPayload` → **200** `banana`. FastAPI didn't look.
- So: **always build the Response from a validated model**, never from loose strings.
  Then the safety is in *my* `DisplayPayload(...)` call instead of in `response_model`.
- `response_model` then only does **documentation** for `/docs`.

### `response_model` vs `response_class`
| Setting | Describes | Our route |
|---|---|---|
| `response_model=` | the **letter**: data shape in the body | `DisplayPayload` |
| `response_class=` | the **envelope**: which kind of Response | default `JSONResponse` |

Don't put `Response` in `response_model` — every route returns a Response, so that
tells nobody anything.

### Errors: raise, don't return
```python
from fastapi import HTTPException
raise HTTPException(status_code=503, detail="no places configured")
```
`raise` stops the function; FastAPI turns it into `{"detail": "..."}`.
**Return for success, raise for errors.** (Lesson 2: 409, 503.)

---

## 7. `DisplayPayload` vs `Response` — letter and envelope

```
Response  (the envelope)
┌───────────────────────────────────────────┐
│ HTTP/1.1 200 OK                ← status   │
│ content-type: application/json ← headers  │
│ content-length: 257                       │
│ connection: close                         │
│                                           │
│ {"v":1,"layout":2,...}  ← body = the      │
│                           DisplayPayload  │
│                           turned into text│
└───────────────────────────────────────────┘
```

- `DisplayPayload` = the **data**. Python object with fields. Knows nothing about HTTP.
- `Response` = the **HTTP message**: status + headers + body bytes.
- Same values because the body **is** the payload as text. The difference is around it.

```python
payload.layout             # 2
payload.model_dump_json()  # '{"v":1,"layout":2,...}'  — just text now
resp.layout                # AttributeError — a Response has no fields
resp.body                  # b'{"v":1,...}'
resp.headers               # status/headers live here
```

Use a `Response` only when I need to control the envelope (headers, status).

---

## 8. Connections: who hangs up?

### Keep-alive vs close
- **HTTP/1.1** default = **keep-alive**: connection stays open for more requests
  (fast for browsers).
- `Connection: close` = "hang up after this response".

### How our Arduino does it (`firmware_arduino/src/net/ServerClient.cpp`)
```
Arduino                                    Server (uvicorn)
   │── GET ... HTTP/1.0                       │
   │   Connection: close  ──────────────────▶ │  "please hang up after"
   │ ◀────────────────── 200 OK + headers     │
   │ ◀────────────────── {"v":1,...}          │
   │ ◀──────────────────  [close]             │  server hangs up = end of body
   │ sees connected() == false → done         │
   │ client.stop()  (cleanup)                 │
```
- The **Arduino asks**, the **server closes**.
- The firmware reads `while (connected() || available())` — it knows the body is done
  when the server hangs up. It doesn't use `Content-Length`.

### Why I didn't add `Connection: close` in my code
The Arduino already asks for it, and uvicorn respects that and closes by itself
(tested: closed in 0.001 s and added `connection: close` automatically).
Adding it myself would be **dead code**.
Lesson: **check before copying** — the fake server needs it because Python's simple
`http.server` doesn't do it; uvicorn does.

### Two ways to know where a body ends
1. `Content-Length: 257` → read exactly 257 bytes (browsers, keep-alive).
2. Connection closed → "when I hang up, that's the end" (our Arduino).

My server sends both, so any client is happy.

### Why the server should close, not the Arduino
| | Server closes (now) | Arduino closes after Content-Length |
|---|---|---|
| Arduino code | read until hang-up — simple | parse header + count bytes |
| Speed | same | same |
| Cut-off response | JSON parse fails → detected | byte count short → detected |
| Who keeps TCP `TIME_WAIT` | **server** (plenty of memory) | **Arduino** (few sockets) |

In TCP, **the side that closes first** keeps a record of the old connection for a
while (`TIME_WAIT`). Fine on a PC, bad for a WiFiNINA chip with a handful of sockets.
→ Letting the server close is the classic choice for small devices.

No keep-alive either: **one request every 15 s** → a fresh connection each time is
simpler and survives WiFi drops better.

---

## 9. Swagger (`/docs`)

- Click **Try it out** → fill fields → **Execute** → scroll down to **Server response**
  for the real status, body, headers.
- The **Responses** section below is only **documentation** of what *might* come back.
  Without a `response_model` it just shows `"string"`.

---

## 10. Host binding: `127.0.0.1` vs `0.0.0.0`

A server **binds** (attaches) its socket to an **IP + port**. The OS delivers an incoming
packet only to a socket whose IP matches the packet's **destination IP**.

| Bind address | Who can reach it |
|---|---|
| `127.0.0.1` (loopback, `lo`) | only programs on this PC — packets to it never leave the machine |
| `192.168.10.226` (`wlan0`) | devices on the WiFi (the Arduino) |
| `0.0.0.0` | wildcard: **every** address this PC has |

- The Arduino sends to `192.168.10.226:8000`. A server bound to `127.0.0.1:8000` doesn't
  match → OS answers "connection refused" → `HTTP connect failed`.
- `uvicorn` / `fastapi dev` default to `127.0.0.1` **for safety** (half-finished server
  not open to the whole WiFi). Opt in with `--host 0.0.0.0`.
- `--reload` reloads **code**, never command-line options → restart to change `--host`.
- One port = one listener → second server fails with `Address already in use`.
- `curl: Failed to connect … after 0 ms` = refused instantly (wrong host/port, nobody
  listening). A **firewall** usually makes curl **hang** → timeout.
- Check what listens: `ss -ltn | grep 8000`.
- Docker (Lesson 7): must use `0.0.0.0`, else it only listens inside the container.

## 11. Configuration and secrets (`config.py`, `.env`)

Some values depend on **where** the server runs (laptop vs CasaOS), not on what it does:
database path, API keys, cache time. Don't type them into the code → read them from
**environment variables** ("store config in the environment", *Twelve-Factor App*).

- `.env` = `KEY=value` lines for local dev. **Git-ignored** — secrets never go in git.
- `.env.example` = same keys, fake values. Committed. Tells people what to set.
- `pydantic-settings`: `class Settings(BaseSettings)` — like a Pydantic model, but values
  come from env vars / `.env`, and are **validated at start-up** (`WEATHER_CACHE_SECONDS=ten`
  → server refuses to start).
- `DATABASE_URL` in env → `database_url` field (case-insensitive match).
- `settings = Settings()` at the bottom of `config.py` = **module-level singleton**:
  Python runs a module once, so every `from app.config import settings` gets the same object.
- `env_file=".env"` is relative to the folder I **run from**, not to `config.py`.

### Who wins
```
shell / Docker env var   >   .env file   >   default in code
```
Tested: `.env` says 300, `WEATHER_CACHE_SECONDS=30 uv run ...` → 30.

### Secrets in Docker (Lesson 7)
- `docker-compose.yml` with `env_file: .env` reads `.env` **on the host** and passes the
  values into the container as env vars **at start-up** (a copy, not a link → restart to
  pick up changes). No `.env` file inside the container.
- **Runtime secrets, not build-time**: the **image** must contain no secrets.
- `COPY . .` in a Dockerfile would bake `.env` into the image. `.gitignore` does NOT stop
  that → use **`.dockerignore`**.
- If a key leaks (git, Docker Hub): deleting the file is not enough → **revoke and make a
  new key** (**rotating a secret**).

---

## 12. Why a database (and not a variable)

- A **variable** lives in **RAM** → gone when the process stops (reload on save, power cut,
  container update). The display would go back to the defaults.
- A **database** lives on **disk** → survives restarts. **SQLite** = whole database in one
  file (`data/display.db`), no separate server.
- For just layout + 2 cities a JSON file would also work. A DB wins as the app grows:
  users and device keys (more tables), searching ("find key X"), rules the DB enforces
  (unique `position`), safe saves when two requests write at once (**transactions**).
- **Single source of truth**: only the server remembers. The Arduino keeps the layout in
  RAM too, but that's fine — after a reboot it just asks the server again.
- **Keep code and data apart**: code (Docker image) is replaced on every update; data
  (`display.db`) lives outside the container on a **persistent volume**. That's what makes
  frequent updates (**CI/CD**) safe. App = **stateless**, state lives in the DB.
- **ORM** (SQLModel): class = table, attribute = column, object = row.

## 13. Python without SQLite (`No module named '_sqlite3'`)

- Read a traceback **from the bottom**: last line = what, frames above = where.
- All frames were in `~/.pyenv/versions/3.12.10/lib/...` (Python's own library), not in
  `app/` → not my code's fault.
- pyenv **compiles** Python; if `libsqlite3-dev` is missing at build time, it silently
  skips `_sqlite3`. Fix: use uv's ready-made Python (`uv venv --managed-python`, `uv sync`).
- uv keeps one copy of each package in `~/.cache/uv` and **hardlinks** it into each
  `.venv` → little duplication. Installed Pythons use **disk**, not **RAM**.

---

## 14. `async def` and `await`

- Servers spend most time **waiting** (network, other servers). Example: OpenWeatherMap
  takes ~300 ms to answer.
- Café with one barista: normal `def` = stares at the coffee machine (blocks);
  `async def` = starts the machine, serves the next customer, comes back when it beeps.
- `async def` = function that *may pause*. `await` = the pause point (only inside `async def`).
- **Event loop** = the barista choosing who to serve next. `async def` function = **coroutine**.
- **Never block inside `async def`** (`time.sleep`, slow normal calls) → the whole loop
  freezes, every request waits. Use `await asyncio.sleep()` / async libraries instead.
- FastAPI: `def` route → runs in a helper thread (safe for blocking code like SQLModel);
  `async def` route → runs on the loop (fast, but must not block).
- `lifespan` must be `async def` (FastAPI requires it); blocking `create_db_and_tables()`
  inside is fine because it runs once at start-up.
- This project: `def` for DB routes now; `async def` + `httpx` for OWM in Lesson 3.

## 15. Sessions, `yield` and `Depends` (hard topic!)

### Engine vs session
- **engine** = the connection setup to `display.db`. **One** for the whole app (`db.py:14`).
- **session** = **one short visit** to the database: open → read/write → `commit` → close.
  **One per request.**
- Library picture: engine = the library, `display.db` = the book on the shelf,
  session = a desk + librarian helping **one** visitor, `commit` = writing in the book
  with a pen, close = putting the book back.

```
   THE LIBRARY (engine)
   Desk A: Arduino reads layout = 2  │  Desk B: me, writes layout = 1, commit
              └──── same book (display.db) ────┘
   • 2 desks, 2 librarians → nobody waits in a queue
   • only one pen at a time (SQLite write lock, a few ms)
   • Arduino comes back 15 s later → reads layout = 1
```

One visit (= one request), step by step:
```
  ENGINE     = the library building (only 1, always there)
  display.db = the big book on the shelf
  SESSION    = a reading desk + a librarian helping ONE visitor
  yield      = the librarian hands you the book and WAITS beside you
  commit     = you write in the book with a pen (saved for real)
  close      = the librarian puts the book back on the shelf

   Visitor              Librarian (get_session)          Bookshelf (display.db)
      │                         │                               │
      │── "I need the book" ───▶│                               │
      │                         │── takes book off shelf ──────▶│
      │◀── hands you the book ──│                               │
      │                         │  (yield: waits next to you)   │
      │  reads page 1:          ┊                               │
      │  "layout = 2"           ┊                               │
      │── "I'm done, bye" ─────▶│                               │
      │                         │  (continues after yield)      │
      │                         │── puts book back ────────────▶│
```

### `yield` = pause here, resume later
- `return` → function is **finished forever**.
- `yield` → gives a value and **pauses**. Someone calls `next()` again → it continues on
  the line **right after** `yield`. Local variables stay alive in between.
- A function with `yield` is a **generator**: really an **object that remembers where it
  stopped** (C++: a class with a `state` variable + `next()`, or a C++20 coroutine).
- ⚠️ It is **not a queue**. Videos show `yield` in a loop (gives 0, 1, 2 …). `get_session`
  yields **once**, and **every request makes a brand-new generator**.

```python
def borrow():
    print("1. take the notebook")
    yield "notebook"
    print("3. give the notebook back")

g = borrow()
x = next(g)          # prints 1
print("2. using", x) # prints 2
next(g, None)        # prints 3  ← the "comeback"
```

```
 return:   [run ────────── return] ✗ finished forever, can't continue

 yield:    [run ── yield] ⏸ ............ next() ▶ [continue ── end]
            call 1                                  call 2
            (locals kept alive while paused)
```

Not a queue, two different uses:
```
 yield in a loop (videos):     ONE generator  →  [0] → [1] → [2] → done

 get_session (us):             request 1: NEW generator → open ─ yield ─ close  (thrown away)
                               request 2: NEW generator → open ─ yield ─ close  (thrown away)
                               request 3: NEW generator → open ─ yield ─ close  (thrown away)
```

### `get_session` = constructor before `yield`, destructor after
```python
def get_session():                       # db.py:27
    with Session(engine) as session:     # open        ("constructor")
        yield session                    # pause, hand it to the route
    # ← comeback lands here → `with` ends → session.close()  ("destructor", hidden)
```
- I don't see a `close()` line because **`with` closes it for me** (context manager,
  like C++ **RAII**: destructor runs at `}`). Long version:
  `session = Session(engine)` / `try: yield session` / `finally: session.close()`.
  `finally` = closes even if my route crashed.
- **Why not `return Session(engine)`?** Then there's no "after" → nobody closes it →
  one leaked session every 15 s = **resource leak** (like `malloc` without `free`).

```
 def get_session():
     with Session(engine) as session:   ◀── CALL 1 starts: OPEN
         yield session                  ◀── CALL 1 stops: session goes to the route
                                        ◀── CALL 2 resumes here (right after yield)
     # `with` ends → close()            ◀── CALL 2 ends: CLOSE, function finished


 with return instead of yield (the librarian hands you the book and goes home 🏠):
   poll #1  [open ── read ─────────────────────── never closed ...
   poll #2       [open ── read ────────────────── never closed ...
   poll #3            [open ── read ───────────── never closed ...
                      ⚠ leak: grows every 15 s → runs out of "desks"
```

### Who calls `next()` the second time? FastAPI.
- The generator **doesn't know** when the request is done. It just waits.
- **FastAPI decides**: when the request is over (response sent), it resumes every paused
  dependency of that request.
- That's why I write `Depends(get_session)` **without `()`**: I give FastAPI the function,
  FastAPI makes call 1 and call 2. If I call `get_session()` myself, nobody makes call 2.
- Where in FastAPI's source (0.167.0), if I ever want to look:
  - `fastapi/dependencies/utils.py:660,665` — wraps my generator + pushes it on a cleanup stack
  - `contextlib.py:137` `__enter__` → `next(gen)` = **call 1** (open)
  - `contextlib.py:144` `__exit__` → `next(gen)` = **call 2** (close)
  - `fastapi/routing.py:161` `async with AsyncExitStack() as request_stack:` — when this
    block ends (after the response is sent), the stack runs `__exit__` → call 2.
    `AsyncExitStack` ≈ a `std::vector` of objects whose destructors run at scope end.

```
 routing.py:161   async with AsyncExitStack() as request_stack:     (request starts)
    utils.py:665     enter_async_context(cm)       push get_session on the cleanup stack
       contextlib.py:137  next(gen) ─────────────▶ db.py:31-32  OPEN, yield   (CALL 1)
    main.py:66       read_settings(session) runs
 routing.py:166   await response(...)                                (response sent)
 routing.py:161   block ends → cleanup stack unwinds
       contextlib.py:144  next(gen) ─────────────▶ db.py after 32  CLOSE      (CALL 2)
```

### My idea: one function that opens, calls the route, closes
That works too: it's the **wrapper / callback** pattern
(`with_session(route)`). FastAPI uses `yield` instead because **FastAPI is the boss
that calls the route** (URL matching, validation, JSON). `yield` lets `get_session`
say "I open, you run the route, come back to me and I close" without knowing which
route it serves → same 2 lines for every route, and easy to swap a **test database**
later (step 6).

```
 my way (wrapper):              FastAPI way (yield):

 with_session                   FastAPI (the boss)
   ├─ open                        ├─ get_session: open ──┐ pause
   ├─ route(session)              ├─ route(session)      │
   └─ close                       ├─ send response       │
                                  └─ get_session: close ◀┘ resume
 same result: open → use → close. Only difference: WHO is in charge.
```

The whole request as a sequence diagram:
```
 Browser/Arduino         FastAPI               get_session()          my route          display.db
       │                   │                        │                     │                  │
       │─ GET /api/settings▶                        │                     │                  │
       │                   │── run until yield ────▶│                     │                  │
       │                   │                        │ with Session(engine)│                  │
       │                   │                        │  ── open ───────────┼─────────────────▶│
       │                   │◀── yield session ──────│ (PAUSED)            │                  │
       │                   │── read_settings(session) ───────────────────▶│                  │
       │                   │                        ┊                     │── session.get ──▶│
       │                   │                        ┊                     │◀── row id=1 ─────│
       │                   │◀─────────────────────────────── return row ──│                  │
       │◀─ {"layout":2,…} ─│                        ┊                     │                  │
       │                   │── continue after yield▶│                     │                  │
       │                   │                        │ end of `with`       │                  │
       │                   │                        │  ── close ──────────┼─────────────────▶│
```

### Line by line: what runs on `curl /api/settings`
```
 0  main.py:65  @app.get(...)        FastAPI sees `session: SessionDep` → run get_session first
 1  db.py:31    with Session(...)    OPEN
 2  db.py:32    yield session        PAUSE (get_session waits here)
 3  main.py:66  read_settings(session)
 4  main.py:68  get_or_create_settings(session)
 5  main.py:57    session.get(DisplaySettings, 1)      SELECT
 6  main.py:58    if row is None:                      (only TRUE the very first time)
 7-10 main.py:59-62  create row, add, commit, refresh  INSERT
11  main.py:63    return row
12  (FastAPI)  row → JSON → sent to curl
13  db.py:32    resumes after yield  COMEBACK
14  db.py:31    `with` ends          CLOSE
```
Second call: row exists → skips 7–10.

### Owner vs borrower (C++ picture)
```cpp
void handle_request() {
    auto session = std::make_unique<Session>(engine);  // db.py:31  owner = get_session
    Row row = read_settings(*session);                 // main.py:66-68 borrows Session&
                                                       //   route returns → NOT freed yet
    send_json(row);                                    // response sent
}                                                      // after yield → freed HERE
```
- ⚠️ My first guess was "freed when line 68 returns". **Wrong**: the route only
  **borrows** it. It's freed **after the response is sent**, because FastAPI may still
  need it while turning `row` into JSON.

### Two requests at the same time
- Each gets its **own** session. No queue, no "serve me first then the Arduino".
- If I `commit` while the Arduino reads: it gets either the old or the new layout,
  **never half** (all-or-nothing = **transaction**). Its next poll fixes it.

```
 time ──────────────────────────────────────────────────────────────▶

 Arduino poll #1   [open ── read ── close]
 me in /docs              [open ── read ── write ── commit ── close]
 Arduino poll #2                             [open ── read ── close]

        engine (1 for the whole app) ────────────────────────────────
        display.db file (always there) ──────────────────────────────

 case 1:  Arduino reads ── then I commit  → old layout now, new one on next poll (15 s)
 case 2:  I commit ── then Arduino reads  → new layout right away
```

---

## 16. HTTP methods: POST, PUT, PATCH, DELETE

| Method | Meaning | Who picks the id? | Same request twice = ? |
|---|---|---|---|
| `GET` | read | — | nothing changes ✅ |
| `POST` | **create** a new thing (or "do an action") | **server** | **2 things** ❗ |
| `PUT` | **set the whole thing** at this URL (create **or** replace) | **client** | same result ✅ |
| `PATCH` | **change some fields** of an existing thing | **client** | same result ✅ |
| `DELETE` | remove it | **client** | same result ✅ (2nd time 404, but data state is the same) |

- "Same result if repeated" = **idempotent**. Safe to **retry** after a lost answer on bad WiFi.
- POST vs PUT is **not** "new vs old". It's **who picks the id**:
  `POST /api/devices` (server picks 1, 2, 3 …) vs `PUT /api/places/0` (I know the slot).
- Methods are about **URLs (things)**, not DB tables. `/api/display` reads 2 tables + weather.
- Our API (spec §5):
```
 PATCH  /api/settings       change layout/rotate/poll (the row always exists → never POST)
 PUT    /api/places/{0|1}   create or replace a slot
 DELETE /api/places/{0|1}   remove a slot
 POST   /api/devices        new device key, server picks the id   (Lesson 5)
```
- **Can I code anything inside?** Yes, FastAPI doesn't check. But the **outside world
  believes the label**: browsers prefetch GET, caches store GET, crawlers follow GET links,
  libraries retry PUT/PATCH/DELETE, browsers never auto-repeat POST.
  A GET that deletes → a crawler wipes the data (really happened ~2005, Google Web Accelerator).
- C++ picture: like `const` on a method. `const_cast` compiles, but everyone who trusted it
  gets bugs. **Pick the method that tells the truth.**

---

## 17. PATCH: partial update + input schemas

```
 JSON body ──▶ SettingsUpdate ──▶ only sent fields ──▶ DisplaySettings row ──▶ commit
               (422 if bad)       (exclude_unset)       (sqlmodel_update)
```
- **Input schema** (`SettingsUpdate`, `PlaceIn`) ≠ **table** (`DisplaySettings`, `Place`).
  Why separate: the client must not send `id`, and the table has no limits (`layout 99`).
  Name: **request schema / input DTO**.
- PATCH model: every field **optional, default `None`**.
- `model_dump(exclude_unset=True)` → only fields that were **in the JSON**.
  `{"layout":1}` → `{"layout":1}`, rotate/poll untouched.
- 🐛 I found: `{"layout": null}` **was sent** → `exclude_unset` keeps it → DB column is
  `NOT NULL` → **500**. Fix: `exclude_none=True` too (ignore nulls).
  Other option: reject null with 422 in the schema. (Ignore vs reject = design choice.)
- PUT model (`PlaceIn`): **all fields required** → no `exclude_unset` needed (replace all).
- `position` is **not** in `PlaceIn`: it's in the URL. Both places → they could disagree.

### `PlaceIn` fields
| Field | Example | For whom | Limits |
|---|---|---|---|
| `label` | `"amsterdam"` → stored `"AMSTERDAM"` | the **OLED** (becomes `city`) | 1–16 chars (fits 128 px) |
| `query` | `"amsterdam"` | **me**: what I searched | ≥ 1 char |
| `lat` | `52.37` | **weather lookup** | −90..90 (south pole … north pole) |
| `lon` | `4.89` / `-74.01` | **weather lookup** | −180..180 (negative = west of London) |
| `country` | `"NL"` | **me**: tell "Paris FR" from "Paris US" | exactly 2 (ISO 3166 alpha-2) |

- **lat/lon** = exact spot on Earth. Names are ambiguous (Paris FR vs Paris, Texas), so we
  store coordinates once and always ask weather by coordinates.
- Want `HOME` on screen with Amsterdam weather? Change only `label`.

---

## 18. DB patterns I used

### Seeding (row that must always exist)
- `create_all()` makes **tables**, not **rows**. Fresh DB → settings row missing.
- First version: **get-or-create** on every request (`if row is None: create`). Works, but
  checks 1000s of times for something missing only once.
- Better: **seed** once at start-up in `create_db_and_tables()`. Then `get_settings()` is
  just `session.get(DisplaySettings, 1)`.
- 🐛 I hit: `session.refresh(DisplaySettings(id=1))` → **"not persistent within this Session"**.
  Each `DisplaySettings(...)` is a **new object**; the session only knows the one I `add`ed.
  Didn't show on my machine because my DB already had the row → **always test on a fresh DB**.

### Finding rows
- `session.get(Model, 1)` → only by **primary key** (`id`).
- Any other column → `select`:
```python
from sqlmodel import select
row = session.exec(select(PlaceRow).where(PlaceRow.position == position)).first()  # or None
rows = session.exec(select(PlaceRow).order_by(PlaceRow.position)).all()            # list
```
- `PlaceRow.position == position` doesn't compare now → SQLModel turns it into SQL
  (**operator overloading**, like `operator==` in C++).
- `session.query(...).filter(...)` = **old SQLAlchemy 1.x style** → `DeprecationWarning`
  ("works today, may be removed later"). Use `session.exec(select(...))`.
- "`select` not defined" = I forgot `from sqlmodel import select`, not that it doesn't exist.

### Upsert (PUT)
```python
row = <find by position>
if row is None: row = PlaceRow(position=position, **data)   # ** = unpack dict into kwargs
else:           row.sqlmodel_update(data)
add → commit → refresh → return
```
Same PUT twice → same `id` (found the row the 2nd time → update, not insert).

### "Max 2 places" for free
`Path(ge=0, le=1)` + `position` **UNIQUE** → there can never be a 3rd row. No counting.
**Make illegal states unrepresentable.**

### Status codes from my own code
| Code | When | Example |
|---|---|---|
| **204** No Content | success, nothing to send back | DELETE worked |
| **404** Not Found | **nothing at this URL** (no route **or** no data) | DELETE empty slot |
| **409** Conflict | input is fine, but **clashes with current data** | delete the last place |
| **422** | input itself is wrong, whatever the data | `/places/5`, `layout 5` |
| **503** Service Unavailable | URL right, server **not ready** | `/api/display` with 0 places |
- Check **404 before 409**: "does it exist?" before "is it allowed?". Else wrong reason
  (DELETE empty slot 1 when only slot 0 exists would say "last place").
- `raise HTTPException(status_code=..., detail="...")` → `{"detail": "..."}`.

---

## 19. Two `Place` classes on purpose (DB shape ≠ wire shape)

```
 models.Place (PlaceRow) = how WE store     schemas.Place = what the ARDUINO gets
 id, position, label ─────── map ─────────▶ city  ← label
 query, lat, lon, country                   tz, temp, hi, lo, hum, icon, status ← weather
```
- `get_display()` is the **translation layer**: settings row + place rows + weather → contract v1.
- I can change DB columns freely; as long as the mapping builds the same `schemas.Place`,
  **contract v1** is safe. (Search: **DTO mapping**, separate persistence model from API model.)
- `from app.models import Place as PlaceRow` → avoids the name clash.
- `fake_weather()` is one function on purpose: Lesson 3 swaps only that function.
- Ordering: `.order_by(PlaceRow.position)` → slot 0 always first.

---

## 20. Tests with a temporary database

### Swagger vs pytest
| Swagger `/docs` | pytest |
|---|---|
| **manual**: I click, my eyes check | **automated**: `assert` checks |
| real `data/display.db` | throw-away RAM DB |
| to **explore** | to **protect** (**regression tests**) |

### Why tests need their own DB
Before step 6: tests used my **real** DB → passed only because it had places.
`DATABASE_URL=sqlite:///./data/empty.db uv run pytest` → failed (`no such table`, because
plain `TestClient(app)` skips `lifespan` → no tables). A good test gives the **same result
every time, on any machine**.

### The swap: `dependency_overrides`
```
 normal:  route ─ SessionDep ─▶ get_session      ─▶ data/display.db
 tests:   route ─ SessionDep ─▶ override         ─▶ RAM DB (empty, seeded)
                                ▲ app.dependency_overrides[get_session] = ...
```
My routes don't change at all → the payoff of **dependency injection**.
`app.dependency_overrides.clear()` after the test, or the swap leaks into other tests.

### In-memory SQLite
`create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)`
- `sqlite://` with no file = **RAM only**, gone after the test.
- `StaticPool` = always the **same connection**; an in-memory DB exists only inside one
  connection, a 2nd one would see a different empty DB.

### Fixtures (`tests/conftest.py`) = `yield` again!
```python
@pytest.fixture
def client(session):        # asks for another fixture by name
    ...setup...
    yield TestClient(app)   # the test runs here
    ...cleanup...           # pytest makes "call 2" after the test
```
- `conftest.py` is loaded automatically; every test file can use its fixtures.
- A test asks for a fixture by **parameter name**: `def test_x(client):` (like `SessionDep`).
- Each test gets a **fresh** DB → **test isolation**: tests can't affect each other, any order.
```
 test_patch_layout      → [new RAM db: layout 2] → PATCH 1 → layout 1 → thrown away
 test_patch_bad_layout  → [new RAM db: layout 2] → PATCH 5 → 422     → still 2 ✅
```

### Writing a test: Arrange, Act, Assert
```python
def test_delete_last_place_409(client):
    client.put("/api/places/0", json=AMS)     # Arrange
    r = client.delete("/api/places/0")        # Act
    assert r.status_code == 409               # Assert
```
- A failing `assert` **stops the test there**; lines after it never run.
- **Guard assertion**: check `status_code == 200` first, so a 503 gives a clear message
  instead of a confusing "keys differ".
- Make a test **fail once on purpose** (`== 2` instead of `== 1`) → proves it tests something.

### Reading pytest output (bottom up)
```
 ① last line            1 failed, 9 passed          ← score
 ② FAILED line          tests/test_x.py::test_name  ← which test
 ③ lines starting "E"   assert 503 == 200           ← what went wrong
```
Shorter: `uv run pytest -q --tb=line`.

### Is changing a test allowed?
| Situation | OK? |
|---|---|
| App broke → change `== 200` to `== 503` to make it green | ❌ cheating, hides a bug |
| Test's **setup** was wrong/missing → fix Arrange, checks unchanged | ✅ (contract test, step 6) |
| Spec changed → update checks **and** say why | ✅ on purpose |

---

## 21. My server calls another server (httpx, geocoding)

- My server is now also a **client**: `/api/places/search` → my FastAPI → OpenWeatherMap geocoding.
- `httpx` = "curl inside Python". `httpx.AsyncClient` is the async version.
- Send params as a **dict** (`params={...}`), not by gluing the URL myself → httpx escapes
  spaces etc. ("ho chi minh" works).
- Why geocode at all: "Paris" = France *and* Texas. Admin picks one once → we store lat/lon →
  weather is looked up by coordinates.
- Return only the fields I need (`name, country, lat, lon`) → **don't leak upstream data**;
  my API decides its own shape.
- Always set a **timeout** (`timeout=5`): otherwise a slow upstream can hang my request.

## 22. `await` is not an interrupt

- **Interrupt (Arduino ISR)** = *preemptive*: hardware stops `loop()` anywhere, any time.
- **`await`** = *cooperative*: the function **chooses** to pause, only at `await`, so the
  event loop can run other requests while waiting for the network.
- Closest Arduino idea: the **no-`delay()` pattern** (`if (millis() - start < X) return;`).
  `time.sleep()` / blocking calls inside `async def` = `delay()` → freezes *everything*.
- `await` only works inside `async def` (otherwise SyntaxError), because only `async def`
  functions are compiled so they can pause and resume with their local variables kept.
- Calling an async function does **not** run it: `geocode(q)` returns a **coroutine** object.
  `await geocode(q)` runs it and gives the result.

## 23. Does one bad request crash the whole server? No.

- Starlette's `ServerErrorMiddleware` catches any unhandled exception **per request** →
  logs the traceback → that one client gets **500** → the server keeps running.
- What *can* take a server down, and the protection:

| Danger | Example | Protection |
|---|---|---|
| Blocking the event loop | `time.sleep(10)` in `async def` | `await` + async libraries |
| Waiting forever | upstream never answers | timeouts |
| Too much input | huge body, 1M-char `q` | validation (Pydantic, `Query(max_length=...)`) → 422 |
| Too many requests | 10 000 req/s | rate limiting, reverse proxy (**DoS**) |
| Process dies | out of memory, reboot | restart policy (Docker `restart: unless-stopped`) |

- Idea: **defense in depth** — several layers, each catching what the others miss.

## 24. Two kinds of upstream failure + which status code

- **Nobody answered** (DNS fail, network down, timeout) → httpx **raises** an exception
  (`ConnectError`, `TimeoutException`, all children of `httpx.HTTPError`) → `try/except`.
- **They answered "no"** (wrong key 401, rate limit 429) → httpx does **not** raise; it's a
  normal response → check `r.status_code` (or call `r.raise_for_status()` inside the `try`,
  which raises `HTTPStatusError`, also a child of `httpx.HTTPError`). **I need both checks.**
  Without the status check: wrong key → OWM returns a dict `{"cod":401,...}` → my list
  comprehension crashes → 500.
- Status codes = **whose fault**:

| Code | Meaning | Example in search |
|---|---|---|
| 422 | **client** sent bad input | `?q=` empty (`min_length=1`), checked before my code runs |
| 502 | **upstream** (server behind me) failed — "Bad Gateway" | OWM down or answers an error |
| 500 | **my code** has a bug / unhandled exception | `item["name"]` on a dict |

- In a good API, a 500 = "a bug I forgot to handle".
- **Don't pass OWM's code through.** A status code describes client ↔ *my* server. OWM 401 =
  *my* key is bad, not the user's login; OWM 404 = *my* config is wrong. All → **502**.
  This is **abstraction / not leaking implementation details** (I could swap weather providers
  and clients wouldn't notice).
- Put the detail in the **server log** for me: `print(f"OWM error: {r.status_code}")`.
  Never log `r.url` — it contains `appid=KEY`.
- Optional finer codes: 504 Gateway Timeout, 503 Service Unavailable (rate-limited).
- Reading a traceback: **bottom line** = the real error; scroll up to the first line in
  **my** file = where my code was; the middle (httpx/anyio/starlette) can usually be skipped.

## 25. Swagger, validation and who can see my API

- `/docs` is JavaScript **in my browser**. It reads `/openapi.json` and checks rules itself
  (red box, **no request sent**, no status code). `curl` sends anything → the server answers 422.
- **Client-side validation** = convenience only. **Server-side validation** = real protection.
  Rule: **never trust the client.** The Arduino calls `/api/display` directly, so protection
  must live on the server.
- Who can open `/docs` = whoever can reach the port:
  `fastapi dev` (127.0.0.1) → only my PC; `--host 0.0.0.0` → everyone on my WiFi;
  port-forwarded → the internet (don't).
- `/docs` gives attackers a free endpoint list (**reconnaissance**) — hiding it
  (`FastAPI(docs_url=None, redoc_url=None, openapi_url=None)`) slows them a bit, but it's
  **security through obscurity**. Hiding the door ≠ locking it. The real lock = auth on every
  endpoint (Lesson 4 JWT, Lesson 5 device keys).

## 26. How the Arduino knows the time and date (`utc` + `tz`)

- The payload has **two** time numbers:
  - `utc` (top level) = **Unix time**: seconds since 1970-01-01 00:00 UTC. Same number
    everywhere on Earth at the same moment. Server: `int(time.time())`.
  - `tz` (per city) = **UTC offset** in seconds. Hanoi UTC+7 → `25200`.
- Firmware: `local = utc + tz` → `lib/core/clock/LocalTime` does the calendar maths
  (days since 1970 → year/month/day, hh:mm:ss). No internet needed for that part.
- Between polls `DeviceClock` keeps ticking with `millis()`, anchored to the last `utc`.
- **DST**: OWM's `timezone` already includes daylight saving (Amsterdam 3600 winter,
  7200 summer). Fresh `tz` every poll → the clock switches by itself. That's why the
  **server** owns time zones, not the firmware.
- Words: a **UTC offset** (+7 h) ≠ a **time zone** (`Asia/Ho_Chi_Minh`, the *rules* that
  produce offsets).

## 27. Icons: OWM code → firmware bitmap

- OWM `icon` = **2 digits (weather type) + `d`/`n` (day/night)**, e.g. `04d`, `01n`.
- The server **passes `icon` through unchanged**; the firmware maps it
  (`lib/core/weather/Weather.cpp:5-20`):

| code | means | firmware icon |
|---|---|---|
| `01d` / `01n` | clear | Sun / Moon |
| `02` | few clouds | PartlyCloudy |
| `03`, `04` | clouds | Cloud |
| `09`, `10` | rain | Rain (Drizzle if status is `DRIZZLE`) |
| `11` | thunderstorm | Storm |
| `13` | snow | Snow |
| `50` | mist/fog | Fog |

- Bitmaps come from `tools/gen_icons.py` → `src/display/IconData.h`.
- OWM has **no "sunny"**: `main` is `Clear` day *and* night. Only the icon's `d`/`n`
  tells them apart → that's why `map_status(main, icon)` needs the icon.
- The firmware checks exact words (`"DRIZZLE"` picks the drizzle icon for `09`) →
  the contract is about **values** too, not just field names.

## 28. Test structure: `conftest.py`, unit vs API tests

- **`conftest.py`** = "**conf**iguration for **test**s". pytest finds it by itself.
  Fixtures in `tests/conftest.py` are usable in every test file under `tests/` **without
  importing** — pytest matches them by **name** (`def test_x(client):`).
  One `conftest.py` per folder possible; deeper ones add to / override higher ones.
  - `conftest.py` = shared **setup** (fake DB, test client, clear the cache)
  - `test_*.py` = the actual **checks**
- Watch out: pytest also collects `*_test.py` (that's how `debug_test.py` ran by accident).
- Two ways to organise files:

| Style | Example | Good when |
|---|---|---|
| Mirror the source | `weather.py` ↔ `test_weather.py` | many small modules / libraries |
| **By feature** (mine) | `test_settings.py`, `test_places.py` | web APIs: one feature crosses schemas + models + routes |

- Two **kinds** of test:

| Kind | Calls | Example |
|---|---|---|
| **Unit** | one function directly, no client/DB | `map_status("Clear","01n") == "CLEAR"` |
| **Integration / API** | an endpoint via `client` (route + DB + mocked OWM) | `GET /api/display` → 200, right temp |

- **Test pyramid**: many fast unit tests, fewer API tests, very few end-to-end (= look at the OLED).
- My layout — one file per feature, **unit tests first, then API tests** inside each:

```
tests/
  conftest.py         shared fixtures: session, client, clear_weather_cache
  test_contract.py    contract v1 shape (the hard rule)
  test_settings.py    GET/PATCH /api/settings
  test_places.py      PUT/DELETE places (later: search)
  test_weather.py     unit: map_status, to_contract
                      API:  /api/display with mocked OWM (mapping, cache hit, down → 503, stale)
  (Lesson 4: test_auth.py, Lesson 5: test_devices.py)
```

- Where does a new test go? Ask: **which feature breaks if this test fails?** → that file.

## 29. respx: faking OpenWeatherMap in tests

- **What:** a library that sits inside **httpx** and answers requests **before they leave my
  computer**. `respx.get(WEATHER_URL).mock(return_value=httpx.Response(200, json=...))`
  → my code gets that fake answer. `side_effect=httpx.ConnectError(...)` → fake "network down".
- **Why:**
  - Tests must never hit the real OWM (internet down, quota, weather changes → **flaky** tests).
  - I can **choose** the answer: fixed numbers, OWM down, OWM 500 — things real OWM can't do on demand.
  - Only the network is fake; `fetch_weather`, `to_contract`, the cache run for real.
  - Any request I didn't mock **fails the test** → "no network in tests" is enforced.
  - `route.call_count` → I can check how many times OWM was called (cache hit = 1).
- Usage: `@respx.mock` on the test. Proof it works: `OWM_API_KEY=wrongkey uv run pytest -q` stays green.
- Words: **mock**, **test double** (same idea as `dependency_overrides` for the DB).

## 30. Entry points and `if __name__ == "__main__"`

- **Two kinds of file:**
  - **Toolbox file** (`models.py`, `schemas.py`, `db.py`, `security.py`, `weather.py`): only
    **describes** things (classes, functions). Other files import it. Started alone, it does
    nothing (`uv run python -m app.models` prints nothing). → no `if` needed.
  - **Startup file / entry point** (`cli.py`): has a **job** to do, and I start it myself
    with `python`. → ends with:
    ```python
    if __name__ == "__main__":
        main()
    ```
- **`__name__`:** Python gives the file I **start** the name `"__main__"` (whatever the file is
  called). An **imported** file gets its real dotted name: `app/hello.py` → `"app.hello"`.
  So the `if` means "do the job only when started, not when imported" — a test can do
  `from app.cli import create_admin` without the CLI starting and waiting for input.
- **`main()`** is just a normal name by convention: the "reception desk" that reads the command
  line (`create-admin`) and calls the right function. Easy to add more commands later.
- **Why `main.py` has no `if`:** `fastapi dev app/main.py` starts the **fastapi tool**, which
  *imports* `app.main` (`__name__ == "app.main"`), finds `app = FastAPI(...)` and runs uvicorn.
  The start code lives inside the tool. The file name `main.py` is not special.
- **Dotted names:** `python -m app.cli` / `import app.hello` / `from app.db import engine`
  — folder `app` + file `cli` → `app.cli`. `import hello` fails (`ModuleNotFoundError`) if the
  file is in `app/`.
- **Two programs, one database:**
  ```
  server: fastapi dev app/main.py      CLI: python -m app.cli create-admin
     (runs until Ctrl+C)                  (asks, saves, exits)
            └──── both use models.py, db.py, security.py ────┘
                     and the same data/display.db
  ```
  - Each running program is a **process** with its **own memory**. They share only the DB file.
    (Weather `_cache` lives only in the server process; a restart erases it. Users in the DB stay.)
  - **Process isolation:** if the CLI crashes, the server keeps running (and the other way round).
  - A crash mid-save can't leave "half a user": `commit()` is **all or nothing** (a transaction).
  - `fastapi dev` actually shows 2 processes: a file watcher (auto-reload) + the real server.
- **`create_db_and_tables()`:** call it **once per program start**, before the first DB use
  (server: `lifespan`, tests: `conftest.py`, CLI: start of `create_admin()`). It is
  **idempotent** — only creates what's missing, same file. ⚠️ It never adds new **columns** to an
  existing table → in dev, delete `data/display.db`; real projects use **migrations** (Alembic).
- Words: **entry point**, **`__name__ == "__main__"`**, **process**, **process isolation**,
  **transaction / atomic / ACID**, **idempotent**, **migrations / Alembic**.

## 31. Admin login: hashing, JWT, OAuth2, and the CLI

### Passwords: hash, don't encrypt
- **Encryption** can be reversed with a key. **Hashing** is one-way: nobody can get the
  password back, not even me. Login check = hash what was typed, compare with the stored hash.
- **Salt:** random value mixed in per password → same password gives a different hash every
  time → pre-computed lists (**rainbow tables**) are useless. The salt is stored inside the
  hash string: `$argon2id$v=19$m=65536,t=3,p=4$<salt>$<hash>`. `pwdlib` handles it.
- **Argon2** is slow on purpose (~60 ms): fine for one login, terrible for a billion guesses.
- Stolen `password` column → thief logs in at once (and tries it on my email). Stolen hashes →
  thief must guess, slowly.

### The CLI (`create-admin`)
- No signup endpoint: anyone on the WiFi could make themselves admin.
- First admin can't come from the API (nobody to log in yet) → CLI on the server machine.
  Only someone with access to the machine (or Docker container) can use it.
- It's also my **recovery path** ("**break-glass**" tool): deleted the admin or locked out →
  make a new one.
- Rule: never let someone **who isn't already an admin** create an admin through the API.
  A later "add user" endpoint is OK if it's protected by login.
- **Fail fast:** check the username *before* asking for passwords.
- The friendly "already exists" check isn't the real protection: two CLIs at once could both
  see "free" (**check-then-act race**). The real guard is `unique=True` in the database.
- `sys.exit(1)`: 0 = success, anything else = error. Scripts read it (`cmd1 && cmd2`).

### JWT tokens
- HTTP has no memory → log in once, get a **token**, send it with each request (festival wristband).
- `header.payload.signature`. Payload `{"sub": "kien", "exp": 1797612753}`.
  Signature made with `JWT_SECRET` → change one letter of the payload and it's rejected.
- **Signed ≠ secret:** the payload is only base64, anyone can read it (jwt.io). No passwords in it.
- `JWT_SECRET` = master key (anyone with it can make tokens) → 64 random hex chars, in `.env`.
- `exp` limits damage from a stolen token. Shorter = safer, but I must **log in** more often
  (big apps: short token + **refresh token**).
- Same payload in the same second → identical token. JWT is **deterministic** (no salt);
  that's fine, it only has to be impossible to fake.
- PyJWT checks `exp` only **if it exists** → `options={"require": ["exp", "sub"]}`.
  Not exploitable today, but catches future mistakes (**defense in depth / hardening**).
  Bug vs vulnerability vs weakness.
- Found it with a test → kept it as a **regression test** in `tests/test_security.py`.
  **TDD:** red test first (proves the problem), then fix → green.

### The login route `POST /api/auth/token`
- **OAuth2 password flow** = standard shape, so `/docs` "Authorize" understands it:
  request is a **form** (`username=..&password=..`, `OAuth2PasswordRequestForm`),
  response is `{"access_token": "eyJ...", "token_type": "bearer"}`.
- **401 Unauthorized** = "I don't know who you are" + header `WWW-Authenticate: Bearer`.
- Wrong user and wrong password → the **same** error, otherwise attackers learn which
  usernames exist (**username enumeration**).
- `if user is None or not verify_password(...)`: `or` stops early → never touches
  `user.password_hash` when user is None.
- **But the time still leaks it** (measured): existing user 62.6 ms (Argon2 runs),
  unknown user 2.7 ms (no Argon2). = **timing attack / side channel**.
  Fix: when the user doesn't exist, still run `verify_password` against a `DUMMY_HASH`
  (made once when `security.py` loads) → both take ~60 ms.
- Words: **hash vs encryption**, **salt**, **rainbow table**, **Argon2**, **JWT**,
  **bearer token**, **refresh token**, **OAuth2 password flow**, **username enumeration**,
  **timing attack**, **side channel**, **break-glass**, **check-then-act race**, **TDD**,
  **regression test**.

### Reading a JWT ≠ trusting it (and why `/api/me` exists)
- Nothing here is **encrypted**. A JWT is **signed**: the payload is base64, anyone can read it.
- Two different things people call "decode":
  | | Who can do it | What it tells you |
  |---|---|---|
  | **Read** the payload | anyone (page, jwt.io) | "this token *says* it's kien" |
  | **Verify** the signature | only the server (has `JWT_SECRET`) | "this token is **real**, unchanged, not expired" |
- Banknote: anyone can read "100", only the bank can tell if it's fake. A fake token also *says* `"sub": "kien"`.
- So the client treats the token as **opaque** (a sealed envelope it carries but doesn't open).
- **Who does what:**
  - `POST /api/auth/token`: password in → **token out** (the only route that gives tokens).
  - `GET /api/me`: token in → **verified** "you are kien" out. Admin page (Lesson 6) calls it on load:
    200 → print the name + show settings; 401 → show the login form.
  - Other protected routes: token in → do their job.
- Any protected route also "checks" the token, but `PATCH` would **change data** just to test a login
  (checks should use **safe methods**, `GET`), and none of them say **who** you are.
  **One route, one job.** Pattern name: **whoami / current-user endpoint** (GitHub `GET /user`).
- Debugging: something gives 401? Call `/api/me`. Also 401 → the token is the problem.
  200 → the token is fine, look at the other route.
- `/api/me` returns only `username` + `created_at`, never `password_hash`: leaked hashes can be
  attacked **offline** (no login limit). Return an **allowlist** of fields, not the whole row.
- A correctly signed, unexpired token can still belong to nobody (user deleted after login).
  JWTs are **stateless** (server keeps no list, can't cancel one) → `get_current_user` checks the
  user still exists.

### Bearer token vs cookie
- **Cookie:** lives in the browser's cookie jar, sent **automatically** with every request to that site.
- **Bearer token** (ours): lives wherever the page's JavaScript puts it (memory / `localStorage`),
  sent **only** when code adds `Authorization: Bearer eyJ...`.
- The server never "loads" a login: HTTP has no memory, it only sees what each request carries.
- Proof: `/docs` → Authorize → `/api/me` 200 → refresh page (F5) → 401. Swagger kept the token
  only in page memory.
- Cookies have their own problem: **CSRF** (browser sends them even when another site triggers
  the request). Bearer tokens avoid it.

### Protecting routes
- `user: CurrentUser` when the route needs to know **who**; `dependencies=[Depends(get_current_user)]`
  when it only needs "must be logged in" (no unused parameter).
- Not protected with JWT: `/health` (Docker), `/api/auth/token` (login itself), `/api/display`
  (Arduino can't log in → device key in Lesson 5).

## 32. Device keys (Lesson 5)

### API key, stored as SHA-256
- The Arduino can't do a login flow, so it sends one long random key in a header: `X-Device-Key`.
- Key = `secrets.token_urlsafe(24)` (192 random bits). Shown **once** on `POST /api/devices`; the DB keeps only `sha256(key)`.
- SHA-256 (fast) is OK here, Argon2 (slow) is for passwords: a random 192-bit key can't be guessed, a human password can.
- Same key → same SHA-256 → we can search `WHERE key_hash == ...`. Argon2 has a random salt, so it can't be searched.
- Lost key? The server can't show it again (it only has the hash). Make a new device, revoke the old one.

### Revoke (soft delete), not delete
- `DELETE /api/devices/{id}` sets `revoked = True` and keeps the row.
- Why: (1) tell a **revoked** key apart from an **unknown** key, (2) history, (3) undo.

### ⚠️ Security notes / known weak spots
- **Plain HTTP on the LAN:** the key travels in clear text. Anyone sniffing the home WiFi can copy it.
  OK for home use; never port-forward this server to the internet (spec §7).
- **Stolen device or copied key:** the attacker keeps working until you revoke it.
  → `require_device` logs a `warning` when a **revoked** key is used (log the device *name*, never the key).
  A revoked key showing up = someone is using a key you took away on purpose.
- Same 401 `"Invalid device key"` for missing / unknown / revoked, so an attacker can't tell which case they hit.

### Schema changes: `create_all()` never alters a table
- `create_all()` only creates **missing** tables. Adding a field to a model later does NOT add the column.
- Happened here: `fastapi dev` reloaded while `Device` was half-written → table without `revoked`.
  Fixed once by hand: `ALTER TABLE device ADD COLUMN revoked BOOLEAN NOT NULL DEFAULT 0;`
  (`DEFAULT` is required because existing rows need a value for a `NOT NULL` column.)
- The real tool is **migrations** (Alembic). Maybe in Lesson 7.

## 33. Docker basics (Lesson 7)

### Image vs container
- **Image** = a frozen package: small Linux + Python 3.12 + my dependencies + `app/`.
- **Container** = one running copy of an image. CasaOS runs containers, so the server
  has to become an image first.

### Dockerfile = layers + cache
Every line (`FROM`, `COPY`, `RUN`) makes one **layer**. Docker caches layers and, on
rebuild, reuses them until the first line whose input changed. So the order matters:
```
COPY pyproject.toml uv.lock ./   ← changes rarely
RUN uv sync ...                  ← slow (~30 s), cached while the lock file is the same
COPY app/ ./app/                 ← changes often, fast
```
Editing `main.py` only re-runs the last step. Copying everything at once would
re-install all dependencies on every code change.

### Secrets never go into the image
Anyone with the image can open it and read its files. `.env` is given to the container
when it **starts** (`docker run --env-file .env`, or `env_file:` in compose).
`.dockerignore` = `.gitignore` for `COPY`: keeps `.env`, `.venv`, `data/`, `tests/` out.

### `0.0.0.0` vs `127.0.0.1` inside a container
`127.0.0.1` inside a container = only that container, so the Arduino can't reach it.
`fastapi run` listens on `0.0.0.0` (all network cards) by default; `fastapi dev` uses
`127.0.0.1` → wrong for Docker. `-p 8000:8000` = laptop port → container port (we use 8000, spec §10).

### Where the Dockerfile lives: the build context
`docker build .` sends the `.` folder (the **build context**) to Docker. `COPY` can only
see files inside it.

Dockerfile in `weather-time-backend/` ✅ (spec §3):
```
weather_time_app/
├── firmware_arduino/          ✗ Docker never sees this
├── tools/                     ✗
├── docs/                      ✗
└── weather-time-backend/  ◄── docker build .   ("." = build context)
    ├── Dockerfile
    ├── .dockerignore
    ├── pyproject.toml   ──┐
    ├── uv.lock          ──┤── only these reach Docker
    ├── app/             ──┘   → COPY app/ ./app/ works ✓
    ├── tests/ .venv/ .env data/   ✗ removed by .dockerignore
```

Dockerfile in the project root ❌:
```
weather_time_app/      ◄── docker build .   (whole project = context)
├── firmware_arduino/.pio/  (big!)  ─┐
├── tools/ docs/                    ─┤── all sent to Docker
└── weather-time-backend/.venv/ ... ─┘
→ COPY app/ ./app/ fails: no app/ in the root
→ long paths everywhere: COPY weather-time-backend/app ...
```

Rule: **one Dockerfile per deployable thing, next to its code.** Later, with a
`frontend/`, each part gets its own Dockerfile and one root `docker-compose.yml`
starts both:
```
weather_time_app/
├── docker-compose.yml        ◄── starts both containers
├── weather-time-backend/Dockerfile
└── frontend/Dockerfile
```

### Cache in practice (my experiment)
Changed a comment in `app/main.py` and rebuilt:
```
COPY uv              CACHED
WORKDIR /app         CACHED
COPY pyproject+lock  CACHED   ← setup files didn't change
RUN uv sync          CACHED   ← 77 MB NOT reinstalled
COPY app/            RUN AGAIN ← main.py is inside app/
```
Docker checksums the files of each `COPY`. One changed byte → that layer **and every layer
after it** rebuild. Change `pyproject.toml` instead → `COPY pyproject`, `uv sync` and
`COPY app/` all run again.

### Where the image lives
Not in my project folder. `docker build` sends the build context to the **Docker engine**
(`dockerd`), which stores layers in `/var/lib/docker/overlay2/` (root-only). I use it by
**name** (`-t weather-time-backend`):
```bash
docker images weather-time-backend    # list
docker history weather-time-backend   # layers + sizes
```
My image: 250 MB total = ~120 MB Python base + 52 MB uv + 77 MB deps + **117 kB my code**.
The CasaOS box has its own engine and storage → it needs its own copy of the image.

### Old images pile up (dangling images)
```
build #1 → image A ◄── tag "latest"
build #2 → image B ◄── tag moves here;  A becomes <none>:<none>  (dangling = trash)
```
Docker never deletes on its own. Clean up:
```bash
docker system df          # how much space Docker uses
docker image prune        # delete only <none> images (safe)
docker rmi <name>         # delete one image
docker builder prune      # delete build cache
docker system prune       # all of it + stopped containers
```
An image used by a container can't be removed until that container is gone.
An image is a **build artifact** (like `.pio/`): deleting it never deletes my code.

### Live reload in Docker (possible, but not needed here)
A **bind mount** shows a laptop folder inside the container, so edits are seen live:
```bash
docker run --rm -p 8000:8000 --env-file .env -v "$PWD/app:/app/app" weather-time-backend \
  uv run --no-sync fastapi dev app/main.py --host 0.0.0.0 --port 8000
```
Words after the image name **replace `CMD`**. `--host 0.0.0.0` needed (dev defaults to
127.0.0.1). Compose version: `docker compose watch`.
For this project: develop with `uv run fastapi dev`, use Docker to **package and ship**.
Docker-for-dev pays off when the app needs a DB server, Redis, system libraries.

### Going inside a container
```bash
docker run --rm --name wt -p 8000:8000 --env-file .env weather-time-backend
docker exec -it wt bash                      # shell in the RUNNING container; exit = server keeps running
docker run --rm -it weather-time-backend bash  # NEW container, bash replaces CMD (no server)
```
⚠ `env` inside shows `OWM_API_KEY` / `JWT_SECRET` — don't share that output.

### No `.env` file inside, but it still works
`--env-file .env` is read **on the laptop at start time** and turned into **environment
variables** (in RAM, not a file). `Settings()` in `config.py` reads:
1. real env vars (win) → 2. `.env` file if it exists (missing = skipped, no error) → 3. defaults.
Laptop dev uses route 2, Docker uses route 1. Same code.
`config.py` = code (in the image); `.env` = values (outside the image).
**12-Factor, factor III: store config in the environment** → same image everywhere,
only the env changes; no rebuild to change a key.

### Fail fast (tested: image run WITHOUT `--env-file`)
```
/health          200   ← says "healthy"!
/api/display     401   (empty new DB: no devices)
/api/auth/token  401   (no admin; with one, empty JWT_SECRET → 500)
```
Missing secrets fall back to `""` defaults, so the server looks healthy but can't work.
Better: a field **without a default** is required → server refuses to start with
"Field required". (On the cleanup list; first decide how tests get values without `.env`.)

### Compose + volumes (Lesson 7 step 2)
- **Containers are disposable**: files written inside vanish when the container is removed.
- **Volume** = a folder outside the container mounted at a path inside:
```
host: weather-time-backend/data/  ◄═══ volume ═══►  container: /app/data/
        display.db ← really lives HERE                  (window onto host folder)
```
  New container, same `display.db`: admin, devices, cities survive updates.
- **`docker-compose.yml`** = my `docker run` command written down (**infrastructure as
  code**). CasaOS imports this file.
- **`restart: unless-stopped`** → comes back after crash/reboot.
- **`healthcheck`** → Docker calls `/health` regularly → `healthy` / `unhealthy`.
  `python:3.12-slim` has no `curl` → use `python -c "import urllib.request; ..."`.
```bash
docker compose up -d --build   # build + start in background
docker compose ps              # status (healthy?)
docker compose logs -f         # follow log
docker compose down            # stop + delete container (volume data stays)
```

### Least privilege: run the container as a non-root user
Before, the server ran as **root** in the container. If a bug in a route ever let an attacker run
code (RCE), they'd *be* root. Two lines in the Dockerfile, **after** `COPY app/`, before `CMD`:
```dockerfile
RUN useradd --create-home --uid 1000 app   # a normal user, uid 1000
USER app                                   # everything after (incl. CMD) runs as app
```
Files copied before `USER` belong to root → `app` can read the code but not change it.

Tested, same actions as each user:

| Inside the container | as `app` | as `root` |
|---|---|---|
| change code (`/app/app/main.py`) | ✗ | ✓ |
| read `/etc/shadow` | ✗ | ✓ |
| install tools (`/usr/bin`) | ✗ | ✓ |
| write the database (`/app/data`) | ✓ | ✓ |
| new file in `data/` → owner on the host | 1000 = me | 0 = root (I'd need sudo to edit it) |

- Root in a container is **not** host root (fenced off by **Linux namespaces**), but one step closer:
  a container-escape bug needs root inside. Non-root = one more fence (**defense in depth**).
- Linux compares **numbers, not names**: `kien` on the host and `app` in the container are both
  uid 1000, so `app` can write my `data/` folder.
- ⚠ **Volume ownership trap:** a non-root user can only write a folder it owns. Tested with a
  root-owned `data/` → container crashed: `sqlite3.OperationalError: unable to open database file`.
  On a fresh clone Docker creates the missing `data/` **as root** → fix before redeploying:
  ```bash
  ls -ln data                    # -n = numbers; 0 = root
  sudo chown -R 1000:1000 data
  ```
- **Lock the DB on the host** so other host users can't copy password/key hashes:
  ```bash
  chmod 700 data              # only the owner can enter the folder
  chmod 600 data/display.db   # only the owner can read/write the file
  ```

### Three kinds of "user" (don't mix them up)
```
HOST         Linux user "kien" (uid 1000)   → password / SSH login
CONTAINER    Linux user "app"  (uid 1000)   → no password, only via docker exec; runs uvicorn
MY APP       admin "kien" (row in display.db) → web login (Argon2 + JWT)
```

### Shell in the container: as app or as root
`app` has no password: you don't log in, you **enter** with `exec` (default = the image's `USER`).
```bash
# from weather-time-backend/ (uses the SERVICE name from docker-compose.yaml)
docker compose exec backend bash            # shell as app   (prompt app@...:/app$)
docker compose exec -u root backend bash    # shell as root  (prompt root@...:/app#)

# from anywhere (uses the CONTAINER name; find it with docker ps)
docker exec -it weather-time-backend-backend-1 bash
docker exec -it -u root weather-time-backend-backend-1 bash
```
- `-u root` needs no password: whoever controls Docker on the host is already all-powerful
  (**docker group = root**). Non-root protects against code *inside* the server, not against me.
- Use `app` for looking around and `create-admin` (keeps `display.db` owned by uid 1000);
  `-u root` only for a moment (e.g. `apt install sqlite3`).
- Anything changed inside the container (even as root) is gone after `up --build` / `down`;
  real changes belong in the Dockerfile.
- Container name = `<project>-<service>-<n>`: project = folder name (`weather-time-backend`),
  service = `backend` (yaml), `1` = first copy.

| | `docker exec -it <name> bash` | `docker compose exec backend bash` |
|---|---|---|
| refers to | container name / ID | service name |
| works from | any folder | folder with `docker-compose.yaml` |
| `-it` | must type it | default |
| containers not started by compose | ✓ | ✗ |

Shortcuts (`~/.bashrc`): `alias wtsh='docker compose exec backend bash'`,
`alias wtroot='docker compose exec -u root backend bash'`.

## 34. Nginx reverse proxy (Lesson 7 step 3)
- CasaOS runs **Nginx** in front of my container. It listens on port 80 (HTTP) and forwards requests to my container on port 8000.
- **Reverse proxy** = Nginx is the public face of my server. It can:
  - **TLS terminate**: handle HTTPS, so my container only sees HTTP (no certs inside).
  - **Rate limit**: block too many requests (DoS protection).
- **Keep-alive**: Nginx keeps the TCP connection open for a while, so multiple requests can reuse it. My container sees only one connection, not one per request.
- **TCP TIME_WAIT**: after a connection closes, the OS keeps it in TIME_WAIT for a while (to catch late packets). If Nginx opens a new connection for every request, the container can run out of sockets (can't open new connections) → 502 Bad Gateway.
- **Dead code**: Nginx config has a `location /api/` block that was never used (I moved `/api/display` to `/display`). It can be removed. 

This is design for **defense in depth**: only /api, /health are exposed to the internet. /docs are hold inside the container, not exposed. Keep the attack surface small.
Every random endpoint are leading into login and JWT verification. If an attacker finds a bug in the frontend, they can't reach the backend without a valid token.
```txt
                        CasaOS server (Docker)
                ┌───────────────────────────────────────────┐
                │                                           │
                │   frontend container                      │
 ┌─────────┐    │   ┌──────────────────┐                    │
 │ Browser │────┼──►│      Nginx       │                    │
 └─────────┘    │   │                  │                    │
          :8000 │   │  /          ──► React files           │
                │   │                  │                    │
                │   │  /api/...   ─┐   │   backend container│
                │   │  /health    ─┤   │   ┌──────────────┐ │
                │   └──────────────┼───┘   │   FastAPI    │ │
                │                  └──────►│    :8000     │ │
                │                          │      │       │ │
 ┌─────────┐    │                          │      ▼       │ │
 │   ESP   │────┼─────────────────────────►│    SQLite    │ │
 └─────────┘    │                    :8000 └──────────────┘ │
                └───────────────────────────────────────────┘
```


## 35. Words to search later

- **ASGI**, **routing**, **request validation**
- **Pydantic**, **schema**, **lax mode** vs strict mode
- **response_model**, **ResponseValidationError**
- **inheritance** ("is-a")
- **keep-alive**, **TCP TIME_WAIT**
- **dead code**
- **loopback**, **bind address**, **0.0.0.0 wildcard**, **connection refused**
- **contract test**
- **Twelve-Factor App**, **environment variables**, **module-level singleton**
- **.dockerignore**, **build context**, **rotating a secret**
- **persistence**, **single source of truth**, **stateless app**, **persistent volume**, **CI/CD**
- **ORM**, **transaction**, **registry pattern**, **import side effects**
- **application lifecycle**, **startup/shutdown hooks**, **context manager**
- **asynchronous I/O**, **event loop**, **coroutine**, **blocking call**
- **generator**, **`yield`**, **coroutine**, **context manager**, **RAII**, **resource leak**
- **session-per-request**, **dependency injection**, **FastAPI dependencies with yield**,
  **AsyncExitStack**, **get-or-create**
- **idempotent**, **REST**, **safe methods**, **HTTP 204 / 404 / 409 / 503**
- **partial update**, **request schema / DTO**, **exclude_unset**, **seeding**, **upsert**
- **operator overloading**, **DeprecationWarning**, **make illegal states unrepresentable**
- **pytest fixture**, **conftest.py**, **dependency_overrides**, **in-memory SQLite / StaticPool**
- **test isolation**, **Arrange-Act-Assert**, **guard assertion**, **regression test**
- **httpx**, **geocoding**, **query string / URL encoding**, **timeout**
- **preemptive vs cooperative multitasking**, **event loop**, **coroutine**
- **ServerErrorMiddleware**, **DoS**, **rate limiting**, **defense in depth**
- **HTTP 502 Bad Gateway / 504 Gateway Timeout**, **raise_for_status**, **exception hierarchy**,
  **leaky abstraction**, **reading a traceback**
- **client-side vs server-side validation**, **never trust the client**, **reconnaissance**,
  **security through obscurity**, **bind address**
- **Unix time / epoch**, **UTC offset vs time zone**, **DST**, **IANA tz database**
- **conftest.py**, **pytest fixture discovery**, **unit vs integration test**, **test pyramid**, **mock / test double**, **respx**, **test isolation**
- **entry point**, **process isolation**, **transaction / ACID**, **migrations / Alembic**, **hash vs encryption**, **salt**, **rainbow table**, **Argon2**
- **JWT**, **bearer token**, **refresh token**, **OAuth2 password flow**, **username enumeration**, **timing attack / side channel**, **break-glass**, **check-then-act race**, **defense in depth**
- **signed vs encrypted**, **opaque token**, **whoami endpoint**, **stateless**, **allowlist**, **offline attack**, **session cookie**, **CSRF**, **safe methods**
- **API key**, **soft delete**, **audit trail**, **feature flag**, **backward-compatible rollout**, **schema migration**, **make illegal states unrepresentable**
- **Docker image vs container**, **Dockerfile layers / layer caching**, **build context**, **.dockerignore**, **bind address 0.0.0.0**, **port mapping**, **monorepo with multiple Dockerfiles**
- **dangling image**, **docker system prune**, **bind mount vs volume**, **docker exec**, **12-Factor config**, **fail fast / validate config at startup**, **infrastructure as code**, **restart policy**, **healthcheck**, **ephemeral container**
- **least privilege**, **non-root container / USER**, **uid/gid**, **Linux namespaces**, **container escape**, **docker group = root**, **chown / chmod 700 600**
