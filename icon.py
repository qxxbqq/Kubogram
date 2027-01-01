"""Kubogram pixel icon: render opaque RGB PNGs without external libraries."""
import json
import math
import struct
import sys
import zlib
from pathlib import Path

# 23 cells across on a 46-cell canvas, matching the classic icon's proportions.
ROWS = [
    (24, "WW"),
    (21, "WWWWW"),
    (19, "WWWWWWW"),
    (16, "WWWWWWWWWW"),
    (14, "WWWWWWWWsWW"),
    (11, "WWWWWWWWWssWWW"),
    (9,  "WWWWWWWWWWssWWWW"),
    (6,  "WWWWWWWWWWWsssWWWWW"),
    (4,  "WWWWWWWWWWWsssWWWWWW"),
    (3,  "WWWWWWWWWWsssWWWWWWWW"),
    (5,  "WWWWWssssWWWWWWWWWW"),
    (8,  "WWsssdWWWWWWWWWW"),
    (10, "sssdWWWWWWWWW"),
    (10, "ssddWWWWWWWWW"),
    (11, "sddddWWWWWWW"),
    (11, "sddd..WWWWWW"),
    (11, "sd.....WWWW"),
    (11, "d........WW"),
]
COLORS = {".": bytes(3), "W": bytes.fromhex("ffffff"),
          "s": bytes.fromhex("c3cbd6"), "d": bytes.fromhex("828b9b")}


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def render(size):
    art = ["." * 46] * 46
    for y, (x, row) in enumerate(ROWS, 15):
        art[y] = ("." * (x + 8) + row).ljust(46, ".")
    grid = [(2 * i + 1) * 23 // size for i in range(size)]
    outer = size * 0.435
    inner = outer - max(1, size * 0.018)
    lines = bytearray()
    for y in range(size):
        lines.append(0)
        for x in range(size):
            cell = art[grid[y]][grid[x]]
            if cell != ".":
                lines.extend(COLORS[cell])
                continue
            r = math.hypot(x + 0.5 - size / 2, y + 0.5 - size / 2)
            shade = 3 + 106 * max(0, 1 - r / inner) ** 1.15
            shade += (255 - shade) * min(1, max(0, r - inner + 0.5))
            lines.extend([round(shade)] * 3)
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(lines, 9))
            + chunk(b"IEND", b""))


if __name__ == "__main__":
    catalog = Path(sys.argv[1])
    for entry in json.loads((catalog / "Contents.json").read_text())["images"]:
        if "filename" in entry:
            size = int(float(entry["size"].split("x")[0]) * int(entry["scale"][0]))
            (catalog / entry["filename"]).write_bytes(render(size))
