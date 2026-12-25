from __future__ import annotations
import importlib
import importlib.util
from pathlib import Path
from gameright.core.found import Found
from .loader import _load_or_fail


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


def _path(value: object) -> Path | None:
    return Path(str(value)) if value else None
