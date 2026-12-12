#!/usr/bin/env python3
"""Fake CasaOS display server for firmware development.

Serves GET /api/display with contract-v1 JSON (see
docs/superpowers/specs/2026-12-09-firmware-design.md).

    python3 tools/fake_server.py --layout 2 --places 2
    python3 tools/fake_server.py --city1 "VERY LONG CITY NAME" --temp1 -12
"""
import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def build_payload(args):
    places = [
        {"city": args.city1, "tz": 3600, "temp": args.temp1, "hi": 9, "lo": 3,
         "hum": 82, "icon": "04d", "status": "CLOUDY"},
        {"city": "NEW YORK", "tz": -18000, "temp": -2, "hi": 1, "lo": -5,
         "hum": 60, "icon": "01d", "status": "SUNNY"},
    ][: args.places]
    return {
        "v": 1,
        "layout": args.layout,
        # rotate means how often the display rotates between places (in seconds). The firmware will rotate between places even if there's only one place, so the value must be at least 2.
        "rotate": 8,
        # poll means how often the firmware polls the server for new data (in seconds). The value must be at least 5.
        "poll": 15,
        # utc is the current UTC time in unix seconds. The firmware uses this to determine when to rotate between places.
        "utc": int(time.time()),
        "places": places,
    }


def make_handler(args):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/api/display":
                self.send_error(404)
                return
            body = json.dumps(build_payload(args), separators=(",", ":")).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--layout", type=int, choices=(1, 2), default=1)
    p.add_argument("--places", type=int, choices=(1, 2), default=2)
    p.add_argument("--city1", default="AMSTERDAM")
    p.add_argument("--temp1", type=int, default=7)
    args = p.parse_args()
    server = HTTPServer(("0.0.0.0", args.port), make_handler(args))
    print(f"Serving /api/display on 0.0.0.0:{args.port} (layout {args.layout}, {args.places} place(s))")
    server.serve_forever()


if __name__ == "__main__":
    main()
