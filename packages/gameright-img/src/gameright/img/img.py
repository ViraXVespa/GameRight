"""``gameright img``: the thin command surface over the imglib package.

PR #8 extracted the demo's image library as the standalone package
``packages/imglib`` and deliberately built no commands over it —
"extraction first; a thin ``gameright`` command surface is a separate
decision". This module is that decision, taken when Vira directed
completing the remaining tools work (2026-12-07). The GameRight
reorganization (steps 4+6) then folded the library into this
toolset's own distribution, ``gameright-img``: the surface
(``gameright.img``) and the library (the top-level ``imglib``
import package, unchanged name) ship in one dist, and this module
still reaches the library lazily, per command. It is a front door,
not a reimplementation: the library does every pixel of the work and
these commands only parse, call, and report, in the house contract
(one RESULT line, stdout budget, plain-words failures).

    key     key one chroma plate to alpha (imglib.matte, the staged
            keyer the demo's sprite pipeline keyed with)
    remap   repaint a generated plate to exact #FF00FF
            (imglib.key.remap_plate — the demo's media.py plate-remap)
    matte   inspect a keyed picture: alpha facts plus the plate-bleed
            halo check (imglib.look)
    compare pixel diff with the library's metrics (imglib.compare —
            score, changed share, regions; NOT the shot group's
            stdlib diff, which is game-shot evidence tooling)
    info    describe an image: size, alpha, content box, palette
            (imglib.look.describe)

The demo's usage is the spec: plate-remap took explicit paths
("No --root: explicit-path tool, exempt by design"), and so do these —
paths are arguments, like ``gameright shot diff``/``crop``/``inspect``.

DEPENDENCY HONESTY. This module imports nothing outside the standard
library at module level. imglib and its deps (Pillow, numpy, OpenCV —
declared in this distribution's own pyproject, beside the surface)
are imported lazily, per command, through ``_load_imglib``: an
installed imglib wins; otherwise this checkout's
``packages/gameright-img/src`` — the src root this very module lives
under, which carries the library beside the surface — is put on the
path (the bridge-test convention in tests/test_gameright_img_package.py).
When the package or a dep is absent the command FAILs in plain words
naming what is missing and the install command — never a traceback,
never a silent skip.
"""
from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

from gameright.core.found import Found

INSTALL = "python3 -m pip install gameright-img"
_DEPS = (("OpenCV (cv2)", "cv2"), ("numpy", "numpy"), ("Pillow (PIL)", "PIL"))


class ImgError(Exception):
    """A plain-words failure the builders turn into a FAIL result."""


def _src_root_from(start: Path) -> Path | None:
    """The folded library's src root at or above ``start``, or None.

    The identifying file is the folded library's own
    ``imglib/__init__.py``: the src root is the nearest ancestor
    carrying it, so the root is found wherever the layout puts it
    from wherever the layout puts this module. The walk is the
    house's marker pattern (generate.repo_root,
    found._tree_root_from): nearest ancestor carrying the marker
    wins, and there is no counted fallback — no marker means the
    folded layout is not around ``start`` at all.
    """
    for parent in (start, *start.parents):
        if (parent / "imglib" / "__init__.py").is_file():
            return parent
    return None


def _package_src() -> Path | None:
    """This checkout's imglib package source, or None.

    The library is folded into this distribution: its source is the
    ``src`` root this module itself lives under
    (``packages/gameright-img/src``, carrying ``imglib`` beside
    ``gameright/img``), discovered by the marker walk above —
    never by counting this file's depth in the folded layout,
    which silently points the fallback at the wrong tree the day
    a packaging change moves the module (issue #306, the audit's
    landmine). None means this file does not live in the folded
    layout (a bare install): the caller goes straight to its
    plain-words refusal instead of inventing a root.
    """
    return _src_root_from(Path(__file__).resolve().parent)


def _missing_names() -> list[str]:
    """What stands between this interpreter and a working imglib."""
    missing = []
    if importlib.util.find_spec("imglib") is None:
        missing.append("imglib")
    for label, module in _DEPS:
        if importlib.util.find_spec(module) is None:
            missing.append(label)
    return missing


