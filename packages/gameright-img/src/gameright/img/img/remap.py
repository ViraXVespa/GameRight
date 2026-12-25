from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from .io import _bad_out, _default_out, _load_image_or_fail, _path, _ready, _save_or_fail


def build_remap(
    src: Path,
    out: Path | None,
    wand: float,
    tol: float | None,
    edge: int,
    mask: Path | None,
) -> Found:
    """Repaint a generated plate to exact #FF00FF (imglib.key.remap_plate)."""
    if wand < 0:
        return Found(
            lines=[f"--wand must be 0 or more, got {wand}: a negative "
                   "RGB distance matches no plate colour by distance. "
                   "Nothing was remapped."],
            status="FAIL",
            fields={"error": "negative-wand", "wand": wand},
        )
    if tol is not None and tol < 0:
        return Found(
            lines=[f"--tol must be 0 or more, got {tol}: a negative "
                   "Lab distance matches no plate colour. "
                   "Nothing was remapped."],
            status="FAIL",
            fields={"error": "negative-tol", "tol": tol},
        )
    if edge < 0:
        return Found(
            lines=[f"--edge must be 0 or more, got {edge}: a negative "
                   "radius hunts no bleed at all. "
                   "Nothing was remapped."],
            status="FAIL",
            fields={"error": "negative-edge", "edge": edge},
        )
    mods, fail = _ready(src, "imgio", "key")
    if fail is not None:
        return fail
    imgio, key = mods
    kwargs: dict = {"wand_dist": wand, "edge": edge}
    if tol is not None:
        kwargs["tol"] = tol
    dest = out if out is not None else _default_out(src, "remap")
    bad = _bad_out(dest)
    if bad is not None:
        return bad
    if mask is not None:
        bad = _bad_out(mask, "Mask")
        if bad is not None:
            return bad
    image, fail = _load_image_or_fail(imgio, src)
    if fail is not None:
        return fail
    remapped, debug, info = key.remap_plate(image, **kwargs)
    fail = _save_or_fail(imgio, remapped, dest)
    if fail is not None:
        return fail
    lines = []
    if mask is not None:
        fail = _save_or_fail(imgio, debug, mask, "Mask")
        if fail is not None:
            return fail
        lines.append(f"debug mask (magenta=plate, orange=bleed) wrote {mask}")
    if not info["refs"]:
        return Found(
            lines=[
                f"No plate colour sampled from the border of {src.name}: nothing to remap.",
                f"Wrote the picture unchanged to {dest}.",
                *lines,
            ],
            status="INFO",
            fields={"plate": "none", "out": str(dest)},
        )
    return Found(
        lines=[
            f"plate {info['start_chroma']} -> #FF00FF, from {len(info['refs'])} border reference(s)",
            f"plate pixels repainted {info['plate_pixels']}, bleed pixels kept as drawn {info['bleed_pixels']}",
            f"wrote {dest}",
            *lines,
        ],
        status="PASS",
        fields={
            "plate": info["start_chroma"],
            "plate_pixels": info["plate_pixels"],
            "bleed_pixels": info["bleed_pixels"],
            "out": str(dest),
        },
    )


def remap_cmd(ctx) -> tuple[str, dict]:
    found = build_remap(
        Path(str(ctx.args.src)),
        _path(getattr(ctx.args, "out", None)),
        float(ctx.args.wand),
        getattr(ctx.args, "tol", None),
        int(ctx.args.edge),
        _path(getattr(ctx.args, "mask", None)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
