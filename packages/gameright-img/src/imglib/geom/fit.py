from __future__ import annotations
import numpy as np
from PIL import Image
from .crop import bbox, core_box, crop
from .resize import resize_rgba, shrink_art


GRID_TOL = 0.015  # a detected grid sets the scale only when its pitch is this close to the fit (body size kept)


def fit_like(im: Image.Image, ref, alpha_min: int = 128, resize=None, grid=None) -> Image.Image:
    """Place a keyed still on a canvas exactly like `ref` (the live still it replaces): same canvas size, the solid
    body scaled to the size of ref's body and lined up on ref's bottom edge and centre x. No recentring and no
    padding of its own. ref may also be a recorded geometry ((W, H), body box), so a re-run does not fit against its
    own output. grid=(pitch, phase x, phase y) from detect_grid: when the pitch is within GRID_TOL of the fit's source px
    per output px, that pitch is the scale and the crop starts on a grid line, so each output pixel is one cell."""
    im = im.convert("RGBA")
    if isinstance(ref, Image.Image):
        (W, H), rb = ref.size, core_box(ref, alpha_min)
    else:
        (W, H), rb = ref
    sb = core_box(im, alpha_min)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not rb or not sb:
        return out
    rw, rh = rb[2] - rb[0], rb[3] - rb[1]
    sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    scale = float(np.sqrt((rw / max(1, sw)) * (rh / max(1, sh))))
    full = im.getbbox()
    if grid and abs(grid[0] * scale - 1.0) <= GRID_TOL:
        pitch, gx, gy = grid
        scale = 1.0 / pitch
        x0 = gx + np.floor((full[0] - gx) / pitch) * pitch
        y0 = gy + np.floor((full[1] - gy) / pitch) * pitch
        nw = int(np.ceil((full[2] - x0) / pitch))
        nh = int(np.ceil((full[3] - y0) / pitch))
        crop = im.transform((max(1, round(nw * pitch)), max(1, round(nh * pitch))), Image.Transform.AFFINE,
                            (1, 0, x0, 0, 1, y0), Image.Resampling.NEAREST)
        full = (x0, y0, x0 + nw * pitch, y0 + nh * pitch)
    else:
        crop = im.crop(full)
        nw, nh = max(1, round(crop.width * scale)), max(1, round(crop.height * scale))
    small = (resize or shrink_art)(crop, (nw, nh))
    # line up the body: bottom edge and centre x of the scaled body on ref's
    bx0 = (sb[0] - full[0]) * scale
    bx1 = (sb[2] - full[0]) * scale
    by1 = (sb[3] - full[1]) * scale
    ox = round((rb[0] + rb[2]) / 2.0 - (bx0 + bx1) / 2.0)
    oy = round(rb[3] - by1)
    out.paste(small, (ox, oy))  # no mask: pasting with alpha as its own mask squares partial alpha
    return out


def fit_box(im, canvas: int, pad: int, *, resample=None, to_int=round, oy=None, empty_exit: str = "", alpha_min: int = 24):
    """Crop to the opaque box, pad it, scale to fit `canvas` square, paste centred (oy(nh) sets the y offset).

    resample overrides the scale rule. Otherwise resize_rgba (nearest up, premultiplied box down). to_int turns the scaled size into pixels (round or int). empty_exit raises
    SystemExit(msg) on an empty image instead of returning a blank canvas.
    alpha_min is the crop floor. Pixels under it do not grow the box, so a glow stored only as
    faint alpha is cut off. Pass a lower floor when that glow is the result.
    """
    # A faint halo must not expand the fit and shrink the subject.
    box = bbox(im, alpha_min) or im.getbbox()
    if not box:
        if empty_exit:
            raise SystemExit(empty_exit)
        return Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    cropped = im.crop(box)
    padded = Image.new("RGBA", (cropped.size[0] + pad * 2, cropped.size[1] + pad * 2), (0, 0, 0, 0))
    padded.paste(cropped, (pad, pad))
    scale = min(canvas / padded.size[0], canvas / padded.size[1])
    nw = max(1, to_int(padded.size[0] * scale))
    nh = max(1, to_int(padded.size[1] * scale))
    if resample is None:
        resized = resize_rgba(padded, (nw, nh))
    else:
        resized = padded.resize((nw, nh), resample)
    out = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    out.paste(resized, ((canvas - nw) // 2, (canvas - nh) // 2 if oy is None else oy(nh)))
    return out
