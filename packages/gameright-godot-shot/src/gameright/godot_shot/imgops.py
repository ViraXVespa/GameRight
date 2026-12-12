"""Image operations over pngimg images: nearest resize, paste,
the 3x5 text font, labeled montages — shared by the record modes
(the fullmap stitch) and the post-capture commands (zoom, review,
show). Built on the package's own stdlib codec, never on imglib:
the shot group carries its own minimal PNG machinery by design
(the deliberate duplication the img split left in place)."""
from __future__ import annotations

from array import array

from . import pngimg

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


_FONT3X5 = {
    "A": (".#.", "#.#", "###", "#.#", "#.#"), "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"), "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".#."), "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"), "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"), "L": ("#..", "#..", "#..", "#..", "###"),
    "M": ("#.#", "###", "###", "#.#", "#.#"), "N": ("#.#", "###", "###", "#.#", "#.#"),
    "O": (".#.", "#.#", "#.#", "#.#", ".#."), "P": ("##.", "#.#", "##.", "#..", "#.."),
    "Q": (".#.", "#.#", "#.#", "##.", ".##"), "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."), "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"), "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "W": ("#.#", "#.#", "###", "###", "#.#"), "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."), "Z": ("###", "..#", ".#.", "#..", "###"),
    "0": ("###", "#.#", "#.#", "#.#", "###"), "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("##.", "..#", ".#.", "#..", "###"), "3": ("##.", "..#", ".#.", "..#", "##."),
    "4": ("#.#", "#.#", "###", "..#", "..#"), "5": ("###", "#..", "##.", "..#", "##."),
    "6": (".##", "#..", "##.", "#.#", ".#."), "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": (".#.", "#.#", ".#.", "#.#", ".#."), "9": (".#.", "#.#", ".##", "..#", "##."),
    " ": ("...", "...", "...", "...", "..."), ".": ("...", "...", "...", "...", ".#."),
    ",": ("...", "...", "...", ".#.", "#.."), ":": ("...", ".#.", "...", ".#.", "..."),
    "-": ("...", "...", "###", "...", "..."), "+": ("...", ".#.", "###", ".#.", "..."),
    "/": ("..#", "..#", ".#.", "#..", "#.."), "(": ("..#", ".#.", ".#.", ".#.", "..#"),
    ")": ("#..", ".#.", ".#.", ".#.", "#.."), ">": ("#..", ".#.", "..#", ".#.", "#.."),
    "<": ("..#", ".#.", "#..", ".#.", "..#"), "=": ("...", "###", "...", "###", "..."),
    "'": (".#.", ".#.", "...", "...", "..."), "_": ("...", "...", "...", "...", "###"),
    "%": ("#.#", "..#", ".#.", "#..", "#.#"), "!": (".#.", ".#.", ".#.", "...", ".#."),
    "?": ("##.", "..#", ".#.", "...", ".#."),
}


def draw_text(canvas: bytearray, width: int, x: int, y: int, text: str,
              color: tuple[int, int, int] = (230, 230, 230), scale: int = 2) -> None:
    """Draw text in the 3x5 micro-font onto an RGBA bytearray canvas."""
    height = len(canvas) // (width * 4)
    cx = x
    for ch in text.upper():
        glyph = _FONT3X5.get(ch, _FONT3X5[" "])
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell != "#":
                    continue
                for dy in range(scale):
                    for dx in range(scale):
                        tx, ty = cx + gx * scale + dx, y + gy * scale + dy
                        if 0 <= tx < width and 0 <= ty < height:
                            d = (ty * width + tx) * 4
                            canvas[d : d + 3] = bytes(color)
                            canvas[d + 3] = 255
        cx += 4 * scale


