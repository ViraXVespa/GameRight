"""``gameright media animatic``: assemble an animatic from still
panels — the generalisation of the Video A novel build's film stage
(``build_film.py``'s ``main()``), piece 3 of the panel-book package
(issue #379). The plan (inputs, validation, the timeline) lives in
gameright.media.animatic_plan; the ffmpeg work in
gameright.media.animatic_render.

Each panel is held for its dwell under a slow push-in; panels cut
hard to each other; where the page turns, a white gutter-flash
stands between the pages. The audio is a cue layout over silence:
sound-design cues placed at their anchors, and span cues — the
music window — laid under a named span of panels at their gain,
faded at both ends. The span kind arrived with issue #394, a
correction to this command's founding premise: Video A does carry
one music window (Bitter, low under the descent span only), as
the hand-rolled build encoded it, so the shape is expressible as
a first-class cue kind rather than a special case.

Inputs are data, never paths baked into the code: a panels manifest
(the novel's FINAL-MANIFEST shape ``{panel_id: image}``, or an
ordered list of image paths / ``{id, file}`` objects), a dwell map
``{panel_id: seconds}``, an optional pages map ``{panel_id: page}``
and an optional cue sheet. The outputs are the film and a timeline
manifest — per panel its file, dwell and film start/end; per cue
its anchor and whether it was placed — a first-class output, not a
log.

Every refusal is plain words and lands BEFORE any rendering (the
plan module raises them). A cue whose FILE is missing (or
unreadable) is not a refusal: the film is built, the cue is named
unplaced — with its reason — in the timeline manifest and the
result lines, and the result is a FAIL, because the delivered film
is not the specified one. Nothing is dropped silently.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from gameright.core.found import Found, _rel, _root

from . import animatic_render
from .animatic_plan import plan_animatic
from .clip import ClipError, _ffmpeg_extensions, info, size_of


def _bad_out(dest: Path) -> Found | None:
    """clip's output-extension refusal, in this command's words."""
    suffix = dest.suffix.lower()
    exts = _ffmpeg_extensions() if suffix else None
    if not suffix or (exts is not None and suffix[1:] not in exts):
        why = "has no extension" if not suffix else \
            f"ends in {suffix}, not a format ffmpeg can write"
        return Found(lines=[f"animatic: output {dest} {why}, so ffmpeg cannot "
                            "tell what format to write. Give a file path ending "
                            "in a video extension (e.g. .mp4). Nothing was written."],
                     status="FAIL",
                     fields={"problems": 1, "found": 0, "error": "output-extension"})
    return None


def build_animatic(root: Path, opts) -> Found:
    """Run the assembler. ``opts`` is the parsed-args namespace (duck-typed)."""
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return Found(lines=["ffmpeg and ffprobe are not on PATH; the animatic "
                            "cannot be assembled without them."],
                     status="FAIL", fields={"problems": 1, "found": 0})

    def get(name, default=None):
        return getattr(opts, name, default)

    try:
        size = size_of(str(get("size", "1280x720")))
        # Input paths resolve to absolute before the plan reads
        # them: the timeline manifest records the panel and cue
        # paths, and a record that only resolves from one working
        # directory is not a record.
        plan = plan_animatic(
            Path(str(get("manifest", ""))).expanduser().resolve(),
            Path(str(get("dwells", ""))).expanduser().resolve(),
            Path(str(get("pages"))).expanduser().resolve() if get("pages") else None,
            Path(str(get("cues"))).expanduser().resolve() if get("cues") else None,
            fps=int(get("fps", 30)), zoom_end=float(get("zoom", 1.07)),
            flash_seconds=float(get("flash", 0.13)), size=size)
    except ClipError as exc:
        return Found(lines=[f"animatic: {exc}"], status="FAIL",
                     fields={"problems": 1, "found": 0})
    given = str(get("out", "") or "")
    dest = Path(given) if given else root / "_logs" / "animatic" / "animatic.mp4"
    if dest.is_dir():
        return Found(lines=[f"animatic: output is a folder: {dest}. Give a file "
                            "path. Nothing was written."],
                     status="FAIL", fields={"problems": 1, "found": 0})
    bad = _bad_out(dest)
    if bad is not None:
        return bad
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(lines=[f"animatic: the output folder {dest.parent} cannot be "
                            f"created ({exc.strerror or exc}). Nothing was written."],
                     status="FAIL", fields={"problems": 1, "found": 0})
    timeline_given = str(get("timeline", "") or "")
    timeline_path = Path(timeline_given) if timeline_given else \
        dest.parent / (dest.stem + ".timeline.json")

    # A cue whose file is missing or unreadable is unplaced — named,
    # never dropped, never a crash after the render.
    placed, problems, cue_records = [], [], []
    for cue in plan["cues"]:
        record = {"name": cue["name"], "file": str(cue["file"]),
                  "anchor": cue["anchor"], "start": round(cue["start"], 3)}
        if not cue["file"].is_file():
            record.update(placed=False, reason=f"file not found: {cue['file']}")
        else:
            dur = animatic_render.audio_seconds(cue["file"])
            if dur is None:
                record.update(placed=False,
                              reason=f"ffprobe could not read {cue['file']}")
            else:
                # A span cue's audible length is its window's, not
                # the track's: the mix trims to cue["duration"], so
                # the window is enforced here, where the record is
                # written — and the record names the span it covered.
                span_end = cue.get("span_end")
                eff = dur if span_end is None else \
                    min(dur, span_end - cue["start"])
                cue["duration"] = eff
                record.update(placed=True, end=round(cue["start"] + eff, 3))
                if span_end is not None:
                    record["span"] = {"panels": cue["anchor"]["span"],
                                       "end": round(span_end, 3)}
                    if eff < dur:
                        record["note"] = "the window cuts the track at the span's end"
                elif cue["start"] + dur > plan["total_seconds"]:
                    record["note"] = "runs past the film's end; the mix cuts it there"
                placed.append(cue)
        if not record["placed"]:
            problems.append(f"cue {cue['name']}: not placed — {record['reason']}")
        cue_records.append(record)

    staged = dest.with_name(f"{dest.stem}.part{dest.suffix}")
    work = Path(tempfile.mkdtemp(prefix=".animatic-", dir=dest.parent))
    try:
        animatic_render.render(plan, placed, work, staged)
        got = info(staged)
    except ClipError as exc:
        # A failed render leaves no husk on the staging name and
        # never touches a previous good output (clip's rule).
        staged.unlink(missing_ok=True)
        return Found(lines=[f"animatic: {exc}"], status="FAIL",
                     fields={"problems": 1, "found": 0})
    finally:
        shutil.rmtree(work, ignore_errors=True)
    os.replace(staged, dest)
    manifest_doc = {
        "kind": "gameright-animatic", "version": 1, "output": str(dest),
        "size": {"w": size[0], "h": size[1]}, "fps": plan["fps"],
        "zoom_end": plan["zoom_end"], "flash_seconds": plan["flash_seconds"],
        "total_seconds": round(plan["total_seconds"], 3),
        "total_frames": plan["total_frames"],
        "panels": [{"id": p["id"], "file": str(p["file"]), "page": p["page"],
                    "dwell_seconds": p["dwell"], "frames": p["frames"],
                    "start": round(p["start"], 3), "end": round(p["end"], 3)}
                   for p in plan["panels"]],
        "flashes": [{**f, "start": round(f["start"], 3), "end": round(f["end"], 3)}
                    for f in plan["flashes"]],
        "cues": cue_records,
    }
    timeline_path.parent.mkdir(parents=True, exist_ok=True)
    timeline_path.write_text(json.dumps(manifest_doc, indent=1) + "\n", encoding="utf-8")
    lines = ["animatic", f"{_rel(root, dest)} {json.dumps(got)}",
             f"timeline {_rel(root, timeline_path)}: {len(plan['panels'])} panels, "
             f"{len(plan['flashes'])} page-turn flashes, "
             f"{len(placed)} of {len(plan['cues'])} cues placed"]
    lines.extend(problems)
    return Found(lines=lines, status="FAIL" if problems else "PASS",
                 fields={"out": _rel(root, dest), "w": got["w"], "h": got["h"],
                         "sec": got["sec"], "mb": got["mb"],
                         "panels": len(plan["panels"]),
                         "flashes": len(plan["flashes"]),
                         "cues": len(plan["cues"]), "placed": len(placed),
                         "unplaced": len(problems),
                         "timeline": _rel(root, timeline_path),
                         "problems": len(problems), "found": 1})


def animatic(ctx) -> tuple[str, dict]:
    found = build_animatic(_root(ctx), ctx.args)
    ctx.out.extend(found.lines)
    return found.status, found.fields
