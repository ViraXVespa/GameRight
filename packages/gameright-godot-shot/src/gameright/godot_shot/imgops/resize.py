from __future__ import annotations
from array import array
from .. import pngimg


# Pixels move as whole 4-byte units: where a C unsigned int is the
# usual 4 bytes, an array of them stamps a resampled row in one
# comprehension; anywhere else the slice-join fallback builds the
# same row. Either way the per-pixel Python loop is gone.
_UINT32 = array("I").itemsize == 4


def _resample_row(src: bytes, srow: int, cols: list[int], width: int) -> bytes:
    """One output row of a nearest resample: the source pixels at the
    byte offsets in ``cols`` (relative to the row at ``srow``)."""
    row = src[srow : srow + width * 4]
    if _UINT32:
        units = array("I")
        units.frombytes(row)
        return array("I", [units[c // 4] for c in cols]).tobytes()
    return b"".join(row[c : c + 4] for c in cols)


def resize_nearest(image: pngimg.Image, out_w: int, out_h: int) -> pngimg.Image:
    """Nearest-neighbour resample to exactly out_w x out_h."""
    if (image.width, image.height) == (out_w, out_h):
        return image
    src = image.pixels
    # The source column for an output column is the same on every
    # row, and upscales repeat source rows: build each distinct
    # output row once and stamp it.
    cols = [min(image.width - 1, ox * image.width // out_w) * 4 for ox in range(out_w)]
    built: dict[int, bytes] = {}
    out = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        sy = min(image.height - 1, oy * image.height // out_h)
        row = built.get(sy)
        if row is None:
            row = _resample_row(src, sy * image.width * 4, cols, image.width)
            built[sy] = row
        d = oy * out_w * 4
        out[d : d + out_w * 4] = row
    return pngimg.Image(out_w, out_h, bytes(out))


def fit_within(image: pngimg.Image, max_w: int, max_h: int) -> pngimg.Image:
    """Thumbnail: shrink (never grow) to fit max_w x max_h, aspect kept."""
    if image.width <= max_w and image.height <= max_h:
        return image
    scale = min(max_w / image.width, max_h / image.height)
    return resize_nearest(
        image, max(1, round(image.width * scale)), max(1, round(image.height * scale))
    )


def scale_exact(image: pngimg.Image, factor: int) -> pngimg.Image:
    """Nearest-neighbour enlargement by a whole factor (exact blocks)."""
    if factor <= 1:
        return image
    return resize_nearest(image, image.width * factor, image.height * factor)


def _block_sums(plane: bytes, factor: int, out_w: int) -> list[int]:
    """The sums of ``plane``'s consecutive factor-wide blocks (the
    last block may be short). For any factor a byte sum can hold in
    a 16-bit lane (factor <= 257), the blocks are summed by whole-
    string integer arithmetic: spread the bytes into 16-bit lanes,
    add the factor shifted copies — lane j then holds a sliding
    window sum, and every factor-th lane is a block sum. Larger
    factors (never met in practice; the stitch reduces by small
    factors) fall back to a zip pass over strided copies."""
    width = len(plane)
    if factor <= 257:
        buf = bytearray(2 * width)
        buf[0::2] = plane
        spread = int.from_bytes(buf, "little")
        total = spread
        for k in range(1, factor):
            total += spread >> (16 * k)
        lanes = array("H")
        lanes.frombytes(total.to_bytes(2 * width, "little"))
        return list(lanes[::factor])
    sums = [sum(t) for t in zip(*(plane[k::factor] for k in range(factor)))]
    if len(sums) < out_w:  # the row's short last block
        sums.append(sum(plane[len(sums) * factor :]))
    return sums


def _downscale_exact(image: pngimg.Image, factor: int) -> pngimg.Image:
    """Downscale by an exact integer factor, block-averaged (the
    stitch's reduce step, like Pillow's Image.reduce).

    Each output row accumulates its whole band of source rows at
    once: a channel plane is one strided slice of the row, its
    block sums come from ``_block_sums``, and bands accumulate as
    list additions — no per-pixel loop. Edge blocks average fewer
    pixels, exactly as the per-pixel count did.
    """
    if factor <= 1:
        return image
    out_w = -(-image.width // factor)
    out_h = -(-image.height // factor)
    src = image.pixels
    out = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        y0 = oy * factor
        band_h = min(factor, image.height - y0)
        acc: list[list[int]] = [[], [], [], []]
        for sy in range(y0, y0 + band_h):
            row = src[sy * image.width * 4 : (sy + 1) * image.width * 4]
            for c in range(4):
                sums = _block_sums(row[c::4], factor, out_w)
                acc[c] = sums if not acc[c] else [a + b for a, b in zip(acc[c], sums)]
        drow = oy * out_w * 4
        for ox in range(out_w):
            n = band_h * min(factor, image.width - ox * factor)
            d = drow + ox * 4
            for c in range(4):
                out[d + c] = acc[c][ox] // n
    return pngimg.Image(out_w, out_h, bytes(out))
