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

## 11. Words to search later

- **ASGI**, **routing**, **request validation**
- **Pydantic**, **schema**, **lax mode** vs strict mode
- **response_model**, **ResponseValidationError**
- **inheritance** ("is-a")
- **keep-alive**, **TCP TIME_WAIT**
- **dead code**
- **loopback**, **bind address**, **0.0.0.0 wildcard**, **connection refused**
- **contract test** (next: Lesson 1 step 4)
