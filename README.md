<div align="center">

# 🌦️ Weather Clock

**A desk clock that shows the time and live weather for one or two cities on a 0.96" OLED screen.**

![Arduino](https://img.shields.io/badge/Arduino-Uno_WiFi_Rev2-00878F?logo=arduino&logoColor=white)
![PlatformIO](https://img.shields.io/badge/PlatformIO-C%2B%2B-F5822A?logo=platformio&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-database-003B57?logo=sqlite&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-7-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-web_server-009639?logo=nginx&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

</div>

An Arduino draws the screen. A small server picks the cities and the layout and fetches the
weather. A web app lets you change everything from a phone or laptop.

## 🧭 How it works

```mermaid
flowchart LR
    browser["📱 Phone / laptop"]
    clock["📟 Arduino + OLED"]

    subgraph docker["Docker (CasaOS or your computer)"]
        nginx["Nginx :8000<br/>serves the React app"]
        api["FastAPI backend"]
        db[("SQLite")]
    end

    owm["☁️ OpenWeatherMap"]

    browser -->|web app + JWT| nginx
    clock -->|"GET /api/display<br/>X-Device-Key"| nginx
    nginx -->|"/api, /health, /docs"| api
    api --> db
    api -->|cached 10 min| owm
```

## 🧩 The four parts

| Folder | What it is | Stack | Read more |
|---|---|---|---|
| [`firmware_arduino/`](firmware_arduino/) | Asks the server every few seconds and draws one of two layouts | C++, PlatformIO, U8g2 | [README](firmware_arduino/README.md) |
| [`weather-time-backend/`](weather-time-backend/) | Stores settings and places, fetches weather, serves the Arduino, handles login and device keys | Python 3.12, FastAPI, SQLModel, httpx, uv | [README](weather-time-backend/README.md) |
| [`weather-time-frontend/`](weather-time-frontend/) | Admin web app: log in, choose layout and cities, preview the clock screen | React 19, TypeScript, Vite, CSS Modules, Vitest | [README](weather-time-frontend/README.md) · [NOTES](weather-time-frontend/NOTES.md) |
| [`tools/`](tools/) | Fake server, screen preview renderer, icon generator | Python, C++ | [README](tools/README.md) |

## 🖥️ Screen layouts

```
 Layout 1: one place                      Layout 2: two places
┌────────────────────────────────┐       ┌───────────────┬───────────────┐
│ AMSTERDAM           SUN 20 DEC │       │ AMSTERDAM     │ HANOI         │
│────────────────────────────────│       │ SUN 20 DEC    │ MON 21 DEC    │
│ 21:17                     ☁    │       │    21:17      │    03:17      │
│                          +7°C  │       │ ───────────── │ ───────────── │
│────────────────────────────────│       │ ☁ +7°         │ ☾ 14°         │
│ CLOUDY       H 8° L 7° HUM 97% │       │   CLOUDY      │   CLEAR       │
└────────────────────────────────┘       └───────────────┴───────────────┘
```

The top 16 rows are yellow and the rest blue on the two-colour module. With two places on
layout 1, the clock switches between them every `rotate` seconds.

## 👤 Create the admin account

> [!IMPORTANT]
> **Run this once**, before you start developing or deploy to a server. It creates your login
> for the web app. Your computer and your server have separate databases, so do it once on each.

First create the `.env` file and set `OWM_API_KEY` and `JWT_SECRET`:

```bash
cp weather-time-backend/.env.example weather-time-backend/.env
```

Then create the account with [uv](https://docs.astral.sh/uv/). You don't need to start Docker:

```bash
cd weather-time-backend
uv run python -m app.cli create-admin
cd ..
```

The account is saved in `weather-time-backend/data/`, which both Docker and development use.
On a CasaOS server, follow the order in [Deploy on CasaOS](#-deploy-on-casaos).

## 🚀 Quick start with Docker

You need Docker with Compose, a free [OpenWeatherMap](https://openweathermap.org/) API key and
an [admin account](#-create-the-admin-account).

```bash
docker compose up -d --build
```

| Address | What you get |
|---|---|
| http://localhost:8000 | Web app |
| http://localhost:8000/health | Health check |

Stop it with `docker compose down`. The database stays in `weather-time-backend/data/`.

Guide for getting OpenWeatherMap API key youtube tutorial: [https://www.youtube.com/watch?v=MdIfZJ08g2I&](https://www.youtube.com/watch?v=MdIfZJ08g2I) 

## 🛠️ Development

For auto-reload, run both apps without Docker. Stop the Docker stack first, because it uses
port 8000. You need Python 3.12 with [uv](https://docs.astral.sh/uv/) and Node 20.19+ (or 22.12+).

**Backend** (terminal 1)

```bash
cd weather-time-backend
uv sync
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
**Note:** http://localhost:8000/docs shows the OpenAPI docs and lets you try the endpoints. (Only works with the backend running, not the Docker stack)

**Web app** (terminal 2)

```bash
cd weather-time-frontend
npm install
npm run dev                             # http://localhost:5173
```

No backend yet? `python3 tools/fake_server.py` serves fake weather to the Arduino on port 8000.

## 📟 Set up the clock

You need an Arduino Uno WiFi Rev2, an SSD1315 OLED and [PlatformIO](https://platformio.org/).

1. Wire the OLED (table in the [firmware README](firmware_arduino/README.md)).
2. Create a device key (backend README, "Connect the Arduino").
3. Copy `firmware_arduino/include/secrets.example.h` to `secrets.h`. Fill in your WiFi
   (2.4 GHz only), the server's LAN IP, port 8000 and the device key.
4. Flash it:

```bash
cd firmware_arduino
pio run -t upload && pio device monitor
```

## ✅ Tests

```bash
cd weather-time-backend  && uv run pytest -q                              # API, contract v1, auth, weather (OWM mocked)
cd weather-time-frontend && npm run lint && npm test && npm run build     # API layer, routing, services, screen logic
cd firmware_arduino      && pio test -e native                            # time, contract parsing, polling (on the PC)
```

The **contract v1** test in the backend guards the JSON the Arduino depends on. Keep it green.

## 🏠 Deploy on CasaOS

In the CasaOS terminal:

**1. Download the project**

```bash
sudo git clone https://github.com/Neki3141/weather_time_app.git /DATA/AppData/weather-time
sudo chown -R $USER /DATA/AppData/weather-time       # so you can work without sudo
cd /DATA/AppData/weather-time
```

**2. Add your secrets**

```bash
cp weather-time-backend/.env.example weather-time-backend/.env
nano weather-time-backend/.env                       # set OWM_API_KEY and JWT_SECRET
```

**3. Install uv** (first time only)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
```

**4. Create the admin account** (first time only, before starting Docker)

```bash
cd weather-time-backend
uv run python -m app.cli create-admin
cd ..
sudo chown -R 1000:1000 weather-time-backend/data    # lets the container write the database
```

**5. Start the app**

```bash
sudo docker compose up -d --build
```

Open `http://<casaos-ip>:8000` and point the Arduino at the same IP and port.

To update: `git pull && sudo docker compose up -d --build`

## 📊 Status

| Part | State |
|---|---|
| Firmware: both layouts, polling, offline handling | ✅ Done, running on the desk |
| Backend: contract v1, real weather, settings and places, JWT login, device keys | ✅ Done, deployed on CasaOS |
| Web app: login, dashboard, places search, display preview | ✅ Done |
| Web app in Docker, served by Nginx | ✅ Done, CasaOS update pending |
| Device keys page in the web app | 💡 Idea: today keys are managed via `/docs` or curl |

## 📚 Docs

- [Firmware design and device↔server contract v1](docs/superpowers/specs/2026-12-09-firmware-design.md)
- [Server design](docs/superpowers/specs/2026-12-11-server-design.md)
- [Frontend design](docs/superpowers/specs/2026-12-20-frontend-design.md)
- [Pixel layouts](firmware_arduino/Pixel%20design.md)
- Learning notes: [backend](docs/learning/) and [frontend](weather-time-frontend/NOTES.md)

## 🔐 Secrets

`OWM_API_KEY`, `JWT_SECRET`, WiFi passwords and device keys live in
`weather-time-backend/.env` and `firmware_arduino/include/secrets.h`. Both files are
git-ignored. **Never commit them.**