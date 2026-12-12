"""The panel-book data model: the shared core of the panel-book
package (issue #379). Three commands are its faces — ``media
letter`` (the lettering engine), ``media book`` (the panel-book
composer) and ``media animatic`` (piece 3, landed first) — and
this module is the one place the files they share are defined,
loaded and validated, so the three can never drift apart on what
a panel is. The drawing primitives (fonts, the wrap, the text
card) live in ``gameright.media.panelbook_draw``.

A panel book is a folder of JSON files keyed by panel id (ids are
strings; lettered variants like ``17F`` are ordinary ids):

- the **panels manifest** — ``{panel_id: image}`` (the novel's
  FINAL-MANIFEST shape), or an ordered list of image paths /
  ``{id, file}`` objects. Two entry forms extend the animatic's
  strict shape: a dict value may be ``{"file": image}``, and any
  entry may instead be ``{"card": text}`` — a text card, a panel
  whose image is generated words. The animatic refuses card
  entries in plain words; the letterer and the composer
  materialise them into image files first, and the manifest the
  composer writes back out is the strict shape again.
- the **lettering map** — ``{panel_id: [item, ...]}``, an item
  being ``{text, kind, pos, size, maxw, tail, fit}``: ``kind`` is
  ``speech`` (a balloon with a tail), ``radio`` (a double-border
  box, italic), ``caption`` (a plain box) or ``sfx`` (bare text,
  white with a black stroke); ``pos`` is the box's top-left in
  panel pixels (default ``[36, 30]``); ``size`` the type size
  (default 30, 54 for sfx); ``maxw`` the wrap width (default
  560); ``tail`` a tail tip; ``fit`` a ``[w, h]`` to shrink to.
- the **dwell map** — ``{panel_id: seconds}``, the animatic's own.
- the **pages map** — ``{panel_id: page}``, page a positive int.

Panel order is the manifest's: a dict whose keys are all numbers
orders by number, any other dict orders as written, a list as
listed — the animatic's rules, mirrored; a test pins agreement.
"""
from __future__ import annotations

from pathlib import Path

from .animatic_plan import _load_json
from .clip import ClipError
from .track import _is_number

KINDS = ("speech", "radio", "caption", "sfx")
ITEM_KEYS = {"text", "kind", "pos", "size", "maxw", "tail", "fit"}


def _pair(value: object, what: str, panel: str) -> tuple[float, float]:
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or not all(_is_number(v) for v in value)):
        raise ClipError(f"panel {panel}: {what} is {value!r}: a pair of "
                        "numbers [x, y]. Nothing was written.")
    return float(value[0]), float(value[1])


def load_panels(path: Path) -> list[dict]:
    """The ordered panel list from a panels manifest: each panel
    ``{id, file, card}`` with exactly one of file/card set, file
    resolved against the manifest's folder and checked to exist —
    the animatic's validations, extended with card entries."""
    data = _load_json(path, "panels manifest")
    base = path.parent
    raw: list[tuple[str, object]] = []
    if isinstance(data, dict):
        keys = list(data)
        if all(k.lstrip("-").isdigit() for k in keys):
            keys.sort(key=int)
        raw = [(k, data[k]) for k in keys]
    elif isinstance(data, list):
        for i, item in enumerate(data):
            if isinstance(item, dict):
                raw.append((str(item.get("id", i + 1)), item))
            else:
                raw.append((str(i + 1), item))
    if not raw:
        raise ClipError("the panels manifest names no panels. "
                        "Nothing was written.")
    panels, seen = [], set()
    for pid, ref in raw:
        if pid in seen:
            raise ClipError(f"panel {pid} appears twice in the manifest; "
                            "the lettering, dwell and page maps key on "
                            "the id, so a repeat is ambiguous. "
                            "Nothing was written.")
        seen.add(pid)
        file_ref, card = (ref, None) if isinstance(ref, str) else (None, None)
        if isinstance(ref, dict):
            file_ref = ref.get("file", ref.get("path"))
            card = ref.get("card")
            if file_ref is not None and not isinstance(file_ref, str):
                raise ClipError(f"panel {pid}'s file is {file_ref!r}: a "
                                "file path. Nothing was written.")
            if card is not None and not isinstance(card, str):
                raise ClipError(f"panel {pid}'s card is {card!r}: the "
                                "card's text. Nothing was written.")
        if (file_ref is None) == (card is None):
            raise ClipError(f"panel {pid} names neither an image file "
                            "nor a card's text in the manifest. "
                            "Nothing was written.")
        panel = {"id": pid, "file": None, "card": card}
        if file_ref is not None:
            ref_path = Path(file_ref).expanduser()
            panel["file"] = ref_path if ref_path.is_absolute() \
                else base / ref_path
            if not panel["file"].is_file():
                raise ClipError(f"panel {pid} names {panel['file']}, "
                                "which is not a file. Nothing was written.")
        panels.append(panel)
    return panels