def _load_imglib():
    """Import the imglib package, or raise ImgError in plain words.

    An installed package wins; failing that, this checkout's
    ``packages/gameright-img/src`` goes on ``sys.path`` (the same
    convention the package's bridge test uses). imglib's own
    ``__init__`` raises SystemExit when OpenCV is absent, so that is
    caught too — the caller must never see it.
    """
    try:
        return importlib.import_module("imglib")
    except (ImportError, SystemExit):
        pass
    src = _package_src()
    if src is not None and str(src) not in sys.path:
        sys.path.insert(0, str(src))
    try:
        return importlib.import_module("imglib")
    except (ImportError, SystemExit):
        pass
    missing = ", ".join(_missing_names()) or "imglib"
    raise ImgError(
        f"imglib is not available: missing {missing}. "
        "The img commands run on the imglib package, folded into the "
        "gameright-img distribution, whose dependencies are its own. "
        f"Install it with: {INSTALL}."
    )


def _load_or_fail() -> tuple[object | None, Found | None]:
    """(imglib, None) on success, (None, FAIL Found) when unavailable."""
    try:
        return _load_imglib(), None
    except ImgError as exc:
        return None, Found(
            lines=[str(exc), "Nothing was read or written."],
            status="FAIL",
            fields={"error": "imglib-missing"},
        )


def _missing_input(path: Path) -> Found | None:
    if path.is_file():
        return None
    return Found(
        lines=[f"Input not found: {path}. Nothing was read or written."],
        status="FAIL",
        fields={"error": "input-missing", "input": str(path)},
    )


def _ready(path: Path, *names: str):
    """(modules, fail): the one-input builders' shared preamble.

    The named input must exist and imglib must be installed;
    each named imglib module is then imported and returned in
    the order named. On either refusal, modules is None and
    fail is the Found to return."""
    gone = _missing_input(path)
    if gone is not None:
        return None, gone
    _lib, fail = _load_or_fail()
    if fail is not None:
        return None, fail
    return tuple(
        importlib.import_module(f"imglib.{name}") for name in names
    ), None


def _load_image_or_fail(imgio, path: Path):
    """(image, None) on success, (None, FAIL Found) when unreadable.

    The one conversion point for a bad image: every builder loads
    through here, so a file that exists but is not a readable image —
    not an image at all, or a truncated/corrupt one — refuses once,
    in the group's plain FAIL shape (the way a missing file already
    does), instead of escaping as a PIL traceback from whichever
    handler ran first. Callers reach this only after
    ``_load_or_fail`` has proven the deps importable, so the lazy PIL
    import here cannot itself be the failure.
    """
    from PIL import UnidentifiedImageError

    try:
        return imgio.load(path), None
    except (UnidentifiedImageError, OSError) as exc:
        return None, Found(
            lines=[
                f"Input is not a readable image: {path} ({exc}). "
                "Nothing was read or written."
            ],
            status="FAIL",
            fields={"error": "input-unreadable", "input": str(path)},
        )


def _bad_out(dest: Path, what: str = "Output") -> Found | None:
    """A FAIL Found when an output path cannot be saved to, else None.

    The output side of these commands was the unguarded one: a
    destination that is a folder, or whose extension names no format
    PIL can save, died inside PIL's save as a raw traceback with no
    RESULT line — after the work was done. Refuse up front instead,
    in the group's plain shape (the way a missing input already
    does). Callers reach this only after ``_load_or_fail`` has proven
    the deps importable, so the lazy PIL import here cannot itself be
    the failure.
    """
    if dest.is_dir():
        return Found(
            lines=[
                f"{what} path is a folder: {dest}. Give a file path "
                "with an image extension (e.g. .png). Nothing was written."
            ],
            status="FAIL",
            fields={"error": "output-is-folder", "out": str(dest)},
        )
    from PIL import Image

    fmt = Image.registered_extensions().get(dest.suffix.lower())
    if fmt is None or fmt not in Image.SAVE:
        return Found(
            lines=[
                f"{what} path {dest} ends in "
                f"{dest.suffix or '(no extension)'}, not an image format "
                "PIL can save. Give a file path with a known image "
                "extension (e.g. .png). Nothing was written."
            ],
            status="FAIL",
            fields={"error": "output-extension", "out": str(dest)},
        )
    return None


def _save_or_fail(imgio, image, dest: Path, what: str = "Output") -> Found | None:
    """None when the image landed at ``dest``, else a FAIL Found.

    The write half of ``_load_image_or_fail``: a destination that
    passes ``_bad_out`` can still be unwritable — its parent path
    runs through an existing file, or the folder cannot be created
    — and that failure used to escape imglib's save as a raw
    traceback with no RESULT line. imgio.save now names it in plain
    words; this turns it into the group's FAIL shape."""
    try:
        imgio.save(image, dest)
    except (OSError, ValueError) as exc:
        return Found(
            lines=[f"{what} could not be written: {exc}. Nothing was written."],
            status="FAIL",
            fields={"error": "output-unwritable", "out": str(dest)},
        )
    return None


