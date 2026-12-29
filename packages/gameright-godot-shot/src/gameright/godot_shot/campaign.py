"""``shot campaign`` — a capture campaign over many builds.

The Video B timelapse production ran 33 archived builds through one
hand-rolled driver (issue #383): per build, a ``shot movie`` capture,
a verification, and a checkpoint in a progress file, resumable with
verified builds skipped. Every primitive it wielded already shipped;
the campaign layer — queue, checkpoint, verify, resume — did not.
This module is that layer, over the data layer in ``campaign_data``.

Captures dispatch through the CLI itself (the ``setup ci``
auto-render's shape); clips are probed back with gameright-media's
clip info, and a build naming freeze limits is also held against
gameright-media's freeze scan; the record checkpoints after every
build, atomically.
Resume reads the record, never the filesystem: a build is skipped
when the record says ``verified`` — a clip on disk proves nothing,
and a verified build whose clip was later deleted is still skipped
on the record (``--force`` re-runs). The full format is in
docs/godot-shot.md.
"""

from __future__ import annotations

import io
import time
from datetime import datetime
from pathlib import Path

from .campaign_data import load_campaign, load_state, movie_argv, save_state


def _verify(build: dict, out_path: Path) -> tuple[dict | None, str]:
    """(probe, problem): probe the clip with gameright-media's clip
    info and hold it against the build's declared expectations.
    Naming a freeze limit (``max_freeze_worst`` /
    ``max_freeze_total``) adds the freeze leg: the clip is scanned
    with gameright-media's freeze scan at that command's own
    defaults, the measured stats join the probe in the record,
    and a clip over either limit fails with the measured numbers.
    No freeze limit named, no scan runs."""
    try:
        from gameright.media import clip
    except ImportError:
        return None, "gameright-media is not installed, so the capture cannot be probed or verified."
    if not out_path.is_file():
        return None, f"the capture reported PASS but no clip stands at {out_path}."
    try:
        probe = clip.info(out_path)
    except Exception as exc:
        return None, f"ffprobe could not read the clip back: {exc}."
    want = build.get("verify") or {}
    checks = (("min_sec", "sec", "duration", "s is under the declared min_sec", lambda g, e: g < e),
              ("max_sec", "sec", "duration", "s is over the declared max_sec", lambda g, e: g > e),
              ("width", "w", "width", " is not the declared width", lambda g, e: g != e),
              ("height", "h", "height", " is not the declared height", lambda g, e: g != e))
    for key, probe_key, label, words, bad in checks:
        if key in want and bad(probe[probe_key], want[key]):
            return probe, f"{label} {probe[probe_key]}{words} {want[key]}."
    if "max_freeze_worst" in want or "max_freeze_total" in want:
        problem = _freeze_leg(probe, out_path, want)
        if problem:
            return probe, problem
    return probe, ""


def _freeze_leg(probe: dict, out_path: Path, want: dict) -> str:
    """The freeze scan over the captured clip; the measured stats
    are attached to the probe either way, so the record carries
    the numbers behind the verdict. The probe the verify already
    took is threaded into the scan in clip.join's first_info
    form, so the clip is probed once per verify, not twice."""
    try:
        from gameright.media import freezescan
    except ImportError:
        return "gameright-media's freeze scan is not available, so the declared freeze limits cannot be checked."
    try:
        stats = freezescan.scan_clip(out_path, noise=-55.0, min_dur=0.4,
                                     first_info=probe)
    except freezescan.ClipError as exc:
        return f"the freeze scan could not read the clip back: {exc}."
    probe["freeze"] = stats
    if "max_freeze_worst" in want and stats["worst_run"] > want["max_freeze_worst"]:
        return f"longest freeze {stats['worst_run']}s is over the declared max_freeze_worst {want['max_freeze_worst']}."
    if "max_freeze_total" in want and stats["freeze_total"] > want["max_freeze_total"]:
        return f"frozen total {stats['freeze_total']}s is over the declared max_freeze_total {want['max_freeze_total']}."
    return ""