def load_lettering(path: Path) -> dict[str, list[dict]]:
    """The lettering map, every item normalised to its full shape
    with the defaults applied — an unknown key, a missing text, a
    kind outside the four, all refuse in plain words here, before
    anything is drawn."""
    data = _load_json(path, "lettering map")
    if not isinstance(data, dict):
        raise ClipError("the lettering map is not a JSON object of "
                        "{panel_id: [item, ...]}. Nothing was written.")
    out: dict[str, list[dict]] = {}
    for pid, items in data.items():
        if not isinstance(items, list):
            raise ClipError(f"panel {pid}'s lettering is not a list of "
                            "items. Nothing was written.")
        normalised = []
        for n, item in enumerate(items, 1):
            where = f"panel {pid} item {n}"
            if not isinstance(item, dict):
                raise ClipError(f"{where} is not a JSON object. "
                                "Nothing was written.")
            extra = set(item) - ITEM_KEYS
            if extra:
                raise ClipError(f"{where} names {sorted(extra)[0]!r}, "
                                "which a lettering item does not carry "
                                f"(it carries {', '.join(sorted(ITEM_KEYS))}). "
                                "Nothing was written.")
            text = item.get("text")
            if not isinstance(text, str) or not text.strip():
                raise ClipError(f"{where} has no text. Nothing was written.")
            kind = item.get("kind", "caption")
            if kind not in KINDS:
                raise ClipError(f"{where}'s kind is {kind!r}: one of "
                                f"{', '.join(KINDS)}. Nothing was written.")
            size = item.get("size", 54 if kind == "sfx" else 30)
            if not _is_number(size) or size <= 0:
                raise ClipError(f"{where}'s size is {size!r}: a positive "
                                "number. Nothing was written.")
            maxw = item.get("maxw", 560)
            if not _is_number(maxw) or maxw <= 0:
                raise ClipError(f"{where}'s maxw is {maxw!r}: a positive "
                                "number. Nothing was written.")
            fit = item.get("fit")
            if fit is not None:
                if kind == "sfx":
                    raise ClipError(f"{where} is sfx: bare text has no box "
                                    "for fit to fit. Nothing was written.")
                fit = _pair(fit, "fit", pid)
            normalised.append({
                "text": text, "kind": kind,
                "pos": _pair(item.get("pos", [36, 30]), "pos", pid),
                "size": float(size), "maxw": float(maxw),
                "tail": _pair(item["tail"], "tail", pid)
                        if item.get("tail") is not None else None,
                "fit": fit})
        out[str(pid)] = normalised
    return out


def load_pages_map(path: Path) -> dict[str, int]:
    """The pages map: panel id -> a positive integer page."""
    data = _load_json(path, "pages map")
    if not isinstance(data, dict):
        raise ClipError("the pages map is not a JSON object of "
                        "{panel_id: page}. Nothing was written.")
    out = {}
    for pid, page in data.items():
        if isinstance(page, bool) or not isinstance(page, int) or page < 1:
            raise ClipError(f"panel {pid}'s page is {page!r}: a positive "
                            "whole number. Nothing was written.")
        out[str(pid)] = page
    return out


def load_dwells_map(path: Path) -> dict[str, float]:
    """The dwell map: panel id -> a positive number of seconds."""
    data = _load_json(path, "dwell map")
    if not isinstance(data, dict):
        raise ClipError("the dwell map is not a JSON object of "
                        "{panel_id: seconds}. Nothing was written.")
    out = {}
    for pid, dwell in data.items():
        if not _is_number(dwell) or dwell <= 0:
            raise ClipError(f"panel {pid}'s dwell is {dwell!r}: a "
                            "positive number of seconds. "
                            "Nothing was written.")
        out[str(pid)] = float(dwell)
    return out


def panel_filename(panel_id: str) -> str:
    """A panel id as an output file name; an id that cannot be
    one refuses in plain words."""
    if panel_id in (".", "..") or "/" in panel_id or "\\" in panel_id:
        raise ClipError(f"panel {panel_id!r} cannot name an output file "
                        "(it carries a path separator). Nothing was written.")
    return f"{panel_id}.png"
