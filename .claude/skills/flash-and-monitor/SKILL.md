---
name: flash-and-monitor
description: Flash the weather-clock firmware to the real Arduino Uno WiFi Rev2 and capture its serial log, by sending a Haiku subagent to run `pio run -t upload` plus a time-limited serial capture and report the raw output back. Use this whenever a firmware change needs checking on the actual board, including WiFi/HTTP/server-connection debugging, "flash it", "upload and see what it prints", "check the serial monitor", verifying a fix on hardware, or any time you'd otherwise ask the user to run `pio run -t upload && pio device monitor` and paste the output.
---

# Flash and monitor (via Haiku)

The user has given standing permission to flash the board and read its serial port whenever a test on real hardware is needed. You don't need to ask first. Flashing replaces whatever firmware is on the board, so flash only code you intend to test.

The run is delegated to a Haiku subagent. It's cheap and fast, and it keeps long upload logs out of your context. You, the main agent, keep the thinking: Haiku runs the commands and reports what happened, and you interpret it.

## Before dispatching

1. Make sure `firmware_arduino/include/secrets.h` exists. If it's missing, copy it from `secrets.example.h` and ask the user to fill it in; don't make up credentials.
2. Run `pio run` yourself first (in `firmware_arduino/`). Compile errors are yours to fix, and there's no point sending Haiku to upload a broken build.
3. Choose how long to capture and what marks success:
   - Boot/WiFi only: about 45 s (the WiFi join can take up to 15 s, and retries come 30 s apart).
   - Up to the first server poll: about 60 s, with `--until "OK layout="` so the capture stops as soon as data arrives.
   - Longer behaviour (backoff, the 30-min NO DATA state): ask the user before capturing for minutes.

## Dispatch

Call the Agent tool with `model: "haiku"` and `subagent_type: "general-purpose"`, using this prompt (fill in the brackets):

```
Flash the Arduino firmware and capture its serial output. Do not edit any files.

1. cd /home/kien/kien/weather_time_app/firmware_arduino && pio run -t upload 2>&1 | tail -25
   If the upload fails, stop and report the error lines verbatim.
2. Immediately run:
   ~/.platformio/penv/bin/python /home/kien/kien/weather_time_app/.claude/skills/flash-and-monitor/scripts/capture_serial.py --seconds [N] [--until "REGEX"]
   (Use a Bash timeout above [N] seconds, e.g. [N+30]000 ms.)

Report back in exactly this shape:
UPLOAD: ok | failed (+ the error lines)
CAPTURE: exit code and the "[capture] done" line
SERIAL LOG:
<every serial line verbatim, including timestamps; do not summarize or drop lines>
NOTES: anything odd you saw (port busy, no port found, garbled text suggesting wrong baud). No diagnosis of the firmware.
```

The verbatim log is the point. A summary like "WiFi failed" loses the status codes and timing that the diagnosis depends on.

## Interpreting

- The capture's exit code 2 means no port or a busy port. Usually the board is unplugged, or the user has `pio device monitor` open in another terminal. Ask them to close it; don't retry in a loop.
- Exit code 3 means the `--until` pattern never appeared. That's a finding, not a tool failure.
- Garbled characters usually mean the baud rate doesn't match. The script reads `monitor_speed` from `platformio.ini`, which must match `Serial.begin()` in `WeatherClockApp.cpp`.
- The first line or two can be lost while the USB port comes back after the upload. `begin()` waits 1 s before printing, which normally covers this.
- If the test needs the server, check that `tools/fake_server.py` (or the CasaOS app) is running on the `SERVER_HOST`/`SERVER_PORT` from `secrets.h`. You can start the fake server in the background yourself.

Tell the user what the log shows, quoting the key lines, then carry on debugging.
