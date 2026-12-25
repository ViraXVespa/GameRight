from __future__ import annotations
import numpy as np
from PIL import Image
from ..imgio import MAGENTA, hex_of
from .plate import KEY_RGB, LAB_TOL, POCKET_FRAC, plate_amount, plate_border_refs, plate_mask
from .components import dilate


def remap_plate(im: Image.Image, tol: float = LAB_TOL, wand_dist: float = 48.0, edge: int = 4,
                edge_min: float = 0.04, pocket_frac: float = POCKET_FRAC):
    """Repaint solid plate as exact #FF00FF (opaque). A farther mix keeps its drawn RGB.

    Returns (image, debug image, info). Solid plate near a border reference ends exactly (255, 0, 255).
    Shifting a farther mix onto the key drew lines along hard pixel edges. Colour-to-alpha keeps that mix
    as partial alpha without a recolour. The debug image still marks the mix band.
    """
    src = im.convert("RGBA")
    arr = np.array(src, dtype=np.uint8, copy=True)
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3].copy()
    found = plate_border_refs(rgb)
    if found is None:
        vis = np.zeros((h, w, 4), dtype=np.uint8)
        vis[:, :, 3] = 255
        info = {
            "start_chroma": "#FF00FF",
            "refs": [],
            "target": "#FF00FF",
            "size": [w, h],
            "plate_pixels": 0,
            "bleed_pixels": 0,
            "lab_tol": tol,
            "wand_dist": wand_dist,
            "edge": edge,
            "edge_min": edge_min,
            "pocket_frac": pocket_frac,
        }
        return src, Image.fromarray(vis, "RGBA"), info
    plate, refs, dist = plate_mask(rgb, refs=found, alpha=arr[:, :, 3], tol=tol, rgb_wand=wand_dist, pocket_frac=pocket_frac)
    amt, _pick = plate_amount(rgb, refs)
    # Flat plate (near a border ref) becomes exact #FF00FF. A farther plate-coloured mix
    # keeps its drawn RGB. Shifting that mix onto the key drew lines on the arrow.
    solid = plate & (dist <= float(tol) * 1.25)
    mix = plate & ~solid
    band = dilate(plate, edge) & ~plate
    hit = (band | mix) & (amt >= edge_min)
    arr[solid, :3] = KEY_RGB
    arr[:, :, 3] = 255
    vis = np.zeros((h, w, 4), dtype=np.uint8)
    vis[:, :, 3] = 255
    vis[plate] = (255, 0, 255, 255)
    t = np.clip(np.rint(40.0 + amt * 215.0), 0, 255).astype(np.uint8)
    vis[hit, 0], vis[hit, 1], vis[hit, 2] = 255, t[hit], 0
    info = {
        "start_chroma": hex_of(refs[0]),
        "refs": [hex_of(r) for r in refs],
        "target": "#FF00FF",
        "size": [w, h],
        "plate_pixels": int(plate.sum()),
        "bleed_pixels": int(hit.sum()),
        "lab_tol": tol,
        "wand_dist": wand_dist,
        "edge": edge,
        "edge_min": edge_min,
        "pocket_frac": pocket_frac,
    }
    return Image.fromarray(arr, "RGBA"), Image.fromarray(vis, "RGBA"), info


def key_to_alpha(im: Image.Image, plate=None) -> Image.Image:
    """Key an opaque magenta-plate picture with the staged keyer (imglib.matte). `plate` pins the plate RGB."""
    from .. import matte
    return matte.key(im, plate=plate)[0]


def punch(im: Image.Image) -> Image.Image:
    """Same as key_to_alpha (kept for the pack tools)."""
    return key_to_alpha(im)


def pixelate(im: Image.Image, cell: float, palette: int = 0, crisp: bool = True, detail: bool = True, grid: bool = False) -> Image.Image:
    """Keyed art at a coarser pixel grid, from the shared steps: geom.shrink_detail (default: thin high-contrast
    detail kept per cell), geom.shrink_art (crisp, detail=False: interior = nearest source px, edge band and alpha box-averaged) or geom.resize_rgba (premultiplied box) down by `cell` source px per pixel, optional color.quantize_palette, geom.alpha_policy "hard" (binary edges), then
    geom.scale_nearest back to the source size. cell <= 1 returns a copy. grid: land on the image's own pixel grid
    (imglib.grid.detect: per-axis period, phase and jittered edges), one colour per detected cell, painted back on those
    edges; `cell` is then ignored (the art's own cells are the target)."""
    from .. import color, geom
    im = im.convert("RGBA")
    if grid:
        from .. import grid as gridlib
        g = gridlib.detect(im)
        small = gridlib.sample(im, g)
        if palette > 0:
            small = color.quantize_palette(small, palette)
        return gridlib.fill(geom.alpha_policy(small, "hard"), g, im.size)
    if cell <= 1.0:
        return im.copy()
    size = (max(1, round(im.width / cell)), max(1, round(im.height / cell)))
    small = (geom.shrink_detail if detail else geom.shrink_art)(im, size) if crisp else geom.resize_rgba(im, size)
    if palette > 0:
        small = color.quantize_palette(small, palette)
    return geom.scale_nearest(geom.alpha_policy(small, "hard"), size=im.size)
