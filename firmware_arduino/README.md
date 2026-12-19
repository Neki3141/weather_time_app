# Weather clock firmware (Arduino Uno WiFi Rev2 + SSD1315 OLED)

The Arduino asks the server (the CasaOS app, or the fake server in `tools/`) for time and weather every few seconds and shows it on a 0.96" 128×64 OLED. The server also picks the layout: one place full screen, or two places side by side. See `Pixel design.md` for both screens.

## What you need

- Arduino **Uno WiFi Rev2**
- 0.96" OLED **SSD1315** module, 7-pin SPI (pins `GND VCC D0 D1 RES DC CS`)
- 7 jumper wires, USB cable
- A **2.4 GHz** WiFi network (the board's WiFi chip can't use 5 GHz)
- A PC with [PlatformIO](https://platformio.org/install/cli) (`pio`) and Python 3

## 1. Connect the OLED

Unplug USB before wiring.

| OLED pin | Arduino pin | What it is |
|---|---|---|
| GND | GND | ground |
| VCC | 5V | power. If your module says **3.3V only**, use the 3.3V pin instead |
| D0 | D13 | SPI clock (SCK) |
| D1 | D11 | SPI data (MOSI) |
| RES | D8 | reset |
| DC | D9 | data / command |
| CS | D10 | chip select |

```
 OLED module            Arduino Uno WiFi Rev2
 ┌───────────┐
 │ GND ──────┼──────── GND
 │ VCC ──────┼──────── 5V   (3.3V if module is 3.3V-only)
 │ D0  ──────┼──────── D13
 │ D1  ──────┼──────── D11
 │ RES ──────┼──────── D8
 │ DC  ──────┼──────── D9
 │ CS  ──────┼──────── D10
 └───────────┘
```

The OLED uses software SPI on these normal header pins, so it doesn't share the bus with the on-board WiFi chip. To use other pins, change them in `include/config.h`.

## 2. Set WiFi and server address

```bash
cd firmware_arduino
cp include/secrets.example.h include/secrets.h
```

Edit `include/secrets.h`:

```c
#define WIFI_SSID "your-wifi-name"
#define WIFI_PASS "your-wifi-password"
#define SERVER_HOST "192.168.1.10"  // IP of the PC running the fake server, or the CasaOS box
#define SERVER_PORT 8080
```

`secrets.h` is git-ignored, so your password never gets committed. Check with `git status` that it isn't listed.

To find your PC's IP on Linux, run `ip -4 addr` and look for the `wlan0`/`eth0` address, e.g. `192.168.178.187`.

## 3. Run the tests on your PC (no board needed)

From `firmware_arduino/`:

```bash
pio test -e native                    # all host tests
pio test -e native -f test_contract   # one suite: test_local_time, test_contract or test_view
```

Expected: `42 test cases: 42 succeeded`.

These cover the logic: date/time zones, reading the server JSON (bad or missing data keeps the last good data), the clock across `millis()` wrap, retry backoff, NO DATA after 30 min, icon mapping and temperature text.

Build for the board (checks it compiles and fits):

```bash
pio run
```

Expected: `SUCCESS`, RAM around 26 %, Flash around 88 %. If Flash goes over 100 %, the build fails.

### See the screens without the board

From the repo root:

```bash
tools/preview/run.sh
```

This compiles the real layout code on your PC and writes PNG screenshots to `tools/preview/out/`: both layouts, a long city name with -12°, the NO DATA screen, the splash screen and all icons. Run `pio run` once before this, because it uses the U8g2 library that PlatformIO downloads.

## 4. Flash the board and test with the fake server

**Terminal 1** (repo root): start the fake server.

```bash
python3 tools/fake_server.py --layout 1 --places 2
```

It listens on port 8080 and prints a line every time the Arduino asks for data (every 15 s).

**Terminal 2** (`firmware_arduino/`): flash and watch the serial log.

```bash
pio run -t upload
pio device monitor        # 9600 baud, Ctrl+C to quit
```

If the board isn't found, check `pio device list`. On Linux, add yourself to the `dialout` group (`sudo usermod -aG dialout $USER`, then log out and in again).

### Manual checklist before pushing

Tick these off on the real hardware:

- [ ] **Startup:** the screen shows `WIFI...`, then `SERVER...`, then the clock. The serial log prints `OK layout=1 places=2` and the cities.
- [ ] **Layout 1** (`--layout 1 --places 2`): one place full screen, switching city every 8 s. The colon is steady, the screen is dim, and nothing is cut off at the edges.
- [ ] **Layout 2** (`--layout 2 --places 2`): two columns: white-on-black time (no white bar), a separator line, then the icon with temperature and status stacked beside it. Each column shows its own date.
- [ ] **Fallback** (`--layout 2 --places 1`): shows layout 1.
- [ ] **Long / cold values** (`--city1 "VERY LONG CITY NAME" --temp1 -12`): the city is cut to 10 characters, and in layout 2 the temperature uses the small font.
- [ ] **Layout change:** stop the server (Ctrl+C), start it with another `--layout`. The screen changes within about 15 s.
- [ ] **Server stopped:** stop the fake server. The clock keeps running and the serial log shows `poll failed`. Start it again and the next poll succeeds.
- [ ] **Server PC unreachable** (turn off its WiFi, not just the script): each failed poll can freeze the screen for about 10 s. After 2 failures it waits 2 min between tries, then 5 min. Note how long the freezes are.
- [ ] **NO DATA:** leave the server off for 30 min. The weather area shows `?` and `NO DATA`, and the clock still runs.
- [ ] **WiFi lost:** turn the router/hotspot off and on. The board reconnects on its own (it retries every 30 s).

When the CasaOS app exists, point `SERVER_HOST`/`SERVER_PORT` at it and repeat the first three checks.

## Troubleshooting

| Problem | Things to check |
|---|---|
| Screen stays black | Wiring (especially VCC/GND and CS/DC/RES), 3.3V vs 5V module, and the pin numbers in `include/config.h`. |
| Stuck on `WIFI...` | SSID/password in `secrets.h`, network must be 2.4 GHz. The serial log shows `WiFi connecting to ...`. |
| Stuck on `SERVER...` | `SERVER_HOST` is the PC's LAN IP (not `localhost`). Fake server running? PC firewall allows port 8080? Test from another device: `curl http://<ip>:8080/api/display`. |
| `HTTP bad status` in log | Wrong port, or another program answering on it. |
| Time is off by hours | The server sends each place's UTC offset (`tz`). The fake server uses fixed offsets (Amsterdam +1 h, New York −5 h). |

## Code layout

```
src/main.cpp                 creates WeatherClockApp
src/app/WeatherClockApp      polls, keeps the clock, redraws once a second
src/net/ServerClient         WiFi + HTTP
src/display/                 Renderer, Layout (base), OnePlaceLayout, TwoPlaceLayout, Icons
lib/core/                    logic tested on the PC:
  clock/                       LocalTime, DeviceClock
  contract/                    DisplayData, Place (server JSON)
  schedule/                    PollPolicy, BurnIn
  weather/                     Weather (icons, temperature text)
include/config.h             pins and timeouts
include/secrets.h            your WiFi + server (not committed)
test/                        host unit tests
```

The JSON the server must send is described in `docs/superpowers/specs/2026-12-09-firmware-design.md` (contract v1).
