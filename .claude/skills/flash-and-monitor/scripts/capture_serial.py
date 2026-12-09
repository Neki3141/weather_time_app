#!/usr/bin/env python3
"""Capture the board's serial output for a fixed time, then exit.

Replaces `pio device monitor` for agents: that command needs a real terminal
and never exits on its own. Run with PlatformIO's Python (it ships pyserial):

    ~/.platformio/penv/bin/python capture_serial.py [--seconds 45] [--until REGEX]

Port: --port, else the first /dev/ttyACM* or /dev/ttyUSB*.
Baud: --baud, else monitor_speed from firmware_arduino/platformio.ini, else 9600.
Exit code: 0 = captured (or --until matched), 2 = no port / port busy, 3 = --until never matched.
"""
import argparse
import glob
import os
import re
import sys
import time

import serial

HERE = os.path.dirname(os.path.abspath(__file__))
INI = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "firmware_arduino", "platformio.ini"))


def default_baud():
    try:
        with open(INI) as f:
            m = re.search(r"^\s*monitor_speed\s*=\s*(\d+)", f.read(), re.M)
            if m:
                return int(m.group(1))
    except OSError:
        pass
    return 9600


def find_port():
    ports = sorted(glob.glob("/dev/ttyACM*")) + sorted(glob.glob("/dev/ttyUSB*"))
    return ports[0] if ports else None


def open_port(port, baud, wait_s):
    # Right after an upload the board re-enumerates; retry for a few seconds.
    deadline = time.time() + wait_s
    last = None
    while time.time() < deadline:
        p = port or find_port()
        if p:
            try:
                return serial.Serial(p, baud, timeout=0.2), p
            except serial.SerialException as e:
                last = e
        time.sleep(0.3)
    print(f"[capture] could not open serial port ({port or 'auto'}): {last or 'no /dev/ttyACM* or /dev/ttyUSB* found'}")
    print("[capture] is the board plugged in, or is another monitor holding the port?")
    sys.exit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--baud", type=int, default=default_baud())
    ap.add_argument("--seconds", type=float, default=45)
    ap.add_argument("--until", help="stop early once a line matches this regex")
    args = ap.parse_args()

    ser, port = open_port(args.port, args.baud, wait_s=8)
    print(f"[capture] {port} @ {args.baud} for up to {args.seconds:.0f}s", flush=True)
    until = re.compile(args.until) if args.until else None
    start = time.time()
    buf = b""
    matched = False
    while time.time() - start < args.seconds:
        try:
            buf += ser.read(256)
        except serial.SerialException as e:
            print(f"[capture] port error: {e}")
            break
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            text = line.decode("utf-8", "replace").rstrip("\r")
            print(f"[{time.time() - start:6.1f}s] {text}", flush=True)
            if until and until.search(text):
                matched = True
                break
        if matched:
            break
    if buf:
        print(f"[{time.time() - start:6.1f}s] {buf.decode('utf-8', 'replace')}  (no newline)")
    ser.close()
    print(f"[capture] done after {time.time() - start:.1f}s" + (" (matched --until)" if matched else ""))
    if until and not matched:
        sys.exit(3)


if __name__ == "__main__":
    main()
