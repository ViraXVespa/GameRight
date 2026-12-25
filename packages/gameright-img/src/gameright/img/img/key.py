from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from .io import _bad_out, _default_out, _load_image_or_fail, _path, _ready, _save_or_fail


def build_key(src: Path, out: Path | None, band: int | None) -> Found:
    """Key one chroma plate to alpha with imglib.matte (the staged keyer)."""
    if band is not None and band < 0:
        return Found(
            lines=[f"--band must be 0 or more, got {band}: a negative "
                   "band width keys with no edge band at all. "
                   "Nothing was keyed."],
            status="FAIL",
            fields={"error": "negative-band", "band": band},
        )
    mods, fail = _ready(src, "imgio", "matte")
    if fail is not None:
        return fail
    imgio, matte = mods
    dest = out if out is not None else _default_out(src, "keyed")
    bad = _bad_out(dest)
    if bad is not None:
        return bad
    image, fail = _load_image_or_fail(imgio, src)
    if fail is not None:
        return fail
    keyed, stats = matte.key(image, band=band)
    fail = _save_or_fail(imgio, keyed, dest)
    if fail is not None:
        return fail
    if stats.get("plate") is None:
        return Found(
            lines=[
                f"No plate colour on the border of {src.name}: nothing to key.",
                f"Wrote the picture unchanged to {dest}.",
            ],
            status="INFO",
            fields={"plate": "none", "out": str(dest)},
        )
    return Found(
        lines=[
            f"plate {stats['plate']} (spread {stats['spread']}, sigma {stats['sigma']}, band {stats['band']})",
            f"pixels: foreground {stats['fg']}, edge band {stats['unknown']}, plate background {stats['bg']}",
            f"wrote {dest}",
        ],
        status="PASS",
        fields={
            "plate": stats["plate"],
            "fg": stats["fg"],
            "unknown": stats["unknown"],
            "bg": stats["bg"],
            "out": str(dest),
        },
    )


def key_cmd(ctx) -> tuple[str, dict]:
    found = build_key(
        Path(str(ctx.args.src)),
        _path(getattr(ctx.args, "out", None)),
        getattr(ctx.args, "band", None),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
