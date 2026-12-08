"""A small stdlib-only PNG codec: the image core the shot group needs.

The demo's shot tools lean on Pillow + numpy through its imglib; this
repo is stdlib-only, so the shot group carries its own codec instead.
It is deliberately narrow:

- Decode: 8- and 16-bit (16-bit keeps the high byte, matching what a
  Pillow ``convert("RGBA")`` shows), color types 0 (gray), 2 (RGB),
  3 (palette, with optional tRNS), 4 (gray+alpha), 6 (RGBA), all five
  row filters. Interlaced PNGs are refused with a plain error — Godot
  and Pillow write non-interlaced by default, and Adam7 support is a
  lot of machinery for files nothing here produces.
- Encode: 8-bit RGBA, filter-0 rows, zlib — enough for the diff and
  crop outputs the shot group writes.

Pixels are always returned as RGBA bytes, row-major, top row first —
the same layout ``PIL.Image.convert("RGBA").tobytes()`` produces,
which is what the demo's bake stamp hashes.

This module knows nothing about any game; it is an extraction
candidate alongside the contract kit.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

SIGNATURE = b"\x89PNG\r\n\x1a\n"

# Channels per color type, before expansion to RGBA.
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


class PngError(ValueError):
    """The bytes are not a PNG this codec can read."""


@dataclass
class Image:
    width: int
    height: int
    pixels: bytes  # RGBA, row-major, width * height * 4 bytes

    @property
    def size(self) -> tuple[int, int]:
        return (self.width, self.height)

    def pixel(self, x: int, y: int) -> tuple[int, int, int, int]:
        i = (y * self.width + x) * 4
        p = self.pixels
        return (p[i], p[i + 1], p[i + 2], p[i + 3])


def header(data: bytes) -> tuple[int, int, int, int]:
    """(width, height, bit depth, color type) from the IHDR chunk."""
    if len(data) < 29 or data[:8] != SIGNATURE:
        raise PngError("not a PNG file (bad signature)")
    if data[12:16] != b"IHDR":
        raise PngError("not a PNG file (first chunk is not IHDR)")
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[24], data[25]


def png_size(path: Path) -> tuple[int, int]:
    """(width, height) from a PNG file's header, without decoding it."""
    try:
        with path.open("rb") as fh:
            data = fh.read(29)
    except OSError as exc:
        raise PngError(f"cannot read {path}: {exc}") from exc
    width, height, _depth, _ctype = header(data)
    return width, height


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter(raw: bytes, width: int, height: int, bpp: int) -> bytes:
    """Reverse PNG row filtering. ``raw`` is height rows of 1 + width*bpp."""
    stride = width * bpp
    out = bytearray(height * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(height):
        ftype = raw[pos]
        pos += 1
        row = bytearray(raw[pos : pos + stride])
        pos += stride
        base = y * stride
        if ftype == 0:
            pass
        elif ftype == 1:  # Sub
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up_left = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, prev[i], up_left)) & 0xFF
        else:
            raise PngError(f"unknown PNG row filter {ftype}")
        out[base : base + stride] = row
        prev = row
    return bytes(out)


def decode(data: bytes) -> Image:
    """Decode PNG bytes to an RGBA Image."""
    width, height, depth, ctype = header(data)
    if ctype not in _CHANNELS:
        raise PngError(f"unsupported PNG color type {ctype}")
    if depth not in (8, 16):
        raise PngError(f"unsupported PNG bit depth {depth}")
    if width <= 0 or height <= 0:
        raise PngError("PNG has no pixels")

    palette: bytes = b""
    trns: bytes = b""
    idat = bytearray()
    pos = 8
    interlace = 0
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        kind = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            interlace = chunk[12] if len(chunk) > 12 else 0
        elif kind == b"PLTE":
            palette = bytes(chunk)
        elif kind == b"tRNS":
            trns = bytes(chunk)
        elif kind == b"IDAT":
            idat.extend(chunk)
        elif kind == b"IEND":
            break
        pos += 8 + length + 4
    if interlace:
        raise PngError("interlaced PNGs are not supported")
    if not idat:
        raise PngError("PNG has no image data (IDAT)")
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        raise PngError(f"PNG image data does not decompress: {exc}") from exc

    channels = _CHANNELS[ctype]
    bytes_per_sample = 2 if depth == 16 else 1
    bpp = channels * bytes_per_sample  # filter unit: one source pixel
    stride = width * bpp
    if len(raw) < height * (stride + 1):
        raise PngError("PNG image data is truncated")
    src = _unfilter(raw, width, height, bpp)

    out = bytearray(width * height * 4)
    # Expand source samples to RGBA. For 16-bit input, sample i's value
    # is the byte at offset 2*i (its high byte); for 8-bit, byte i.
    if depth == 16:
        src = src[0::2][: width * height * channels]
    o = 0
    if ctype == 6:
        out[:] = src
    elif ctype == 2:
        for i in range(0, len(src), 3):
            out[o] = src[i]
            out[o + 1] = src[i + 1]
            out[o + 2] = src[i + 2]
            out[o + 3] = 255
            o += 4
    elif ctype == 0:
        for i in range(len(src)):
            g = src[i]
            out[o] = g
            out[o + 1] = g
            out[o + 2] = g
            out[o + 3] = 255
            o += 4
    elif ctype == 4:
        for i in range(0, len(src), 2):
            g = src[i]
            out[o] = g
            out[o + 1] = g
            out[o + 2] = g
            out[o + 3] = src[i + 1]
            o += 4
    elif ctype == 3:
        if not palette:
            raise PngError("palette PNG has no PLTE chunk")
        for i in range(len(src)):
            idx = src[i]
            base = idx * 3
            if base + 2 >= len(palette):
                raise PngError("palette PNG index runs past the palette")
            out[o] = palette[base]
            out[o + 1] = palette[base + 1]
            out[o + 2] = palette[base + 2]
            out[o + 3] = trns[idx] if idx < len(trns) else 255
            o += 4
    return Image(width=width, height=height, pixels=bytes(out))


def read(path: Path) -> Image:
    """Decode a PNG file to an RGBA Image."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise PngError(f"cannot read {path}: {exc}") from exc
    return decode(data)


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
