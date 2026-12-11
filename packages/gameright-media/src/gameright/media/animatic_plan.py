"""The animatic's plan: gameright.media.animatic's inputs, laid out.

Loading and validating the four data inputs (panels manifest,
dwell map, pages map, cue sheet) and laying the timeline out in
frames — the manifest's seconds are frames/fps, so the plan and
the rendered film agree frame-for-frame. Pure but for reading the
files it is handed: no ffmpeg, no rendering, no writes. Every
refusal is a ClipError in plain words, raised before anything
renders: an empty panel list, a panel with no file or no dwell, a
pages map naming an unknown panel, a cue anchored to an unknown
panel or beyond the film's end.
"""
from __future__ import annotations

import json
from pathlib import Path

from .clip import ClipError
from .track import _is_number


def _load_json(path: Path, what: str):
    if not path.is_file():
        raise ClipError(f"{what} not found: {path}. Nothing was written.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ClipError(f"{what} {path} could not be read as JSON ({exc}). "
                        "Nothing was written.") from None


def _panels(manifest_path: Path) -> list[dict]:
    """The ordered panel list from either manifest shape; ids are
    strings throughout (the dwell/pages maps key on them)."""
    data = _load_json(manifest_path, "panels manifest")
    base = manifest_path.parent
    raw: list[tuple[str, object]] = []
    if isinstance(data, dict):
        keys = list(data)
        if all(k.lstrip("-").isdigit() for k in keys):
            keys.sort(key=int)
        raw = [(k, data[k]) for k in keys]
    elif isinstance(data, list):
        for i, item in enumerate(data):
            if isinstance(item, dict):
                raw.append((str(item.get("id", i + 1)), item.get("file", item.get("path"))))
            else:
                raw.append((str(i + 1), item))
    if not raw:
        raise ClipError("the panels manifest names no panels: an animatic of "
                        "nothing is not a film. Nothing was written.")
    panels, seen = [], set()
    for pid, ref in raw:
        if not isinstance(ref, str) or not ref:
            raise ClipError(f"panel {pid} names no image file in the manifest. "
                            "Nothing was written.")
        if pid in seen:
            raise ClipError(f"panel {pid} appears twice in the manifest; the "
                            "dwell and page maps key on the id, so a repeat is "
                            "ambiguous. Nothing was written.")
        seen.add(pid)
        path = Path(ref).expanduser()
        panels.append({"id": pid, "file": path if path.is_absolute() else base / path})
    for panel in panels:
        if not panel["file"].is_file():
            raise ClipError(f"panel {panel['id']} names {panel['file']}, which "
                            "is not a file. Nothing was written.")
    return panels


def _cue_anchor(cue: dict, panels_by_id: dict, total: float) -> tuple[dict, float]:
    """Validate one cue's anchor; return (the anchor as recorded,
    the film time it resolves to)."""
    has_panel, has_at = "panel" in cue, "at" in cue
    if has_panel == has_at:
        raise ClipError(f"cue {cue.get('file')!r} must anchor by exactly one of "
                        "\"panel\" or \"at\". Nothing was written.")
    offset = cue.get("offset", 0)
    if not _is_number(offset) or offset < 0:
        raise ClipError(f"cue {cue.get('file')!r} has offset {offset!r}: an offset "
                        "is a non-negative number of seconds. Nothing was written.")
    if has_panel:
        pid = str(cue["panel"])
        if pid not in panels_by_id:
            raise ClipError(f"cue {cue.get('file')!r} is anchored to panel {pid}, "
                            "which the manifest does not name. Nothing was written.")
        anchor, start = {"panel": pid, "offset": offset}, panels_by_id[pid]["start"] + offset
    else:
        if not _is_number(cue["at"]) or cue["at"] < 0:
            raise ClipError(f"cue {cue.get('file')!r} has \"at\" {cue['at']!r}: a "
                            "film time is a non-negative number. Nothing was written.")
        anchor, start = {"at": cue["at"], "offset": offset}, cue["at"] + offset
    if start >= total:
        raise ClipError(f"cue {cue.get('file')!r} starts at {start:.2f}s, beyond "
                        f"the film's {total:.2f}s. Nothing was written.")
    return anchor, start


