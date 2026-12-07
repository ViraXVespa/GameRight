"""Image operations over pngimg images: nearest resize, paste,
the 3x5 text font, labeled montages — shared by the record modes
(the fullmap stitch) and the post-capture commands (zoom, review,
show). Built on the package's own stdlib codec, never on imglib:
the shot group carries its own minimal PNG machinery by design
(the deliberate duplication the img split left in place)."""
from __future__ import annotations

from . import pngimg

def resize_nearest(image: pngimg.Image, out_w: int, out_h: int) -> pngimg.Image:
    """Nearest-neighbour resample to exactly out_w x out_h."""
    if (image.width, image.height) == (out_w, out_h):
        return image
    src = image.pixels
    out = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        sy = min(image.height - 1, oy * image.height // out_h)
        srow = sy * image.width * 4
        drow = oy * out_w * 4
        for ox in range(out_w):
            sx = min(image.width - 1, ox * image.width // out_w)
            s = srow + sx * 4
            d = drow + ox * 4
            out[d : d + 4] = src[s : s + 4]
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
    """Paste src onto an RGBA bytearray canvas at (dx, dy), clipped."""
    dst_h = len(dst) // (dst_w * 4)
    sp = src.pixels
    for sy in range(src.height):
        ty = dy + sy
        if ty < 0 or ty >= dst_h:
            continue
        srow = sy * src.width * 4
        drow = ty * dst_w * 4
        for sx in range(src.width):
            tx = dx + sx
            if tx < 0 or tx >= dst_w:
                continue
            s = srow + sx * 4
            d = drow + tx * 4
            if alpha and sp[s + 3] < 255:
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
        # checkerboard under the thumbnail, then the thumbnail itself
        for cy in range(thumb.height):
            for cx in range(thumb.width):
                v = 90 if ((cx // 8) + (cy // 8)) % 2 == 0 else 130
                d = ((y + cap + cy) * width + (x + cx)) * 4
                canvas[d : d + 4] = bytes((v, v, v, 255))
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


def _downscale_exact(image: pngimg.Image, factor: int) -> pngimg.Image:
    """Downscale by an exact integer factor, block-averaged (the
    stitch's reduce step, like Pillow's Image.reduce)."""
    if factor <= 1:
        return image
    out_w = -(-image.width // factor)
    out_h = -(-image.height // factor)
    src = image.pixels
    out = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        for ox in range(out_w):
            acc = [0, 0, 0, 0]
            n = 0
            for dy in range(factor):
                sy = oy * factor + dy
                if sy >= image.height:
                    break
                for dx in range(factor):
                    sx = ox * factor + dx
                    if sx >= image.width:
                        break
                    s = (sy * image.width + sx) * 4
                    for c in range(4):
                        acc[c] += src[s + c]
                    n += 1
            d = (oy * out_w + ox) * 4
            for c in range(4):
                out[d + c] = acc[c] // max(1, n)
    return pngimg.Image(out_w, out_h, bytes(out))
