"""The composite staging engine: ``gameright.media.composite``'s
pixel work, Pillow only (the media toolset's declared deps). The
stages are the production's, in its order: the plate cropped and
scaled to the canvas; each layer keyed and staged at its size of
record; cast shadows projected from the layers' own silhouettes
onto the plate *before* the subjects land — aligned by
construction, inventing nothing; the subjects pasted in order;
their footprints painted onto a masks canvas the re-check later
measures against (composite_check).
"""
from __future__ import annotations

from pathlib import Path

from .clip import ClipError


def pil():
    try:
        from PIL import Image, ImageChops, ImageDraw, ImageFilter
    except ImportError:
        raise ClipError("Pillow is not installed in this Python; the "
                        "composite pipeline draws with it (install "
                        "gameright-media, which declares it).") from None
    return Image, ImageChops, ImageDraw, ImageFilter


def load(path: Path, what: str):
    """An image as (rgb, alpha-or-None); plain words if unreadable."""
    Image, *_ = pil()
    try:
        with Image.open(path) as img:
            alpha = None
            if img.mode in ("RGBA", "LA") or \
                    (img.mode == "P" and "transparency" in img.info):
                alpha = img.convert("RGBA").getchannel("A")
            return img.convert("RGB"), alpha
    except Exception as exc:
        raise ClipError(f"{what} {path} could not be read as an image "
                        f"({exc}). Nothing was written.") from None


def keyout(rgb, alpha, mode: str, lid: str):
    """Key one layer to (rgb, alpha), trimmed to its alpha's box —
    the production's key: HSV green plus green dominance, or the
    layer's own alpha when it carries one (``auto`` prefers a real
    alpha; a green-screen layer has none). Not imglib's matte:
    that is the sprite pipeline's staged keyer in another toolset;
    this is the panel pipeline's key, ported as it ran."""
    Image, ImageChops, _, ImageFilter = pil()
    if mode == "alpha" and alpha is None:
        raise ClipError(f"layer {lid} is keyed \"alpha\" but its image "
                        "carries no alpha. Nothing was written.")
    if mode == "green" or (mode == "auto" and alpha is None):
        h, s, v = rgb.convert("HSV").split()
        green = ImageChops.multiply(
            ImageChops.multiply(
                h.point(lambda p: 255 if 50 <= p <= 135 else 0),
                s.point(lambda p: 255 if p >= 60 else 0)),
            v.point(lambda p: 255 if p >= 40 else 0))
        r, g, b = rgb.split()
        dom = ImageChops.multiply(
            ImageChops.subtract(g, r).point(lambda p: 255 if p > 20 else 0),
            ImageChops.subtract(g, b).point(lambda p: 255 if p > 20 else 0))
        alpha = ImageChops.invert(
            ImageChops.lighter(green, dom)).filter(
            ImageFilter.GaussianBlur(1))
    box = alpha.point(lambda p: 255 if p > 12 else 0).getbbox()
    if box is None:
        raise ClipError(f"layer {lid} keyed to nothing: no pixel of "
                        f"{lid}'s image survives the key. "
                        "Nothing was written.")
    return rgb.crop(box), alpha.crop(box)


def canvas_of(plate_path: Path, crop, scale):
    """The plate as the canvas: cropped, scaled, nothing drawn."""
    Image, *_ = pil()
    plate, _ = load(plate_path, "master plate")
    if crop:
        w, h = plate.size
        plate = plate.crop((round(crop[0] * w), round(crop[1] * h),
                            round(crop[2] * w), round(crop[3] * h)))
    if scale != 1:
        plate = plate.resize((round(plate.width * scale),
                              round(plate.height * scale)), Image.LANCZOS)
    return plate


def _shadows(plan: dict, base, placed: list):
    """Silhouette cast shadows on the plate, before any subject
    lands: each layer's alpha squashed toward its ground line and
    sheared along the sun, blurred, plus its contact ellipse —
    the production's deterministic polish (compose_p1)."""
    Image, ImageChops, ImageDraw, ImageFilter = pil()
    sun = plan["sun"]
    w, h = base.size
    field = Image.new("L", (w, h), 0)
    for lay, rgb, alpha in placed:
        ground = lay["ground"]
        layer_alpha = Image.new("L", (w, h), 0)
        layer_alpha.paste(alpha, (lay["rect"][0], lay["rect"][1]), alpha)
        shear, squash = sun["shear"], sun["squash"]
        data = (1, -shear / squash, shear / squash * ground, 0,
                1 / squash, -ground * (1 - squash) / squash)
        field = ImageChops.lighter(field, layer_alpha.transform(
            (w, h), Image.AFFINE, data, resample=Image.BILINEAR))
    field = field.filter(ImageFilter.GaussianBlur(3)).point(
        lambda v: round(v * sun["strength"]))
    for lay, rgb, alpha in placed:
        el = Image.new("L", (w, h), 0)
        x, y, lw, lh = lay["rect"]
        ry = max(5, int(lh * 0.03))
        ImageDraw.Draw(el).ellipse(
            (x, lay["ground"] - 2 - ry, x + lw, lay["ground"] - 2 + ry),
            fill=round(255 * 0.35 * sun["strength"] / 0.42))
        field = ImageChops.lighter(
            field, el.filter(ImageFilter.GaussianBlur(4)))
    return ImageChops.multiply(
        base, ImageChops.invert(field).convert("RGB"))


def stage(plan: dict):
    """Run the staging: returns (plate, flat, masks, placed), where
    placed rows are (layer, rgb, alpha) with the layer's rect set.
    Raises ClipError before anything is written."""
    Image, *_ = pil()
    plate = canvas_of(plan["plate"], plan["crop"], plan["scale"])
    placed = []
    for lay in plan["layers"]:
        rgb, alpha = load(lay["image"], f"layer {lay['id']}")
        rgb, alpha = keyout(rgb, alpha, lay["key"], lay["id"])
        height = round(alpha.height * lay["draw_scale"]) \
            if lay["source"] == "record" else round(lay["height"])
        width = max(1, round(alpha.width * height / alpha.height))
        rgb = rgb.resize((width, height), Image.LANCZOS)
        alpha = alpha.resize((width, height), Image.LANCZOS)
        rect = [round(lay["x"]),
                round(lay["ground"] - height * lay["contact"]),
                width, height]
        if rect[0] + width <= 0 or rect[1] + height <= 0 \
                or rect[0] >= plate.width or rect[1] >= plate.height:
            raise ClipError(
                f"layer {lay['id']} lands wholly outside the canvas at "
                f"x={rect[0]}, ground={lay['ground']:g}: the spec's "
                "placement misses the frame it composes. "
                "Nothing was written.")
        placed.append((dict(lay, rect=rect), rgb, alpha))
    flat = _shadows(plan, plate, placed) if plan["shadows"] \
        else plate.copy()
    masks = Image.new("L", plate.size, 0)
    for i, (lay, rgb, alpha) in enumerate(placed):
        flat.paste(rgb, (lay["rect"][0], lay["rect"][1]), alpha)
        masks.paste(Image.new("L", alpha.size, i + 1),
                    (lay["rect"][0], lay["rect"][1]),
                    alpha.point(lambda p: 255 if p > 12 else 0))
    return plate, flat, masks, placed
