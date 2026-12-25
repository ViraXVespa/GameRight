import json
import struct
import sys
import zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.godot_shot import pngimg






def chunk(kind, payload):
    """One PNG chunk with its CRC — the one shared copy (F-007); the
    codec tests used to redefine this identical writer per test."""
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(
        ">I", zlib.crc32(kind + payload) & 0xFFFFFFFF
    )


def solid(width, height, color):
    return pngimg.Image(width, height, bytes(color) * (width * height))


def two_tone(width=8, height=8):
    px = bytearray()
    for y in range(height):
        for x in range(width):
            px.extend((200, 30, 30, 255) if x < width // 2 else (30, 30, 200, 255))
    return pngimg.Image(width, height, bytes(px))


def filtered_png(width, height, rows_rgba, ftype):
    """Encode with a chosen row filter, to exercise the decoder's unfilter."""
    stride = width * 4
    raw = bytearray()
    prev = bytes(stride)
    for y in range(height):
        row = rows_rgba[y * stride : (y + 1) * stride]
        raw.append(ftype)
        if ftype == 0:
            raw.extend(row)
        elif ftype == 1:
            for i, b in enumerate(row):
                left = row[i - 4] if i >= 4 else 0
                raw.append((b - left) & 0xFF)
        elif ftype == 2:
            for i, b in enumerate(row):
                raw.append((b - prev[i]) & 0xFF)
        elif ftype == 3:
            for i, b in enumerate(row):
                left = row[i - 4] if i >= 4 else 0
                raw.append((b - ((left + prev[i]) >> 1)) & 0xFF)
        elif ftype == 4:
            for i, b in enumerate(row):
                a = row[i - 4] if i >= 4 else 0
                b_ = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                p = a + b_ - c
                pa, pb, pc = abs(p - a), abs(p - b_), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b_ if pb <= pc else c)
                raw.append((b - pred) & 0xFF)
        prev = bytes(row)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)

    return (
        pngimg.SIGNATURE
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )


def make_game_tree(root: Path) -> Path:
    (root / "tools/data/shot-flows").mkdir(parents=True)
    (root / "scripts/ui").mkdir(parents=True)
    (root / "scripts/ui/progress_ui.gd").write_text(
        'func open():\n\tmode = "shop"\n\tmode = "gear"\n', encoding="utf-8"
    )
    (root / "tools/data/shot-flows/states.json").write_text(
        json.dumps(
            {
                "sources": [
                    {"glob": "scripts/ui/**/*.gd", "regex": 'mode\\s*=\\s*"(\\w+)"', "prefix": "ui:"}
                ],
                "ignore": {},
            }
        ),
        encoding="utf-8",
    )
    (root / "tools/data/shot-flows/pause.json").write_text(
        json.dumps(
            {
                "name": "pause",
                "about": "pause pages",
                "covers": ["ui:shop"],
                "steps": [
                    {"op": "assert", "target": "host.ui.mode", "equals": "shop"},
                    {"op": "shot", "name": "shop"},
                ],
            }
        ),
        encoding="utf-8",
    )
    return root
