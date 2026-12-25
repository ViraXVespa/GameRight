from __future__ import annotations
from .. import pngimg


def _paste(dst: bytearray, dst_w: int, src: pngimg.Image, dx: int, dy: int, alpha: bool = True) -> None:
    """Paste src onto an RGBA bytearray canvas at (dx, dy), clipped.

    Rows whose visible span is fully opaque (or that are pasted
    without blending) copy by slice; only a row that actually blends
    walks its pixels.
    """
    dst_h = len(dst) // (dst_w * 4)
    sp = src.pixels
    sx0, sx1 = max(0, -dx), min(src.width, dst_w - dx)
    sy0, sy1 = max(0, -dy), min(src.height, dst_h - dy)
    if sx0 >= sx1 or sy0 >= sy1:
        return
    for sy in range(sy0, sy1):
        srow = sy * src.width * 4
        drow = (dy + sy) * dst_w * 4 + dx * 4
        s0, s1 = srow + sx0 * 4, srow + sx1 * 4
        d0 = drow + sx0 * 4
        if not alpha or min(sp[s0 + 3 : s1 : 4]) == 255:
            dst[d0 : d0 + (s1 - s0)] = sp[s0:s1]
            continue
        for sx in range(sx0, sx1):
            s = srow + sx * 4
            d = drow + sx * 4
            if sp[s + 3] < 255:
                a = sp[s + 3] / 255.0
                if a <= 0:
                    continue
                for c in range(3):
                    dst[d + c] = round(sp[s + c] * a + dst[d + c] * (1 - a))
                dst[d + 3] = 255
            else:
                dst[d : d + 4] = sp[s : s + 4]


def crop_region(image: pngimg.Image, box: tuple[int, int, int, int]) -> pngimg.Image:
    """The sub-image at (x, y, w, h); the box must lie inside the image."""
    x, y, w, h = box
    out = bytearray(w * h * 4)
    for row in range(h):
        s = ((y + row) * image.width + x) * 4
        d = row * w * 4
        out[d : d + w * 4] = image.pixels[s : s + w * 4]
    return pngimg.Image(w, h, bytes(out))
