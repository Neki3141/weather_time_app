# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Status

The project is still a scaffold. `backend/` and `frontend/` are empty, and `firmware_arduino/` holds an unmodified PlatformIO template with no source files in `src/` yet. Update this file once real code and tooling are added.

## Layout

- `firmware_arduino/` is a PlatformIO project for the **Arduino Uno WiFi Rev2** (`env:uno_wifi_rev2`, platform `atmelmegaavr`, framework `arduino`).
  - `src/` holds the firmware sources, with the entry point in `main.cpp` (`setup()`/`loop()`).
  - `include/` holds project headers and `lib/` holds private libraries (one directory per library).
  - `test/` holds PlatformIO Unit Testing suites (one `test_*` directory per suite).
- `backend/` and `frontend/` are placeholders. Their language and framework haven't been chosen yet.

## Firmware commands

Run these from `firmware_arduino/`:

```bash
pio run                          # build
pio run -t upload                # build and flash the board
pio device monitor               # serial monitor
pio test                         # run all test suites (on the board)
pio test -f test_<name>          # run a single test suite
pio run -t clean
```

Library dependencies go in `lib_deps` under `[env:uno_wifi_rev2]` in `platformio.ini`.
