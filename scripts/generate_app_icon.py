#!/usr/bin/env python3
"""Generate the opaque 1024px Windows 11-style app icon.

The four-pane mark follows the simple Windows logo geometry introduced in
2021. It uses the familiar large rounded panes and blue gradient on an opaque
white tile so iOS never needs transparency. No external image libraries are required.
"""
from pathlib import Path
import math
import struct
import zlib

SIZE = 1024
SCALE = 2
OUT = Path(__file__).resolve().parents[1] / "ios/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png"


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def color_at(x, y):
    """Return an opaque white background for the blue Windows mark."""
    return (255, 255, 255)


def mark_color_at(x, y):
    """Return the subtle top-left to bottom-right Windows blue gradient."""
    t = max(0.0, min(1.0, 0.62 * x / SIZE + 0.38 * y / SIZE))
    light = (30.0, 164.0, 232.0)
    dark = (0.0, 120.0, 212.0)
    return tuple(round(light[i] * (1.0 - t) + dark[i] * t) for i in range(3))


def pane_mask(x, y):
    """Anti-aliased large rounded panes matching the familiar app-icon layout."""
    outer = 420.0
    gap = 18.0
    half = (outer - gap) / 2.0
    radius = 20.0
    cx = cy = SIZE / 2.0
    value = 0.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx * (half + gap / 2.0)
            py = sy * (half + gap / 2.0)
            qx = abs(x - (cx + px)) - (half - radius)
            qy = abs(y - (cy + py)) - (half - radius)
            distance = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - radius
            value = max(value, max(0.0, min(1.0, 0.5 - distance)))
    return value


def main():
    w = SIZE * SCALE
    # Supersample the geometry, then downsample to the required 1024px tile.
    high = []
    for ys in range(w):
        row = bytearray([0])
        y = (ys + 0.5) / SCALE
        for xs in range(w):
            x = (xs + 0.5) / SCALE
            bg = color_at(x, y)
            m = pane_mask(x, y)
            # Soft drop shadow, then the gradient-blue pane.
            shadow = pane_mask(x, y + 5.0) * (1.0 - m) * 0.10
            mark = mark_color_at(x, y)
            px = tuple(round(bg[i] * (1.0 - shadow) * (1.0 - m) + mark[i] * m) for i in range(3))
            row.extend(px)
        high.append(bytes(row))

    rows = []
    for ys in range(SIZE):
        row = bytearray([0])
        for xs in range(SIZE):
            sums = [0, 0, 0]
            for dy in range(SCALE):
                src = high[ys * SCALE + dy]
                off = 1 + (xs * SCALE) * 3
                for c in range(3):
                    sums[c] += sum(src[off + dx * 3 + c] for dx in range(SCALE))
            row.extend(round(v / (SCALE * SCALE)) for v in sums)
        rows.append(bytes(row))
    raw = b"".join(rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(png)
    print(f"Wrote {OUT} ({len(png)} bytes)")


if __name__ == "__main__":
    main()
