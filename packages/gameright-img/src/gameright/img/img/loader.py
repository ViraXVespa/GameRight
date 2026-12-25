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
