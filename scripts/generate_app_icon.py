#!/usr/bin/env python3
"""Generate the opaque 1024px Windows 11-style app icon.

The four-pane mark follows the simple Windows logo geometry introduced in
2021. The mark uses Windows blue on an opaque near-white tile so iOS never
needs transparency. No external image libraries are required.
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
    """Return an opaque, near-white background for the blue Windows mark."""
    # A very subtle cool tint remains clean in both light and dark mode.
    glow = math.exp(-((x / SIZE - 0.3) ** 2 + (y / SIZE - 0.2) ** 2) * 3.0)
    return (round(250 - 2 * glow), round(252 - 1 * glow), 255)


def pane_mask(x, y):
    """Anti-aliased four-pane Windows mark centered with generous margins."""
    outer = 270.0
    gap = 18.0
    half = (outer - gap) / 2.0
    cx = cy = SIZE / 2.0
    # Slight perspective-free inset keeps the icon crisp at small sizes.
    value = 0.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx * (half + gap / 2.0)
            py = sy * (half + gap / 2.0)
            left, right = cx + px - half, cx + px + half
            top, bottom = cy + py - half, cy + py + half
            dx = max(left - x, 0.0, x - right)
            dy = max(top - y, 0.0, y - bottom)
            if dx == 0.0 and dy == 0.0:
                value = 1.0
            elif dx <= 1.0 and dy <= 1.0:
                coverage = max(0.0, 1.0 - math.hypot(dx, dy))
                value = max(value, coverage)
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
            # Soft drop shadow, then the Windows-blue pane.
            shadow = pane_mask(x, y + 5.0) * (1.0 - m) * 0.12
            mark = (0.0, 120.0, 212.0)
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
