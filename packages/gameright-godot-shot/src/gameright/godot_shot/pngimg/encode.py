from __future__ import annotations
import struct
import zlib
from pathlib import Path
from .decode import Image, PngError, SIGNATURE


def _chunk(kind: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", crc)


def encode(image: Image) -> bytes:
    """Encode an RGBA Image as PNG bytes (8-bit, color type 6)."""
    stride = image.width * 4
    raw = bytearray()
    for y in range(image.height):
        raw.append(0)
        raw.extend(image.pixels[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", image.width, image.height, 8, 6, 0, 0, 0)
    return (
        SIGNATURE
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
        + _chunk(b"IEND", b"")
    )


def write(path: Path, image: Image) -> None:
    """Write ``image`` as a PNG at ``path``, creating parent folders.

    A destination whose parent cannot be created — the path runs
    through an existing file, or into a place the process may not
    write — raises PngError in plain words naming the path and the
    OS reason, instead of escaping as a raw OSError traceback: the
    destination is user-supplied, so its failures are user errors,
    not crashes."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encode(image))
    except OSError as exc:
        raise PngError(f"cannot write {path}: {exc.strerror or exc}") from exc
