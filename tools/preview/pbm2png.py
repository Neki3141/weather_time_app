#!/usr/bin/env python3
"""Convert P1 PBM screenshots to PNG, scaled 4x, white-on-blue like the OLED."""
import struct
import sys
import zlib
from pathlib import Path

SCALE = 4
ON, OFF = (230, 240, 255), (8, 16, 40)


def convert(path):
    lines = Path(path).read_text().split()
    w, h = int(lines[1]), int(lines[2])
    bits = "".join(lines[3:])
    raw = bytearray()
    for y in range(h * SCALE):
        raw.append(0)
        row = bits[(y // SCALE) * w:(y // SCALE + 1) * w]
        for ch in row:
            raw.extend(bytes(ON if ch == "1" else OFF) * SCALE)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * SCALE, h * SCALE, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    out = Path(path).with_suffix(".png")
    out.write_bytes(png)
    Path(path).unlink()


for p in sys.argv[1:]:
    convert(p)