def montage(images: list[pngimg.Image], labels: list[str] | None = None,
            cols: int | None = None, gap: int = 8, cell: tuple[int, int] | None = None) -> pngimg.Image:
    """Grid of images with a caption above each (the demo's imglib montage).

    Cells share one size (the biggest image, or ``cell``); smaller
    images are thumbnailed to fit and sit top-left on a checkerboard
    so transparency shows.

    Deliberately NOT imglib.compare.montage, which shares this
    shape: that one draws on Pillow, and gameright-godot-shot
    installs with gameright-core only — no Pillow, no numpy —
    so this twin works on the stdlib pngimg stack instead.
    Standalone-install isolation is the decision; the two
    montages are not a copy waiting to be merged.
    """
    n = len(images)
    cols = cols or n
    rows = -(-n // cols)
    cw = cell[0] if cell else max(i.width for i in images)
    ch = cell[1] if cell else max(i.height for i in images)
    cap = 14 if labels else 0
    width = cols * cw + (cols + 1) * gap
    height = rows * (ch + cap) + (rows + 1) * gap
    canvas = bytearray(bytes((32, 32, 32, 255)) * (width * height))
    for i, im in enumerate(images):
        x = gap + (i % cols) * (cw + gap)
        y = gap + (i // cols) * (ch + cap + gap)
        if labels:
            draw_text(canvas, width, x, y + 2, str(labels[i])[: max(1, cw // 8)])
        thumb = fit_within(im, cw, ch)
        # Checkerboard under the thumbnail, then the thumbnail
        # itself. The pattern is anchored at the thumbnail's own
        # origin and repeats every 8 px in both axes, so two row
        # templates (even / odd 8-px band) cover every row: stamp
        # them by slice instead of writing a pixel at a time.
        bands = []
        for phase in (0, 1):
            band = bytearray()
            cx = 0
            while cx < thumb.width:
                v = 90 if ((cx // 8) + phase) % 2 == 0 else 130
                take = min(8, thumb.width - cx)
                band += bytes((v, v, v, 255)) * take
                cx += take
            bands.append(bytes(band))
        for cy in range(thumb.height):
            d = ((y + cap + cy) * width + x) * 4
            canvas[d : d + thumb.width * 4] = bands[(cy // 8) % 2]
        _paste(canvas, width, thumb, x, y + cap)
    return pngimg.Image(width, height, bytes(canvas))


def grid_shape(n: int, cell_w: int, cell_h: int) -> tuple[int, int]:
    """(cols, rows) for a sheet of n cells (the demo's imglib rule).

    Two frames: side by side if taller than wide, else stacked. More:
    wide cells get fewer columns, tall cells get more.
    """
    import math

    if n <= 1:
        return 1, 1
    if n == 2:
        return (2, 1) if cell_h >= cell_w else (1, 2)
    aspect = cell_w / max(1, cell_h)
    cols = max(1, min(n, round(math.sqrt(n / aspect))))
    return cols, -(-n // cols)


def compose_group(images: list[pngimg.Image], labels: list[str] | None = None,
                  max_side: int = 1920) -> pngimg.Image:
    """One sheet for one area: every frame fit to the smallest frame,
    then the long side stays within max_side (the demo's rule)."""
    if not images:
        raise ValueError("compose_group needs at least one image")
    cell = (min(i.width for i in images), min(i.height for i in images))
    cols, _rows = grid_shape(len(images), cell[0], cell[1])
    sheet = montage(images, labels, cols=cols, cell=cell)
    if max(sheet.width, sheet.height) > max_side:
        scale = max_side / max(sheet.width, sheet.height)
        sheet = resize_nearest(
            sheet, max(1, round(sheet.width * scale)), max(1, round(sheet.height * scale))
        )
    return sheet


def crop_region(image: pngimg.Image, box: tuple[int, int, int, int]) -> pngimg.Image:
    """The sub-image at (x, y, w, h); the box must lie inside the image."""
    x, y, w, h = box
    out = bytearray(w * h * 4)
    for row in range(h):
        s = ((y + row) * image.width + x) * 4
        d = row * w * 4
        out[d : d + w * 4] = image.pixels[s : s + w * 4]
    return pngimg.Image(w, h, bytes(out))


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