def plan_animatic(manifest: Path, dwells_path: Path, pages_path: Path | None,
                  cues_path: Path | None, *, fps: int, zoom_end: float,
                  flash_seconds: float, size: tuple[int, int]) -> dict:
    """Load and validate every input and lay out the timeline.
    Raises ClipError — in plain words, before anything renders —
    on every refusal."""
    if fps <= 0:
        raise ClipError(f"--fps is {fps}: a frame rate is a positive number.")
    if zoom_end < 1.0:
        raise ClipError(f"--zoom is {zoom_end}: the push-in's end zoom is 1.0 "
                        "(a still hold) or more — the animatic only pushes in.")
    if flash_seconds < 0:
        raise ClipError(f"--flash is {flash_seconds}: a flash lasts 0 seconds or more.")
    panels = _panels(manifest)
    dwells = _load_json(dwells_path, "dwell map")
    if not isinstance(dwells, dict):
        raise ClipError("the dwell map is not a JSON object of {panel_id: seconds}. "
                        "Nothing was written.")
    pages: dict = {}
    if pages_path is not None:
        pages = _load_json(pages_path, "pages map")
        if not isinstance(pages, dict):
            raise ClipError("the pages map is not a JSON object of {panel_id: page}. "
                            "Nothing was written.")
        known = {p["id"] for p in panels}
        for pid in pages:
            if pid not in known:
                raise ClipError(f"the pages map names panel {pid}, which the "
                                "manifest does not. Nothing was written.")
    flash_frames = round(flash_seconds * fps)
    segments, flashes, cursor = [], [], 0
    prev_page = None
    for panel in panels:
        pid = panel["id"]
        if pid not in dwells:
            raise ClipError(f"panel {pid} has no dwell in the dwell map: every "
                            "panel's hold is a decision, never a default. "
                            "Nothing was written.")
        dwell = dwells[pid]
        if not _is_number(dwell) or dwell <= 0:
            raise ClipError(f"panel {pid}'s dwell is {dwell!r}: a dwell is a "
                            "positive number of seconds. Nothing was written.")
        page = pages.get(pid)
        if flash_frames > 0 and prev_page is not None and page is not None \
                and page != prev_page:
            segments.append({"kind": "flash", "frames": flash_frames})
            flashes.append({"before_panel": pid, "start": cursor / fps,
                            "end": (cursor + flash_frames) / fps})
            cursor += flash_frames
        frames = max(1, round(float(dwell) * fps))
        panel.update(page=page, dwell=float(dwell), frames=frames,
                     start=cursor / fps, end=(cursor + frames) / fps)
        segments.append({"kind": "panel", "id": pid, "file": str(panel["file"]),
                         "frames": frames})
        cursor += frames
        if page is not None:
            prev_page = page
    total = cursor / fps
    cues = []
    if cues_path is not None:
        sheet = _load_json(cues_path, "cue sheet")
        if isinstance(sheet, dict):
            sheet = sheet.get("cues")
        if not isinstance(sheet, list):
            raise ClipError("the cue sheet is not a list of cues (or an object "
                            "holding one under \"cues\"). Nothing was written.")
        by_id = {p["id"]: p for p in panels}
        for cue in sheet:
            if not isinstance(cue, dict) or not isinstance(cue.get("file"), str) \
                    or not cue["file"]:
                raise ClipError(f"cue {cue!r} names no audio file. Nothing was written.")
            anchor, start = _cue_anchor(cue, by_id, total)
            for key, fallback in (("gain", 1), ("fade_in", 0), ("fade_out", 0)):
                value = cue.get(key, fallback)
                if not _is_number(value) or value < 0:
                    raise ClipError(f"cue {cue['file']!r} has {key} {value!r}: a "
                                    "non-negative number is required. "
                                    "Nothing was written.")
            ref = Path(cue["file"]).expanduser()
            cues.append({
                "name": cue.get("name") or ref.stem,
                "file": ref if ref.is_absolute() else cues_path.parent / ref,
                "anchor": anchor, "start": start,
                "gain": float(cue.get("gain", 1)),
                "fade_in": float(cue.get("fade_in", 0)),
                "fade_out": float(cue.get("fade_out", 0)),
            })
    return {"size": size, "fps": fps, "zoom_end": zoom_end,
            "flash_seconds": flash_seconds, "panels": panels, "flashes": flashes,
            "segments": segments, "cues": cues,
            "total_frames": cursor, "total_seconds": total}
