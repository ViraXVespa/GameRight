"""Timeline mode: capturing a deterministic timeline stage.

The grip is the engine's own deterministic movie writing,
wrapped in shot's contract. The handler loads the tree's
declaration (``gameright.godot_shot.timeline_data``), runs the
stage under ``--write-movie --fixed-fps``, checks the recording
against it, leaves a manifest with every frame's sha256 beside
the frames, and encodes an MP4 through gameright-media (the
``movie`` extra's lazy reach, like ``shot movie``). ``--verify``
runs the stage again and fails unless every frame matches —
the determinism proof. A stage that misses its declaration
refuses in plain words before any encode, its frames kept:
never a silent fallback."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from gameright.core.found import _missing_root, _rel, _root

from .driver import _absent_ref_notes, _ensure_imported, _preflight, _write_run_log
from .record import _media_clip
from .timeline_data import (
    TIMELINE_DATA,
    build_timeline_list,
    frame_facts,
    run_stage,
    stage_reasons,
    timeline_argv,
    timeline_catalog_error,
    timeline_entry,
    timeline_manifest,
)

_READ_BACK = " (read it back with `gameright look summary timeline`)"


def timeline(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the timeline catalog")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    data_path = root / TIMELINE_DATA
    if not data_path.is_file():
        ctx.out.line(f"No {_rel(root, data_path)} under this root.")
        ctx.out.line("Timeline stages are declared in that file (args, fps, "
                     "size, and the exact frame count per stage); this "
                     "tree has none.")
        return "INFO", {"found": 0}
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        ctx.out.line(f"{_rel(root, data_path)} is not readable JSON.")
        return "FAIL", {"found": 1, "unreadable": 1}
    if not isinstance(data, dict):
        ctx.out.line(f"{_rel(root, data_path)} is not a JSON object.")
        ctx.out.line("Timelines are declared in that file as an object "
                     "(a \"timelines\" map of entries); a bare value has "
                     "no stages to capture.")
        return "FAIL", {"found": 1, "unreadable": 1}
    cat_err = timeline_catalog_error(data)
    if cat_err:
        ctx.out.line(f"Bad catalog in {_rel(root, data_path)}: {cat_err}.")
        return "FAIL", {"found": 1, "unreadable": 1}
    name = str(getattr(args, "name", "") or "")
    count = len(data.get("timelines", {}))
    if bool(getattr(args, "list", False)) or not name:
        ctx.out.line(f"# shot timeline: {count} timeline(s) in {_rel(root, data_path)}")
        ctx.out.extend(build_timeline_list(data))
        return "PASS", {"timelines": count, "found": 1}
    entry, err = timeline_entry(data, name)
    if err:
        # A named stage that cannot be resolved is a refusal, not
        # a survey answer (the movie compose refusal's shape).
        ctx.out.line(f"Cannot capture timeline: {err}.")
        return "FAIL", {"found": 0}
    if bool(getattr(args, "dry_run", False)):
        ctx.out.line(f"# shot timeline {name}: resolved entry (dry run)")
        ctx.out.extend(json.dumps(entry, indent=1).splitlines())
        ctx.out.line("argv: " + " ".join(timeline_argv("<godot>", root, root / "_logs" / "timeline" / name / "frames" / "f.png", entry)))
        return "INFO", {"timeline": name, "frames": entry["frames"], "found": 1}
    binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    if entry["scene"]:
        scene_path = entry["scene"]
        scene_file = root / scene_path[len("res://"):] if scene_path.startswith("res://") else None
        if scene_file is None or not scene_file.is_file():
            ctx.out.line(
                f"Cannot capture timeline {name}: its scene {scene_path} is "
                "not a file in this tree. Declare it as a res:// path the "
                "tree carries, or drop \"scene\" for the main scene.")
            return "FAIL", {"timeline": name, "found": 0}
    frames_only = bool(getattr(args, "frames_only", False))
    if not frames_only:
        # The encode's deps refuse before the stage runs, like movie's.
        if shutil.which("ffmpeg") is None:
            ctx.out.line("ffmpeg is not on PATH; the recorded frames cannot be encoded without it.")
            ctx.out.line("Run `gameright prove deps` (it is a declared dependency), "
                         "or pass --frames-only to keep the frames as the product.")
            return "FAIL", {"found": 0}
        if _media_clip() is None:
            ctx.out.line("gameright-media is not installed; the frames cannot be encoded without it.")
            ctx.out.line('Encoding needs it: pip install "gameright-godot-shot[movie]", '
                         "or pass --frames-only.")
            return "FAIL", {"found": 0}
    log_dir_arg = getattr(args, "log_dir", None)
    log_base = Path(str(log_dir_arg)).expanduser() if log_dir_arg else root / "_logs" / "timeline"
    out_arg = getattr(args, "out", None)
    out = Path(str(out_arg)).expanduser() if out_arg else log_base / name / f"{name}.mp4"
    if not out.is_absolute():
        out = root / out
    work = log_base / name
    work.mkdir(parents=True, exist_ok=True)
    frames_dir = work / "frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True)
    timeout = int(getattr(args, "timeout", 900) or 900)
    import_note = _ensure_imported(root, binary, timeout)
    ref_notes = _absent_ref_notes(root)
    output, rc, timed_out = run_stage(root, binary, frames_dir / "f.png", entry, timeout)
    numbers, hashes, size = frame_facts(frames_dir)
    reasons = stage_reasons(output, rc, timed_out, entry, numbers, size)
    lines = [f"# shot timeline: {name} args={' '.join(entry['args']) or '(none)'} "
             f"fps={entry['fps']} frames={entry['frames']}"]
    if import_note:
        lines.append(import_note)
    lines += ref_notes
    fields: dict = {"timeline": name, "frames": len(numbers), "found": 1}
    (work / "timeline.json").write_text(
        json.dumps(timeline_manifest(name, entry, numbers, hashes, size), indent=1) + "\n", encoding="utf-8")

    def fail(lines: list[str]) -> tuple[str, dict]:
        ctx.out.extend(lines)
        _write_run_log(root, log_base, lines, "FAIL", fields)
        ctx.out.line(f"run log: {_rel(root, log_base)}{_READ_BACK}")
        return "FAIL", fields

    if reasons:
        lines.append("no capture stands: " + "; ".join(reasons) + ".")
        if numbers:
            lines.append(
                f"frames kept: {len(numbers)} frame(s) in {_rel(root, frames_dir)}"
                " — the footage is not lost: fix the stage or its declaration "
                "and re-run.")
        else:
            lines.append("no frames were written; there is no footage to recover.")
        return fail(lines)
    lines.append(f"frames: {len(numbers)} in {_rel(root, frames_dir)}/ "
                 f"({size[0]}x{size[1]}), sha256 in timeline.json")
    if bool(getattr(args, "verify", False)):
        verify_dir = work / "frames-verify"
        shutil.rmtree(verify_dir, ignore_errors=True)
        verify_dir.mkdir(parents=True)
        v_output, v_rc, v_timed = run_stage(root, binary, verify_dir / "f.png", entry, timeout)
        v_numbers, v_hashes, v_size = frame_facts(verify_dir)
        v_reasons = stage_reasons(v_output, v_rc, v_timed, entry, v_numbers, v_size)
        differ = next((n for n in numbers if v_hashes.get(n) != hashes[n]), None)
        if v_reasons or differ is not None or v_numbers != numbers:
            why = ("; ".join(v_reasons) if v_reasons else
                   f"frame {differ} differs between the two runs" if differ is not None
                   else "the second run wrote a different frame set")
            lines.append(
                f"verify failed: {why} — the stage is not deterministic "
                "under --fixed-fps, so its frames cannot be trusted as a "
                f"timeline. Both runs kept: {_rel(root, frames_dir)}/ and "
                f"{_rel(root, verify_dir)}/.")
            return fail(lines)
        shutil.rmtree(verify_dir, ignore_errors=True)
        fields["verified"] = 1
        lines.append(f"verify: the second run's {len(numbers)} frame(s) are "
                     "byte-identical to the first (sha256 per frame).")
    if frames_only:
        lines.append("frames are the product (--frames-only); no clip was encoded.")
    else:
        media_clip = _media_clip()
        try:
            media_clip.encode_seq(frames_dir / "f%08d.png", entry["fps"], numbers[0], len(numbers), out, size)
        except media_clip.ClipError as exc:
            lines.append(f"encode failed: {exc}")
            lines.append(f"frames kept: {len(numbers)} frame(s) in "
                         f"{_rel(root, frames_dir)} — re-encode them with "
                         "the clip tools.")
            return fail(lines)
        fields["out"] = str(out)
        try:
            got = media_clip.info(out)
            lines.append(f"clip: {_rel(root, out)} {got['w']}x{got['h']} fps={got['fps']} sec={got['sec']} mb={got['mb']}")
        except Exception as exc:  # ffprobe trouble is reported, not fatal
            lines.append(f"clip: {_rel(root, out)} (ffprobe could not read it back: {exc})")
    lines.append(f"manifest: {_rel(root, work / 'timeline.json')}")
    ctx.out.extend(lines)
    log_file = _write_run_log(root, log_base, lines, "PASS", fields)
    ctx.out.line(f"run log: {_rel(root, log_file)}{_READ_BACK}")
    return "PASS", fields
