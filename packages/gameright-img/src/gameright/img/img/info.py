from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from .io import _load_image_or_fail, _ready


def build_info(png: Path, colors: int) -> Found:
    """Describe one image: size, alpha, content box, palette (imglib.look)."""
    if colors < 0:
        return Found(
            lines=[f"--colors must be 0 or more, got {colors}: a negative "
                   "count names no palette to list. "
                   "Nothing was described."],
            status="FAIL",
            fields={"error": "negative-colors", "colors": colors},
        )
    mods, fail = _ready(png, "imgio", "look")
    if fail is not None:
        return fail
    imgio, look = mods
    image, fail = _load_image_or_fail(imgio, png)
    if fail is not None:
        return fail
    described = look.describe(image, n_colors=colors)
    return Found(
        lines=look.fmt_describe(described).splitlines(),
        status="PASS",
        fields={
            "w": described["size"][0],
            "h": described["size"][1],
            "alpha_pct": described["alpha_pct"],
        },
    )


def info_cmd(ctx) -> tuple[str, dict]:
    found = build_info(Path(str(ctx.args.png)), int(ctx.args.colors))
    ctx.out.extend(found.lines)
    return found.status, found.fields
