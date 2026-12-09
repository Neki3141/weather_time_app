#!/usr/bin/env python3
"""Generate weather icon bitmaps (16x16 and 24x24 XBM) for the firmware.

    python3 tools/gen_icons.py            # writes firmware_arduino/src/display/IconData.h
    python3 tools/gen_icons.py --preview  # prints ASCII previews

Shapes are defined in a 24x24 design space and rasterised at each size.
Order must match enum IconId in firmware_arduino/lib/core/weather/Weather.h.
"""
import math
import sys
from pathlib import Path

NAMES = ["Sun", "Moon", "PartlyCloudy", "Cloud", "Drizzle", "Rain", "Storm", "Snow", "Fog", "Unknown"]
OUT = Path(__file__).resolve().parent.parent / "firmware_arduino" / "src" / "display" / "IconData.h"


class Canvas:
    def __init__(self, size):
        self.n = size
        self.k = size / 24.0
        self.px = [[False] * size for _ in range(size)]

    def mask(self, inside):
        """Evaluate inside(x, y) (24-unit design coords) at pixel centres."""
        return [[inside((x + 0.5) / self.k, (y + 0.5) / self.k) for x in range(self.n)] for y in range(self.n)]

    def fill(self, inside):
        m = self.mask(inside)
        for y in range(self.n):
            for x in range(self.n):
                self.px[y][x] |= m[y][x]

    def clear(self, inside):
        m = self.mask(inside)
        for y in range(self.n):
            for x in range(self.n):
                if m[y][x]:
                    self.px[y][x] = False

    def outline(self, inside):
        m = self.mask(inside)
        n = self.n
        for y in range(n):
            for x in range(n):
                if not m[y][x]:
                    continue
                edge = any(
                    not (0 <= y + dy < n and 0 <= x + dx < n and m[y + dy][x + dx])
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                if edge:
                    self.px[y][x] = True

    def line(self, x0, y0, x1, y1, width=1.6):
        half = max(width * self.k, 1.0) / 2 / self.k
        self.fill(lambda x, y: seg_dist(x, y, x0, y0, x1, y1) <= half)

    def xbm(self):
        out = []
        for row in self.px:
            for b in range(0, self.n, 8):
                v = 0
                for i in range(8):
                    if b + i < self.n and row[b + i]:
                        v |= 1 << i
                out.append(v)
        return out


def seg_dist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def disk(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def union(*fs):
    return lambda x, y: any(f(x, y) for f in fs)


def rect(x0, y0, x1, y1):
    return lambda x, y: x0 <= x <= x1 and y0 <= y <= y1


def cloud_shape(ox=0.0, oy=0.0, s=1.0):
    def c(x, y, r):
        return disk(ox + x * s, oy + y * s, r * s)
    return union(c(7, 12, 4.5), c(12.5, 8.5, 6), c(18, 12.5, 4), rect(ox + 7 * s, oy + 11 * s, ox + 18 * s, oy + 16.5 * s))


def sun(cv, cx, cy, r, ray_in, ray_out):
    cv.fill(disk(cx, cy, r))
    for i in range(8):
        a = i * math.pi / 4
        cv.line(cx + ray_in * math.cos(a), cy + ray_in * math.sin(a),
                cx + ray_out * math.cos(a), cy + ray_out * math.sin(a))


def cloud_top(cv):
    """Outlined cloud raised to leave room for precipitation below."""
    shape = cloud_shape(0, -3)
    cv.clear(shape)
    cv.outline(shape)


def draw(name, size):
    cv = Canvas(size)
    if name == "Sun":
        sun(cv, 12, 12, 5, 7.5, 11)
    elif name == "Moon":
        cv.fill(lambda x, y: disk(12, 12, 9)(x, y) and not disk(16.5, 8.5, 7.5)(x, y))
    elif name == "PartlyCloudy":
        sun(cv, 8.5, 8.5, 4, 5.5, 8)
        shape = cloud_shape(3, 4.5, 0.85)
        cv.clear(shape)
        cv.outline(shape)
    elif name == "Cloud":
        shape = cloud_shape(0, 0)
        cv.fill(shape)
    elif name == "Drizzle":
        cloud_top(cv)
        for x, y in ((7, 17), (12, 19.5), (17, 17), (9.5, 22), (14.5, 22)):
            cv.fill(disk(x, y, 1.1))
    elif name == "Rain":
        cloud_top(cv)
        for x in (8, 12.5, 17):
            cv.line(x, 16.5, x - 2, 22.5)
    elif name == "Storm":
        cloud_top(cv)
        pts = [(13.5, 14), (9.5, 19), (12.5, 19), (10, 23.5), (16, 17.5), (13, 17.5), (15, 14)]
        cv.fill(lambda x, y: point_in_poly(x, y, pts))
    elif name == "Snow":
        for i in range(3):
            a = i * math.pi / 3 + math.pi / 2
            cv.line(12 - 10 * math.cos(a), 12 - 10 * math.sin(a), 12 + 10 * math.cos(a), 12 + 10 * math.sin(a))
        cv.clear(disk(12, 12, 1.6))
    elif name == "Fog":
        for i, y in enumerate((5, 10, 15, 20)):
            off = 2 if i % 2 else 0
            cv.line(2 + off, y, 20 + off, y, 2.0)
    elif name == "Unknown":
        cv.outline(rect(1, 1, 23, 23))
        q = ["01110", "10001", "00001", "00110", "00100", "00000", "00100"]
        cell = 2.4
        x0, y0 = 12 - 2.5 * cell, 12 - 3.5 * cell
        for r, row in enumerate(q):
            for c, ch in enumerate(row):
                if ch == "1":
                    cv.fill(rect(x0 + c * cell, y0 + r * cell, x0 + (c + 1) * cell - 0.01, y0 + (r + 1) * cell - 0.01))
    return cv


def point_in_poly(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def main():
    if "--preview" in sys.argv:
        for size in (16, 24):
            for name in NAMES:
                print(f"{name} {size}")
                for row in draw(name, size).px:
                    print("".join("#" if p else "." for p in row))
        return
    lines = [
        "// Generated by tools/gen_icons.py - do not edit by hand.",
        "#pragma once",
        "#include <avr/pgmspace.h>",
        "#include <stdint.h>",
        "",
    ]
    for size in (16, 24):
        nbytes = size * ((size + 7) // 8)
        lines.append(f"static const uint8_t kIcon{size}[{len(NAMES)}][{nbytes}] PROGMEM = {{")
        for name in NAMES:
            data = ", ".join(f"0x{b:02x}" for b in draw(name, size).xbm())
            lines.append(f"    {{{data}}},  // {name}")
        lines.append("};")
        lines.append("")
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
