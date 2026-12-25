from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from .io import _load_image_or_fail, _ready


def build_matte(png: Path) -> Found:
    """Inspect a keyed picture: describe facts + the halo (bleed) verdict."""
    mods, fail = _ready(png, "imgio", "look")
    if fail is not None:
        return fail
    imgio, look = mods
    im, fail = _load_image_or_fail(imgio, png)
    if fail is not None:
        return fail
    described = look.describe(im)
    halo = look.halo(im)
    clean = halo["plate_like_px"] == 0 and halo["halo_pct"] <= halo["interior_tint_pct"] + 2.0
    return Found(
        lines=[
            *look.fmt_describe(described).splitlines(),
            look.fmt_halo(halo),
        ],
        status="PASS" if clean else "FAIL",
        fields={
            "halo_pct": halo["halo_pct"],
            "plate_like_px": halo["plate_like_px"],
            "verdict": "clean" if clean else "check",
        },
    )


def matte_cmd(ctx) -> tuple[str, dict]:
    found = build_matte(Path(str(ctx.args.png)))
    ctx.out.extend(found.lines)
    return found.status, found.fields