def _attempt(build: dict, base: Path, godot_override: str) -> tuple[dict | None, str, dict]:
    """One capture attempt: (probe, problem, extra record fields).
    Dispatches through the CLI itself, so a campaign run is the same
    code path as a user running ``shot movie`` per build."""
    from gameright.core import cli

    if not (base / build["root"]).is_dir():
        return None, f"the build's root {base / build['root']} is not a folder.", {}
    started = time.monotonic()
    buffer = io.StringIO()
    code = cli.main(movie_argv(build, base, godot_override),
                    stream=buffer, log_root=base / "_logs")
    text = buffer.getvalue()
    status, fields = "FAIL", {}
    for line in text.splitlines():
        if line.startswith("RESULT "):
            parts = line.split()
            status = parts[1] if len(parts) > 1 else "FAIL"
            fields = dict(p.split("=", 1) for p in parts[2:] if "=" in p)
    if code != 0 or status != "PASS":
        tail = [ln for ln in text.splitlines() if ln.strip()]
        return None, f"shot movie returned {status}: {tail[-1] if tail else 'no output'}", {}
    probe, problem = _verify(build, base / build["out"])
    extra = {"frames": int(fields.get("frames", 0) or 0),
             "wall_sec": round(time.monotonic() - started, 1)}
    return probe, problem, extra


def campaign(ctx) -> tuple[str, dict]:
    args = ctx.args
    path = Path(str(getattr(args, "file", "") or "")).expanduser()
    base = path.resolve().parent
    data, problem = load_campaign(path)
    if problem:
        ctx.out.line(problem)
        return "FAIL", {"error": "bad-campaign"}
    builds = data["builds"]
    state_arg = str(getattr(args, "state", "") or "")
    state_path = (base / state_arg) if state_arg else path.with_name(path.stem + ".progress.json")
    state, problem = load_state(state_path)
    if problem:
        ctx.out.line(problem)
        return "FAIL", {"error": "bad-state"}
    only = {s.strip() for s in str(getattr(args, "only", "") or "").split(",") if s.strip()}
    missing = only - {b["id"] for b in builds}
    if missing:
        ctx.out.line(f"--only names build(s) the campaign does not have: {', '.join(sorted(missing))}. Nothing was run.")
        return "FAIL", {"error": "unknown-build"}
    queue = [b for b in builds if not only or b["id"] in only]
    records = state["builds"]
    force = bool(getattr(args, "force", False))
    if bool(getattr(args, "dry_run", False)):
        for build in queue:
            rec = records.get(build["id"]) or {}
            mark = "verified on the record — would skip" if rec.get("status") == "verified" and not force else "would capture"
            ctx.out.line(f"{build['id']}: {mark}")
        ctx.out.line(f"dry run: {len(queue)} build(s) in scope; nothing captured, nothing written.")
        return "INFO", {"builds": len(queue), "dry_run": 1}
    verified = skipped = failed = 0
    for build in queue:
        bid = build["id"]
        rec = records.get(bid) or {}
        if rec.get("status") == "verified" and not force:
            skipped += 1
            ctx.out.line(f"{bid}: skipped — verified on the record ({rec.get('out', '')}).")
            continue
        probe, problem, extra = _attempt(build, base, str(getattr(args, "godot", "") or ""))
        rec = {"status": "failed" if problem else "verified",
               "movie": build["movie"], "out": build["out"],
               "attempts": int(rec.get("attempts", 0)) + 1,
               "updated": datetime.now().isoformat(timespec="seconds"),
               "notes": problem, **extra}
        if probe is not None:
            rec["probe"] = probe
        records[bid] = rec
        save_state(state_path, state)
        if problem:
            failed += 1
            ctx.out.line(f"{bid}: FAILED — {problem}")
        else:
            verified += 1
            ctx.out.line(f"{bid}: verified — {probe['w']}x{probe['h']} fps={probe['fps']} sec={probe['sec']} -> {build['out']}")
    ctx.out.line(f"campaign {data.get('name') or path.stem}: {verified} verified, {skipped} skipped, {failed} failed; record at {state_path}")
    fields = {"builds": len(queue), "verified": verified, "skipped": skipped, "failed": failed}
    return ("FAIL" if failed else "PASS"), fields
