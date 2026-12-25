from __future__ import annotations
from .. import pngimg
from .paste import _paste
from .text import draw_text
from .resize import fit_within, resize_nearest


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