def _default_out(src: Path, suffix: str) -> Path:
    return src.with_name(f"{src.stem}.{suffix}.png")


# ---------------------------------------------------------------------------
# builders — one per command; each returns a Found
# ---------------------------------------------------------------------------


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


def build_compare(
    before: Path,
    after: Path,
    tol: int,
    max_ratio: float | None,
    heatmap: Path | None,
) -> Found:
    """Pixel diff with imglib.compare's metrics; --max-ratio is the fail gate."""
    if tol < 0:
        return Found(
            lines=[f"--tol must be 0 or more, got {tol}: a negative "
                   "tolerance counts every pixel as changed. "
                   "Nothing was compared."],
            status="FAIL",
            fields={"error": "negative-tol", "tol": tol},
        )
    if max_ratio is not None and max_ratio < 0:
        return Found(
            lines=[f"--max-ratio must be 0 or more, got {max_ratio}: "
                   "a negative limit fails even identical images. "
                   "Nothing was compared."],
            status="FAIL",
            fields={"error": "negative-max-ratio", "max_ratio": max_ratio},
        )
    for path in (before, after):
        gone = _missing_input(path)
        if gone is not None:
            return gone
    _lib, fail = _load_or_fail()
    if fail is not None:
        return fail
    imgio = importlib.import_module("imglib.imgio")
    compare = importlib.import_module("imglib.compare")
    if heatmap is not None:
        bad = _bad_out(heatmap, "Heatmap")
        if bad is not None:
            return bad
    a, fail = _load_image_or_fail(imgio, before)
    if fail is not None:
        return fail
    b, fail = _load_image_or_fail(imgio, after)
    if fail is not None:
        return fail
    res = compare.diff(a, b, tol=tol)
    lines = [
        f"{res['status']}: {res['changed_px']} px changed "
        f"({100.0 * res['ratio']:.2f}%), score {res['score']}, "
        f"max delta {res.get('max_delta', 0)}, mean delta {res.get('mean_delta', 0)}"
    ]
    if res["status"] == "size":
        lines[0] = f"size mismatch: before {res['before']}, after {res['after']}"
    elif res.get("bbox"):
        lines.append(f"changed box {res['bbox']}, {len(res['regions'])} region(s)")
    if heatmap is not None and res["status"] != "size":
        fail = _save_or_fail(imgio, compare.heatmap(a, b, tol=tol), heatmap, "Heatmap")
        if fail is not None:
            return fail
        lines.append(f"heatmap wrote {heatmap}")
    status = "PASS"
    if res["status"] == "size":
        status = "FAIL"
    elif max_ratio is not None and res["ratio"] > max_ratio:
        status = "FAIL"
        lines.append(f"changed share {res['ratio']} is over the --max-ratio limit {max_ratio}")
    return Found(
        lines=lines,
        status=status,
        fields={
            "verdict": res["status"],
            "changed_px": res["changed_px"],
            "ratio": res["ratio"],
            "score": res["score"],
        },
    )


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


# ---------------------------------------------------------------------------
# handlers — thin ctx adapters over the builders
# ---------------------------------------------------------------------------


def _path(value: object) -> Path | None:
    return Path(str(value)) if value else None


def key_cmd(ctx) -> tuple[str, dict]:
    found = build_key(
        Path(str(ctx.args.src)),
        _path(getattr(ctx.args, "out", None)),
        getattr(ctx.args, "band", None),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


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


def matte_cmd(ctx) -> tuple[str, dict]:
    found = build_matte(Path(str(ctx.args.png)))
    ctx.out.extend(found.lines)
    return found.status, found.fields


def compare_cmd(ctx) -> tuple[str, dict]:
    found = build_compare(
        Path(str(ctx.args.before)),
        Path(str(ctx.args.after)),
        int(ctx.args.tol),
        getattr(ctx.args, "max_ratio", None),
        _path(getattr(ctx.args, "heatmap", None)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def info_cmd(ctx) -> tuple[str, dict]:
    found = build_info(Path(str(ctx.args.png)), int(ctx.args.colors))
    ctx.out.extend(found.lines)
    return found.status, found.fields
