# Tools

PC-side helpers for developing the weather clock firmware. Run every command here from the **repo root**.

| Tool | What it's for |
|---|---|
| `fake_server.py` | Stand-in for the CasaOS app: serves the JSON the Arduino polls |
| `preview/` | Renders the real firmware screens to PNG on your PC, no board needed |
| `gen_icons.py` | Generates the weather icon bitmaps (`firmware_arduino/src/display/IconData.h`) |

They need Python 3 and only use its standard library. `preview/` also needs `gcc`/`g++`.

---

## fake_server.py: test the Arduino without the CasaOS app

Serves `GET /api/display` with contract-v1 JSON (the format is in `docs/superpowers/specs/2026-12-09-firmware-design.md`). The `utc` field is always the PC's current time. Any other path returns 404.

```bash
python3 tools/fake_server.py                        # layout 1, two places, port 8080
python3 tools/fake_server.py --layout 2 --places 2  # side-by-side layout
python3 tools/fake_server.py --layout 2 --places 1  # firmware should fall back to layout 1
python3 tools/fake_server.py --city1 "VERY LONG CITY NAME" --temp1 -12   # overflow / small-font test
python3 tools/fake_server.py --port 9000
```

| Option | Default | Meaning |
|---|---|---|
| `--port` | `8080` | Port to listen on (all interfaces, so the Arduino can reach it) |
| `--layout` | `1` | `1` = one place full screen, `2` = two places side by side |
| `--places` | `2` | How many places to send (`1` or `2`) |
| `--city1` | `AMSTERDAM` | Name of the first place (sent as-is, so the firmware truncates long names) |
| `--temp1` | `7` | Temperature of the first place (°C) |

The places it sends:
- **Place 1:** `--city1`, UTC+1, `--temp1` °C, CLOUDY
- **Place 2:** NEW YORK, UTC−5, −2 °C, SUNNY

It also sends `rotate` 8 s and `poll` 15 s. To change anything else, edit `build_payload()`.

Every request from the Arduino is logged, so you can see it polling:

```
192.168.178.50 - - [09/Dec/2026 17:06:08] "GET /api/display HTTP/1.0" 200 -
```

Check it from the PC or another device:

```bash
curl -s http://localhost:8080/api/display | python3 -m json.tool
```

To change the layout or places, stop the server (Ctrl+C) and start it again with new options. The Arduino picks up the change on its next poll (≤ 15 s).

> The Arduino needs your PC's **LAN IP** in `firmware_arduino/include/secrets.h` (`SERVER_HOST`), not `localhost`. If it can't connect, check that your firewall allows the port.

---

## preview/: see the screens without the board

```bash
(cd firmware_arduino && pio run)   # once: downloads the U8g2 library the preview uses
tools/preview/run.sh
```

It writes PNGs (4× scale, OLED-like colours) to `tools/preview/out/`:

| File | Shows |
|---|---|
| `layout1.png` | One place, full screen |
| `layout1_cold_long.png` | Long city, −12 °C (details line shortens to fit) |
| `layout1_stale.png` | NO DATA screen (no successful poll for 30 min) |
| `layout2.png` | Two places side by side |
| `layout2_cold_long.png` | Small temperature font for −12, drizzle icon |
| `layout2_storm_stale.png` | NO DATA in layout 2 |
| `splash.png` | Startup screen |
| `icons24.png`, `icons16.png` | Every weather icon at both sizes |

How it works: `run.sh` builds U8g2's C core once into `preview/build/`. It then compiles the real `firmware_arduino/src/display/*.cpp` and the `lib/core` classes against a small stand-in for the Arduino `U8G2` class (`preview/shim/U8g2lib.h`), draws into a memory buffer and saves the pixels. So what you see is what the firmware draws, minus the real panel.

- **New scenes:** to add a screen (another city, temperature, stale state), add a `shot(...)` line in `preview/preview.cpp`.
- **New U8G2 methods:** if the layouts start using a U8G2 method the shim doesn't have, the build fails with "no member named …". Add a one-line wrapper for it in `preview/shim/U8g2lib.h`.
- **Rebuilding U8g2:** delete `preview/build/` to force a clean rebuild, e.g. after a U8g2 update.

`preview/build/` and `preview/out/` are git-ignored.

---

## gen_icons.py: weather icons

The 10 weather icons (sun, moon, partly cloudy, cloud, drizzle, rain, storm, snow, fog, unknown "?") are drawn from simple shapes (circles, lines, polygons) in a 24×24 design space. The script then renders each at 16×16 (layout 2) and 24×24 (layout 1).

```bash
python3 tools/gen_icons.py --preview   # print every icon as ASCII art in the terminal
python3 tools/gen_icons.py             # write firmware_arduino/src/display/IconData.h
```

To change an icon:

1. Edit its branch in `draw()` in `gen_icons.py`.
2. Run `--preview` until it looks right at both sizes. 16×16 is the tricky one.
3. Run the script to regenerate `IconData.h`.
4. Run `tools/preview/run.sh` and check `icons16.png` / `icons24.png` and the layouts.
5. Rebuild the firmware.

Don't edit `IconData.h` by hand; it gets overwritten. The icon order in `NAMES` must match `enum class IconId` in `firmware_arduino/lib/core/weather/Weather.h`.
