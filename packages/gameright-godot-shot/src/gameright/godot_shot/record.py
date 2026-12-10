"""The record and sweep modes: textsize measurement runs, catalog
movies, the fullmap sweep, and the tutorial captures. Each drives
Godot through the driver module and assembles its evidence —
tables, MP4s, the stitched map, staged frames — afterwards."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

from gameright.core.found import Found, _clip, _missing_root, _rel, _root

from . import pngimg
from .driver import (
    _absent_ref_notes,
    _ensure_imported,
    _log_dir,
    _preflight,
    _run_godot,
    _write_run_log,
)
from .flows import _cfg_from_flow, _flows_by_name, flow_header_error, load_flow
from .images import _bad_png_out
from .imgops import _downscale_exact, _paste, crop_region
from .parse import _float, _int
from .protocol import FLOW_DIR, scan_output

TEXTSIZE_DATA = "tools/data/text-size.json"


def textsize_screen_rows(fdir: Path, dpr: float, skip: list[str]) -> dict[str, list[dict]]:
    """{state: rows sorted smallest first} from a flow's texts dumps."""
    out: dict[str, list[dict]] = {}
    for path in sorted(fdir.glob("[0-9]*.texts.json")):
        stem = path.name[: -len(".texts.json")]
        if "-" not in stem:
            continue  # not an NN-<state> dump: no state to file its rows under
        state = stem.split("-", 1)[1]
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if not isinstance(raw, list):
            continue
        rows = []
        for r in raw:
            if not isinstance(r, dict) or r.get("px") is None:
                continue
            try:
                px = float(r["px"])
            except (TypeError, ValueError):
                continue  # a px that is not a number measures nothing, like the null case
            if any(not isinstance(r.get(k, ""), str) for k in ("text", "path")):
                continue  # a text/path that is not a string cannot be sized or named
            if any(re.search(p, str(r.get("path", ""))) for p in skip):
                continue
            rows.append(dict(r, css=round(px / dpr, 1)))
        out[state] = sorted(rows, key=lambda r: r["css"])
    return out


def textsize_summarize(root_dir: Path, cfg: dict) -> dict:
    """{viewport: {flow/state: {min, text, n, under, ...}}} for a run folder."""
    rep: dict = {}
    allow = cfg.get("allow", {})
    for vp, spec in cfg["viewports"].items():
        dpr = float(spec[2])
        vp_dir = root_dir / vp
        if not vp_dir.is_dir():
            continue
        for fdir in sorted(vp_dir.glob("*")):
            if not fdir.is_dir():
                continue
            for state, rows in textsize_screen_rows(fdir, dpr, cfg.get("skip", [])).items():
                key = f"{fdir.name}/{state}"
                floor = min([float(v) for k, v in allow.items() if re.search(k, key)]
                            or [cfg["min_css"]])
                for r in rows:
                    r["floor"] = min(
                        [float(v) for k, v in allow.items()
                         if re.search(k, "%s %s" % (key, r.get("path", "")))] or [floor]
                    )
                if rows:
                    rep.setdefault(vp, {})[key] = {
                        "min": rows[0]["css"],
                        "text": rows[0].get("text", "")[:40].replace("\n", " "),
                        "path": rows[0].get("path", "")[-60:],
                        "n": len(rows),
                        "floor": min(r["floor"] for r in rows),
                        "allow": min(r["floor"] for r in rows) < cfg["min_css"],
                        "under": sum(1 for r in rows if r["css"] < r["floor"]),
                    }
    return rep


def textsize_cover_share(doc: dict) -> float:
    """Share of the viewport under the union of the cover rects."""
    w, h = int(doc["vp"][0]), int(doc["vp"][1])
    grid = bytearray(w * h)
    covered = 0
    for rect in doc["rects"]:
        x, y, rw, rh = (int(v) for v in rect[:4])
        for yy in range(max(0, y), min(h, y + rh)):
            base = yy * w
            for xx in range(max(0, x), min(w, x + rw)):
                if not grid[base + xx]:
                    grid[base + xx] = 1
                    covered += 1
    return round(covered / (w * h), 3) if w * h else 0.0


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def textsize_config_error(cfg: dict) -> str:
    """'' when the config carries everything the textsize paths lean
    on — a "viewports" object of [width, height, dpr] specs, a
    numeric "min_css" floor, an "allow" object of numeric floors
    keyed by usable patterns, a "skip" list of usable patterns, and
    "flows"/"gate" lists of names — else the plain-words problem
    with the first gap. Checked up front so a config missing or
    mistyping them refuses instead of crashing mid-run."""
    vps = cfg.get("viewports")
    if vps is None:
        return ('no "viewports": textsize needs a "viewports" object '
                'mapping each viewport name to its [width, height, dpr] spec')
    if not isinstance(vps, dict):
        return ('"viewports" is not an object: it maps each viewport '
                'name to its [width, height, dpr] spec')
    for name, spec in vps.items():
        if (not isinstance(spec, (list, tuple)) or len(spec) != 3
                or not all(_is_number(v) for v in spec)):
            return (f"viewport {name!r} is {spec!r}, not a "
                    "[width, height, dpr] spec: three numbers — the "
                    "viewport's width and height in pixels, then its "
                    "device pixel ratio")
    min_css = cfg.get("min_css")
    if min_css is None:
        return ('no "min_css": textsize needs the smallest text size '
                'it may pass, in CSS pixels, given as a number')
    if not _is_number(min_css):
        return (f'"min_css" is {min_css!r}, not a number: the smallest '
                'text size textsize may pass, in CSS pixels')
    allow = cfg.get("allow", {})
    if not isinstance(allow, dict):
        return ('"allow" is not an object: it maps each screen pattern '
                'to the smallest text size allowed there, as a number')
    for pattern, floor in allow.items():
        if not _is_number(floor):
            return (f'"allow" entry {pattern!r} is {floor!r}, not a number: '
                    'the smallest text size allowed on the screens the '
                    'pattern matches, in CSS pixels')
        try:
            re.compile(str(pattern))
        except re.error:
            return (f'"allow" key {pattern!r} is not a usable pattern: '
                    'allow keys are matched against "flow/state" screen '
                    'names as regular expressions')
    skip = cfg.get("skip", [])
    if (not isinstance(skip, list)
            or any(not isinstance(p, str) for p in skip)):
        return ('"skip" is not a list of patterns: it lists the text '
                'paths textsize ignores, each one a regular expression')
    for pattern in skip:
        try:
            re.compile(pattern)
        except re.error:
            return (f'"skip" entry {pattern!r} is not a usable pattern: '
                    'skip entries are matched against text paths as '
                    'regular expressions')
    for section, what in (("flows", "the flows textsize runs"),
                          ("gate", "the viewports the gate verdict applies to")):
        entries = cfg.get(section, [])
        if (not isinstance(entries, list)
                or any(not isinstance(e, str) for e in entries)):
            return (f'"{section}" is not a list of names: it lists {what}')
    return ""


def textsize_cover_error(cfg: dict) -> str:
    """'' when "cover" is an object whose every key is in
    "flow/state" form and every value a numeric share, else the
    plain-words problem with the first gap. Cover entries map
    "flow/state" to the largest share of the screen that screen's
    text may cover; a key without the slash names no screen, so
    its limit could never be applied, and a non-numeric share
    could never be compared — refuse both up front instead of
    crashing (or silently matching nothing) mid-run."""
    cover = cfg.get("cover", {})
    if not isinstance(cover, dict):
        return ('"cover" is not an object: it maps each "flow/state" to '
                'the largest share of the screen that screen\'s text '
                'may cover, as a number')
    for key, share in cover.items():
        flow, sep, state = str(key).partition("/")
        if not sep or not flow or not state:
            return (f"cover key {key!r} is not \"flow/state\": cover entries are "
                    "\"flow/state\": share — a flow name, a slash, then a state "
                    "name, mapped to the largest share of the screen that "
                    "screen's text may cover")
        if not _is_number(share):
            return (f"cover entry {key!r} is {share!r}, not a number: "
                    "the largest share of the screen that screen's text "
                    "may cover, as a number such as 0.25")
    return ""


def _cover_doc_usable(doc) -> bool:
    """A cover dump carries a "vp" [width, height] and "rects" of
    [x, y, w, h] numbers — the two things textsize_cover_share leans
    on. Anything else (a bare value, a dump missing either) has no
    share to measure."""
    if not isinstance(doc, dict):
        return False
    vp = doc.get("vp")
    if (not isinstance(vp, (list, tuple)) or len(vp) < 2
            or not all(_is_number(v) for v in vp[:2])):
        return False
    rects = doc.get("rects")
    if not isinstance(rects, list):
        return False
    return all(
        isinstance(r, (list, tuple)) and len(r) >= 4
        and all(_is_number(v) for v in r[:4])
        for r in rects)


def textsize_covers(root_dir: Path, cfg: dict, vps: list[str]) -> dict:
    """{viewport: {flow/state: share}} for the screens cfg names."""
    out: dict = {}
    for vp in vps:
        for key in cfg.get("cover", {}):
            flow, state = key.split("/", 1)
            hits = sorted((root_dir / vp / flow).glob("[0-9]*-%s.cover.json" % state))
            if hits:
                try:
                    doc = json.loads(hits[-1].read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if not _cover_doc_usable(doc):
                    continue  # no viewport/rects to measure a share from
                out.setdefault(vp, {})[key] = textsize_cover_share(doc)
    return out


def textsize_table(rep: dict, old: dict | None, vps: list[str]) -> list[str]:
    lines = []
    for vp in vps:
        for key, r in sorted(rep.get(vp, {}).items(), key=lambda kv: kv[1]["min"]):
            was = (old or {}).get(vp, {}).get(key)
            lines.append(
                "%-8s %-44s min %5.1f%s  under=%d%s  \"%s\"" % (
                    vp, key, r["min"],
                    ("  (was %.1f)" % was["min"]) if was else "",
                    r["under"],
                    ("  floor=%g" % r["floor"]) if r.get("allow") else "",
                    r["text"],
                )
            )
    return lines


def build_textsize(root: Path, cfg: dict, rep: dict, cov: dict, *,
                   vps: list[str], gate: bool, run_errors: list[str],
                   old: dict | None = None) -> Found:
    """The verdict over a summarized run (pure)."""
    lines = [f"# shot textsize: min_css={cfg['min_css']:g} viewports={','.join(vps)}"]
    lines += textsize_table(rep, old, vps)
    gated = [v for v in vps if v in cfg.get("gate", [])]
    under = sum(r["under"] for v in gated for r in rep.get(v, {}).values())
    over = [
        "%s %s cover %.3f > %.3f" % (v, k, c, cfg["cover"][k])
        for v in gated for k, c in cov.get(v, {}).items() if c > cfg["cover"][k]
    ]
    for v in vps:
        for k, c in cov.get(v, {}).items():
            lines.append("%-8s %-44s cover %.3f%s" % (
                v, k, c, ("  (max %.3f)" % cfg["cover"][k]) if v in gated else ""))
    lines += over
    lines += [f"run error: {e}" for e in run_errors]
    if run_errors or (gate and (under or over)):
        status = "FAIL"
    elif under or over:
        status = "INFO"
    else:
        status = "PASS"
    screens = sum(len(v) for v in rep.values())
    pool = gated or vps
    smallest = min((r["min"] for v in pool for r in rep.get(v, {}).values()), default=None)
    return Found(
        lines=lines, status=status,
        fields={"screens": screens, "under": under, "over_cover": len(over),
                "smallest": smallest if smallest is not None else -1, "found": 1},
    )


def textsize(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the textsize check")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    cfg_path = root / TEXTSIZE_DATA
    if not cfg_path.is_file():
        ctx.out.line(f"No {_rel(root, cfg_path)} under this root.")
        ctx.out.line("Textsize reads its screens, viewports and floors from that file; "
                     "a tree without it has no text-size contract to check.")
        return "INFO", {"found": 0}
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        # Present but unreadable is not absent: the flows survey
        # counts such files as unreadable rather than reporting
        # found=0, and so does this check.
        ctx.out.line(f"{_rel(root, cfg_path)} is not readable JSON.")
        return "FAIL", {"found": 1, "unreadable": 1}
    if not isinstance(cfg, dict):
        ctx.out.line(f"{_rel(root, cfg_path)} is not a JSON object.")
        ctx.out.line("Textsize reads its screens, viewports and floors from an "
                     "object in that file; a bare value has no text-size "
                     "contract to check.")
        return "FAIL", {"found": 1, "unreadable": 1}
    # Refusals below (a bad --min, a config or cover that fails
    # validation, an unknown viewport or flow, a named flow whose
    # header is bad) are FAIL, like this command's unreadable-config
    # refusal above and every sibling shot refusal: the user named
    # the thing and it cannot be used, so a driver chaining on the
    # exit code must not proceed as if a check had run. Only the
    # absent-config answer above stays INFO — nothing was named
    # against state that does not exist. (Round-17 audit F1.)
    min_override, err = _float(getattr(args, "min", ""), 0.0)
    if err:
        ctx.out.line(f"Bad --min: {err}.")
        return "FAIL", {"found": 0}
    if min_override > 0:
        cfg["min_css"] = min_override
    cfg_err = textsize_config_error(cfg)
    if cfg_err:
        ctx.out.line(f"Bad config in {_rel(root, cfg_path)}: {cfg_err}.")
        return "FAIL", {"found": 0}
    cover_err = textsize_cover_error(cfg)
    if cover_err:
        ctx.out.line(f"Bad cover in {_rel(root, cfg_path)}: {cover_err}.")
        return "FAIL", {"found": 0}
    gate = bool(getattr(args, "gate", False))
    vps = [v for v in str(getattr(args, "viewport", "") or "").split(",") if v] or (
        list(cfg.get("gate", [])) if gate else list(cfg["viewports"]))
    flows = [f for f in str(getattr(args, "flow", "") or "").split(",") if f] or list(cfg.get("flows", []))
    known = _flows_by_name(root)
    unknown = [v for v in vps if v not in cfg["viewports"]] + [f for f in flows if f not in known]
    if unknown:
        ctx.out.line("Unknown viewport or flow: " + ", ".join(unknown) + ".")
        return "FAIL", {"found": 0}
    src = str(getattr(args, "from_dir", "") or "")
    out_arg = getattr(args, "out", None)
    out = (Path(src).expanduser() if src else
           Path(str(out_arg)).expanduser() if out_arg else _log_dir(ctx, root) / ".." / "textsize" / "run")
    out = Path(os.path.normpath(out))
    run_errors: list[str] = []
    if not src:
        for name in flows:
            header_err = flow_header_error(known[name])
            if header_err:
                ctx.out.line(f"Bad flow in {FLOW_DIR}/{name}.json: {header_err}.")
                return "FAIL", {"found": 0}
        binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
        if blocked is not None:
            ctx.out.extend(blocked.lines)
            return blocked.status, blocked.fields
        timeout = int(getattr(args, "timeout", 300) or 300)
        _ensure_imported(root, binary, timeout)
        for note in _absent_ref_notes(root):
            ctx.out.line(note)
        for vp in vps:
            w, h, dpr = cfg["viewports"][vp]
            for name in flows:
                fdir = out / vp / name
                shutil.rmtree(fdir, ignore_errors=True)
                fdir.mkdir(parents=True, exist_ok=True)
                flow_path = root / FLOW_DIR / f"{name}.json"
                cfg_run = _cfg_from_flow(known[name])
                cfg_run.width, cfg_run.height = int(w * float(dpr)), int(h * float(dpr))
                cfg_run.texts = True
                cfg_run.dpr = float(dpr)
                cfg_run.steps = str(flow_path)
                cfg_run.frames_dir = str(fdir)
                outcome = _run_godot(root, binary, fdir / "last.png", cfg_run, timeout)
                if outcome.status != "PASS":
                    run_errors.append(f"{vp} {name}: {outcome.status}")
    rep = textsize_summarize(out, cfg)
    cov = textsize_covers(out, cfg, vps)
    compare = str(getattr(args, "compare", "") or "")
    old = textsize_summarize(Path(compare).expanduser(), cfg) if compare else None
    found = build_textsize(root, cfg, rep, cov, vps=vps, gate=gate,
                           run_errors=run_errors, old=old)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps({"min_css": cfg["min_css"], "screens": rep, "cover": cov}, indent=1) + "\n",
        encoding="utf-8",
    )
    ctx.out.extend(found.lines)
    ctx.out.line(f"report: {out / 'report.json'}")
    return found.status, found.fields


MOVIE_DATA = "tools/data/movies.json"


MOVIE_HEADER = ("scene", "hud", "show", "zoom", "settle_ms", "seed", "floor", "px", "pz")


_MARK_RE = re.compile(r"SHOT: mark name=(\S+) frame=(\d+)")


def movie_state_flow(flow: dict, state: str) -> dict | None:
    """The flow cut after its top-level shot named `state`: earlier
    shots and their text asserts are dropped, setup steps stay."""
    steps = flow.get("steps", [])
    idx = next((i for i, s in enumerate(steps)
                if isinstance(s, dict) and s.get("op") == "shot" and s.get("name") == state), -1)
    if idx < 0:
        return None
    keep = [s for s in steps[:idx]
            if not (isinstance(s, dict) and s.get("op") in ("shot", "assert_texts"))]
    keep.append(steps[idx])
    return {**{k: v for k, v in flow.items() if k != "steps"}, "steps": keep}


def movie_scenario_flow(root: Path, sc: dict, flows: dict[str, dict]) -> tuple[dict, str]:
    """Header keys + setup steps of a scenario; ({}, error) on trouble."""
    if sc.get("flow"):
        base = flows.get(str(sc["flow"]))
        if base is None:
            return {}, f"scenario flow {sc['flow']!r} is not in {FLOW_DIR}"
        cut = movie_state_flow(base, str(sc.get("state", "")))
        if cut is None:
            return {}, f"flow {sc['flow']} has no state {sc.get('state')!r}"
        return ({**{k: cut[k] for k in MOVIE_HEADER if k in cut},
                 "steps": cut["steps"][:-1] + list(sc.get("steps", []))}, "")
    return ({**{k: sc[k] for k in MOVIE_HEADER if k in sc},
             "steps": list(sc.get("steps", []))}, "")


def movie_compose(data: dict, name: str, root: Path, flows: dict[str, dict]) -> tuple[dict, str]:
    """One shot flow for a movie: scenario setup, mark start, timeline,
    mark end, a closing still. ({}, error) on trouble."""
    mv = data.get("movies", {}).get(name)
    if mv is None:
        have = ", ".join(sorted(data.get("movies", {})))
        return {}, f"no movie {name!r} (have: {have})"
    sc = data.get("scenarios", {}).get(mv.get("scenario", ""))
    if sc is None:
        return {}, f"movie {name}: no scenario {mv.get('scenario')!r}"
    base, err = movie_scenario_flow(root, sc, flows)
    if err:
        return {}, f"movie {name}: {err}"
    head = {**{k: v for k, v in base.items() if k != "steps"},
            **{k: mv[k] for k in MOVIE_HEADER if k in mv}}
    fps = int(mv.get("fps", 30))
    return ({
        "about": f"movie {name}: {mv.get('about', '')}",
        **head,
        "width": int(mv.get("width", 1280)),
        "height": int(mv.get("height", 720)),
        "fixed_fps": fps,
        "steps": base["steps"] + [{"op": "mark", "name": "start"}]
        + list(mv.get("timeline", []))
        + [{"op": "mark", "name": "end"}, {"op": "shot", "name": "end"}],
    }, "")


def movie_marks(lines: list[str]) -> dict[str, int]:
    """{mark name: frame} from a shot run's SHOT: mark lines."""
    out: dict[str, int] = {}
    for ln in lines:
        m = _MARK_RE.search(ln)
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


MEDIA_MISSING = (
    "shot movie encoding needs gameright-media: "
    'pip install "gameright-godot-shot[movie]" (or pip install gameright-media)'
)


def _media_clip():
    """gameright-media's clip module, or None when that toolset is not
    installed. The movie encode reaches it lazily — godot-shot
    declares gameright-media only as its optional `movie` extra (see
    its pyproject), never a hard dependency: without it the group
    works and only a movie encode cannot run, so the encode door
    refuses plainly instead of dying on the import."""
    try:
        from gameright.media import clip
    except ImportError:
        return None
    return clip


def movie_cut(raw: Path, at: dict[str, int], fps: int, out: Path,
              size: tuple[int, int] = (0, 0)) -> tuple[int, int, str]:
    """Encode raw/f%08d.png from the start mark to the end mark;
    (first frame, count, error)."""
    media_clip = _media_clip()
    if media_clip is None:
        return 0, 0, MEDIA_MISSING

    have = _raw_frame_numbers(raw)
    if not have:
        return 0, 0, f"movie maker wrote no frames in {raw}"
    first = max(have[0], min(at.get("start", have[0]), have[-1]))
    last = max(first, min(at.get("end", have[-1]), have[-1]))
    try:
        media_clip.encode_seq(raw / "f%08d.png", fps, first, last - first + 1, out, size)
    except media_clip.ClipError as exc:
        return 0, 0, str(exc)
    return first, last - first + 1, ""


def movie_catalog_error(data: dict) -> str:
    """'' when every catalog section present carries the shape its
    readers walk — "movies"/"scenarios"/"views" are objects whose
    entries are objects, "sets" is an object whose entries are lists
    of names, and the fields the compose path consumes carry their
    types (a movie's fps/width/height and the header numbers a
    movie or scenario may set are whole numbers; a movie's
    "timeline" and a scenario's "steps" are lists) — else the
    plain-words problem with the first gap. Checked at the load so
    a wrong-typed section or field refuses instead of crashing the
    list or the compose further down. The whole-number check is
    int()'s own acceptance (see parse._int): numeric strings
    parse, as they always have through the compose."""
    for section in ("movies", "scenarios", "views"):
        if section not in data:
            continue
        entries = data[section]
        if not isinstance(entries, dict):
            return (f'"{section}" is not an object: it maps each '
                    "name to its entry object")
        for name, entry in entries.items():
            if not isinstance(entry, dict):
                return f'"{section}" entry {name!r} is not an object'
    if "sets" in data:
        sets = data["sets"]
        if not isinstance(sets, dict):
            return ('"sets" is not an object: it maps each set name '
                    "to its list of view names")
        for name, entry in sets.items():
            if (not isinstance(entry, list)
                    or any(not isinstance(v, str) for v in entry)):
                return f'"sets" entry {name!r} is not a list of view names'
    for name, entry in data.get("movies", {}).items():
        for key in ("fps", "width", "height", "settle_ms", "seed", "floor"):
            if key not in entry:
                continue
            _num, err = _int(entry[key], 0)
            if entry[key] is None or err:
                return (f'"movies" entry {name!r}: "{key}" is '
                        f'{entry[key]!r}, not a whole number')
        if "timeline" in entry and not isinstance(entry["timeline"], list):
            return (f'"movies" entry {name!r}: "timeline" is not a list: '
                    "it is the movie's steps, in order")
    for name, entry in data.get("scenarios", {}).items():
        for key in ("settle_ms", "seed", "floor"):
            if key not in entry:
                continue
            _num, err = _int(entry[key], 0)
            if entry[key] is None or err:
                return (f'"scenarios" entry {name!r}: "{key}" is '
                        f'{entry[key]!r}, not a whole number')
        if "steps" in entry and not isinstance(entry["steps"], list):
            return (f'"scenarios" entry {name!r}: "steps" is not a list: '
                    "it is the scenario's setup steps, in order")
    return ""


def build_movie_list(data: dict) -> list[str]:
    lines = []
    for n, m in data.get("movies", {}).items():
        lines.append(f"movie {n} | {m.get('scenario')} | {m.get('about', '')}")
    for n, s in data.get("scenarios", {}).items():
        lines.append(f"scenario {n} | {s.get('about', '') or '%s@%s' % (s.get('flow'), s.get('state'))}")
    for n, v in data.get("views", {}).items():
        lines.append(f"view {n} | {v.get('about', '')}")
    for n, v in data.get("sets", {}).items():
        lines.append(f"set {n} | {', '.join(v)}")
    return lines


def _movie_verdict_reasons(outcome) -> list[str]:
    """Why a movie run's verdict is not a clean PASS, in plain words
    (pure). The cut gate reports these rather than blaming the
    marks: the error lines the verdict counted (the first quoted),
    a closing still that never landed, a non-zero exit, a timeout.
    Empty when the verdict passed — then only the marks can have
    stopped the cut."""
    fields = outcome.fields
    reasons: list[str] = []
    errors = int(fields.get("errors", 0) or 0)
    if errors:
        _shots, err_lines = scan_output(outcome.output)
        first = _clip(err_lines[0]) if err_lines else ""
        reasons.append(
            f"{errors} error line(s) in the run output"
            + (f"; first: {first}" if first else ""))
    if fields.get("band") == "fail":
        reasons.append("the closing still (end.png) is missing or not a readable PNG")
    rc = fields.get("rc")
    if rc not in (0, None):
        if rc == -1:
            reasons.append("godot did not finish inside the timeout; the run was stopped")
        else:
            reasons.append(f"godot exited with code {rc}")
    if not reasons and outcome.status != "PASS":
        reasons.append(f"the run's verdict is {outcome.status}")
    return reasons


def _movie_marks_line(at: dict[str, int]) -> str:
    """The marks' true state, in plain words: which of the composed
    flow's start/end marks the run printed, and at which frames. A
    recording that reached its end mark is never reported as
    missing it (#230)."""
    seen = [f"{name} mark at frame {at[name]}"
            for name in ("start", "end") if name in at]
    if len(seen) == 2:
        return ("marks: " + " and ".join(seen)
                + " — the recording ran to its end mark.")
    if seen:
        missing = "end" if "end" not in at else "start"
        return (f"marks: {seen[0]}; the {missing} mark was never printed"
                " — the recording is incomplete.")
    return ("marks: neither the start nor the end mark was printed"
            " — the recording is incomplete.")


def _raw_frame_numbers(raw: Path) -> list[int]:
    """The frame numbers movie maker wrote into the raw folder."""
    return sorted(int(p.stem[1:]) for p in raw.glob("f[0-9]*.png")
                  if p.stem[1:].isdigit())


def movie(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the movie catalog")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    data_path = root / MOVIE_DATA
    if not data_path.is_file():
        ctx.out.line(f"No {_rel(root, data_path)} under this root.")
        ctx.out.line("Movies are catalogued in tools/data/movies.json "
                     "(movies, scenarios, views, sets); this tree has none.")
        return "INFO", {"found": 0}
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        # Present but unreadable is not absent (the flows survey's
        # unreadable count is the model): report the file as found
        # and unreadable, never as found=0.
        ctx.out.line(f"{_rel(root, data_path)} is not readable JSON.")
        return "FAIL", {"found": 1, "unreadable": 1}
    if not isinstance(data, dict):
        ctx.out.line(f"{_rel(root, data_path)} is not a JSON object.")
        ctx.out.line("Movies are catalogued in that file as an object "
                     "(movies, scenarios, views, sets); a bare value has "
                     "no catalog to read.")
        return "FAIL", {"found": 1, "unreadable": 1}
    cat_err = movie_catalog_error(data)
    if cat_err:
        ctx.out.line(f"Bad catalog in {_rel(root, data_path)}: {cat_err}.")
        return "FAIL", {"found": 1, "unreadable": 1}
    name = str(getattr(args, "name", "") or "")
    if bool(getattr(args, "list", False)) or not name:
        lines = build_movie_list(data)
        ctx.out.line(f"# shot movie: {len(data.get('movies', {}))} movie(s) in {_rel(root, data_path)}")
        ctx.out.extend(lines)
        return "PASS", {"movies": len(data.get("movies", {})), "found": 1}
    flows = _flows_by_name(root)
    flow, err = movie_compose(data, name, root, flows)
    if err:
        # A named movie that cannot be composed is a refusal, not a
        # survey answer: FAIL, like this command's bad-catalog
        # refusal above and `shot flow` on a missing flow.
        # (Round-17 audit F1.)
        ctx.out.line(f"Cannot compose movie: {err}.")
        return "FAIL", {"found": 0}
    header_err = flow_header_error(flow)
    if header_err:
        # The catalog's own fields are checked at the load; a bad
        # number can still ride in from the flow a scenario cuts,
        # whose header the composed flow inherits.
        ctx.out.line(f"Cannot compose movie: composed flow header {header_err}.")
        return "FAIL", {"found": 0}
    if bool(getattr(args, "dry_run", False)):
        ctx.out.line(f"# shot movie {name}: composed flow (dry run, nothing recorded)")
        for ln in json.dumps(flow, indent=1).splitlines():
            ctx.out.line(ln)
        return "INFO", {"movie": name, "steps": len(flow["steps"]), "found": 1}
    game_arg = str(getattr(args, "game", "") or "")
    game = Path(game_arg).expanduser() if game_arg else root
    binary, blocked = _preflight(game, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    if shutil.which("ffmpeg") is None:
        ctx.out.line("ffmpeg is not on PATH; the recorded frames cannot be encoded without it.")
        ctx.out.line("It is a declared, required dependency (deps.toml); run `gameright prove deps`.")
        return "FAIL", {"found": 0}
    if _media_clip() is None:
        ctx.out.line("gameright-media is not installed; the recorded frames cannot be encoded without it.")
        ctx.out.line(
            "Shot movie encoding needs gameright-media: "
            'pip install "gameright-godot-shot[movie]" (or pip install gameright-media).'
        )
        return "FAIL", {"found": 0}
    log_dir_arg = getattr(args, "log_dir", None)
    log_base = Path(str(log_dir_arg)).expanduser() if log_dir_arg else root / "_logs" / "movie"
    out_arg = getattr(args, "out", None)
    out = Path(str(out_arg)).expanduser() if out_arg else log_base / name / f"{name}.mp4"
    if not out.is_absolute():
        out = root / out
    work = out.parent
    work.mkdir(parents=True, exist_ok=True)
    (work / "movie-flow.json").write_text(json.dumps(flow, indent=1) + "\n", encoding="utf-8")
    raw = work / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    raw.mkdir(parents=True)
    cfg = _cfg_from_flow(flow)
    show_arg = getattr(args, "show", None)
    show_arg = -1 if show_arg is None else int(show_arg)
    if show_arg not in (-1, 0, 1):
        ctx.out.line(f"Bad --show: {show_arg} is not 0 or 1. "
                     "1 presents the game window while recording, 0 keeps it hidden.")
        return "FAIL", {"movie": name, "found": 0}
    if show_arg >= 0:
        # An explicit --show beats the catalog's own show value;
        # -1 (not asked) leaves the composed flow's value standing.
        cfg.show = show_arg
    cfg.steps = str(work / "movie-flow.json")
    cfg.frames_dir = str(work)
    cfg.movie = str(raw / "f.png")
    timeout = int(getattr(args, "timeout", 1800) or 1800)
    _ensure_imported(game, binary, timeout)
    ref_notes = _absent_ref_notes(game)
    outcome = _run_godot(game, binary, work / "end.png", cfg, timeout)
    at = movie_marks(outcome.output.splitlines())
    lines = [f"# shot movie: {name} scenario={data['movies'][name].get('scenario')} game={game}"]
    lines += ref_notes
    lines += outcome.lines
    lenient = bool(getattr(args, "lenient", False))
    end_reached = "end" in at
    over_failure = False
    if outcome.status != "PASS" or not end_reached:
        reasons = _movie_verdict_reasons(outcome)
        if lenient and end_reached and outcome.status != "PASS":
            # --lenient (#233): the recording is complete; only the
            # verdict stands in the way. Cut anyway, with the
            # failures stated in the output and the result — the
            # clip never poses as a clean PASS.
            lines.append(
                "--lenient: cutting the clip anyway, over the failed verdict: "
                + "; ".join(reasons) + ".")
            over_failure = True
        else:
            # A refused cut says what actually stopped it (#230):
            # the verdict's real reasons, and the marks' true
            # state — never a missed end mark that was reached.
            if outcome.status != "PASS":
                lines.append(
                    f"no clip was cut: the run's verdict is {outcome.status}: "
                    + "; ".join(reasons) + ".")
            else:
                lines.append(
                    "no clip was cut: the run passed its verdict, but the "
                    "recording never reached its end mark.")
            lines.append(_movie_marks_line(at))
            kept = _raw_frame_numbers(raw)
            if kept:
                hint = ("re-run with --lenient to cut over the failed verdict, or "
                        "re-encode the frames with gameright-media's clip tools"
                        if outcome.status != "PASS" and end_reached else
                        "re-encode the frames with gameright-media's clip tools")
                lines.append(
                    f"raw frames kept: {len(kept)} frame(s) in {_rel(root, raw)}"
                    f" — the footage is not lost: {hint}.")
            else:
                lines.append("no raw frames were written; there is no footage to recover.")
            ctx.out.extend(lines)
            fields = dict(outcome.fields)
            fields["movie"] = name
            fields["raw_frames"] = len(kept)
            _write_run_log(root, log_base, lines, "FAIL", fields)
            return "FAIL", fields
    first, count, cut_err = movie_cut(
        raw, at, int(flow["fixed_fps"]), out, (int(flow["width"]), int(flow["height"])))
    if cut_err:
        lines.append(f"cut failed: {cut_err}")
        ctx.out.extend(lines)
        return "FAIL", {"movie": name, "found": 1}
    if not bool(getattr(args, "keep_raw", False)):
        shutil.rmtree(raw, ignore_errors=True)
    info_line = ""
    try:
        from gameright.media import clip as media_clip

        got = media_clip.info(out)
        info_line = f"clip: {_rel(root, out)} {got['w']}x{got['h']} fps={got['fps']} sec={got['sec']} mb={got['mb']}"
    except Exception as exc:  # ffprobe trouble is reported, not fatal
        info_line = f"clip: {_rel(root, out)} (ffprobe could not read it back: {exc})"
    lines.append(f"frames {first}..{first + count - 1} ({count}) -> {out}")
    lines.append(info_line)
    ctx.out.extend(lines)
    if over_failure:
        # The clip exists, but the run's verdict stands: the result
        # stays FAIL and carries the failures the cut was made over.
        fields = {"movie": name, "out": str(out), "frames": count, "found": 1,
                  "lenient": 1, "verdict": outcome.status,
                  "errors": int(outcome.fields.get("errors", 0) or 0)}
        _write_run_log(root, log_base, lines, "FAIL", fields)
        ctx.out.line(f"run log: {_rel(root, log_base)} (read it back with `gameright look summary movie`)")
        return "FAIL", fields
    fields = {"movie": name, "out": str(out), "frames": count, "found": 1}
    _write_run_log(root, log_base, lines, "PASS", fields)
    ctx.out.line(f"run log: {_rel(root, log_base)} (read it back with `gameright look summary movie`)")
    return "PASS", fields


def stitch_full_map(tiles_dir: Path, png: Path, max_px: int, keep: bool) -> dict:
    """Stitch a sweep's tiles into one map PNG (the demo's stitch).

    Reads tiles_dir/sweep.json (ppu, sinp, tile size, crop margins,
    floor extent, per-tile world positions) and tiles_dir/tiles/*.png.
    Returns the run's facts, including seam quality between neighbours.
    Raises ValueError with a plain message on a bad sweep.
    """
    meta_path = tiles_dir / "sweep.json"
    if not meta_path.is_file():
        raise ValueError(f"no sweep.json in {tiles_dir}: the game's sweep op did not run")
    import math

    d = json.loads(meta_path.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ValueError(f"sweep.json in {tiles_dir} is not a JSON object: "
                         "the game's sweep op writes its facts as one")
    missing = [k for k in ("ppu", "sinp", "tile_w", "tile_h", "crop_x",
                           "crop_y", "w", "h", "x0", "z0", "cols", "rows",
                           "tiles") if k not in d]
    if missing:
        raise ValueError(
            f"sweep.json in {tiles_dir} is missing "
            f"{', '.join(repr(k) for k in missing)}: the sweep looks "
            "stale or partial; re-run the game's sweep op")
    if not isinstance(d["tiles"], list) or any(
            not isinstance(t, dict)
            or any(k not in t for k in ("px", "pz", "ux", "uy", "file", "r", "c"))
            for t in d["tiles"]):
        raise ValueError(
            f"sweep.json in {tiles_dir} has a tile entry missing one of "
            "px, pz, ux, uy, file, r, c: the sweep looks stale or "
            "partial; re-run the game's sweep op")
    ppu, sp = d["ppu"], d["sinp"]
    tw, th, mx, my = d["tile_w"], d["tile_h"], d["crop_x"], d["crop_y"]
    cw, ch = math.ceil(d["w"] * ppu), math.ceil(d["h"] * sp * ppu)
    f = 1
    while max_px > 0 and max(cw, ch) // f > max_px:
        f *= 2
    out_w, out_h = -(-cw // f), -(-ch // f)
    canvas = bytearray(bytes((10, 10, 10, 255)) * (out_w * out_h))
    place: dict[tuple[int, int], tuple[int, int, Path]] = {}
    resid = 0.0
    for t in d["tiles"]:
        fx = (t["px"] - d["x0"]) * ppu - t["ux"]
        fy = (t["pz"] - d["z0"]) * sp * ppu - t["uy"]
        resid = max(resid, abs(fx - round(fx)), abs(fy - round(fy)))
        ox, oy = round(fx), round(fy)
        tile_path = tiles_dir / "tiles" / t["file"]
        place[(t["r"], t["c"])] = (ox, oy, tile_path)
        left = 0 if t["c"] == 0 else mx
        right = tw if t["c"] == d["cols"] - 1 else tw - mx
        top = 0 if t["r"] == 0 else my
        bot = th if t["r"] == d["rows"] - 1 else th - my
        try:
            tile = pngimg.read(tile_path)
        except pngimg.PngError as exc:
            raise ValueError(f"tile {t['file']} is not readable: {exc}") from exc
        piece = crop_region(tile, (left, top, right - left, bot - top))
        if f > 1:
            piece = _downscale_exact(piece, f)
        _paste(canvas, out_w, piece, (ox + left) // f, (oy + top) // f, alpha=False)
    # Seam quality: mean |delta| over the overlap strip of each
    # neighbour pair, and how many pixels moved by more than 24.
    means: list[float] = []
    bad_px = 0
    cache: dict[Path, pngimg.Image] = {}

    def tile_at(p: Path) -> pngimg.Image:
        if p not in cache:
            cache[p] = pngimg.read(p)
        return cache[p]

    for (r, c), (ox, oy, fa) in place.items():
        for dr, dc in ((0, 1), (1, 0)):
            nb = place.get((r + dr, c + dc))
            if nb is None:
                continue
            x0, y0 = max(ox, nb[0]), max(oy, nb[1])
            x1, y1 = min(ox, nb[0]) + tw, min(oy, nb[1]) + th
            if dc:
                x0, x1 = max(x0, ox + tw - mx - 32), min(x1, ox + tw - mx + 32)
            else:
                y0, y1 = max(y0, oy + th - my - 32), min(y1, oy + th - my + 32)
            if x1 <= x0 or y1 <= y0:
                continue
            ia, ib = tile_at(fa), tile_at(nb[2])
            total = 0
            count = 0
            pair_bad = 0
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    pa = ia.pixel(xx - ox, yy - oy)
                    pb = ib.pixel(xx - nb[0], yy - nb[1])
                    delta = max(abs(pa[k] - pb[k]) for k in range(3))
                    total += delta
                    count += 1
                    if delta > 24:
                        pair_bad += 1
            if count:
                means.append(total / count)
                bad_px += pair_bad
    png.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(png, pngimg.Image(out_w, out_h, bytes(canvas)))
    if not keep:
        shutil.rmtree(tiles_dir, ignore_errors=True)
    return {
        "tiles": len(d["tiles"]), "full": (cw, ch), "out": (out_w, out_h),
        "ppu": ppu, "reduce": f, "offset_resid": round(resid, 3),
        "seam_pairs": len(means),
        "seam_mean_diff": round(sum(means) / max(1, len(means)), 3),
        "seam_worst_pair": round(max(means, default=0.0), 3),
        "seam_pairs_over_4": sum(1 for m in means if m > 4),
        "seam_bad_px": bad_px,
    }


def fullmap(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    seed_arg = getattr(args, "seed", None)
    if seed_arg is not None and int(seed_arg) < 1:
        # max(1, ...) silently relabelled --seed -5 as seed 1 (the
        # capture refusal is the model): refuse instead.
        ctx.out.line(f"Bad --seed: {seed_arg} is not a positive whole number. Seeds are 1-based.")
        return "FAIL", {"found": 0}
    seed = int(seed_arg) if seed_arg is not None else 42
    floor_arg = getattr(args, "floor", None)
    if floor_arg is not None and int(floor_arg) < 1:
        ctx.out.line(f"Bad --floor: {floor_arg} is not a positive whole number. Floors are 1-based.")
        return "FAIL", {"found": 0}
    floor_n = int(floor_arg) if floor_arg is not None else 1
    zoom_v, zoom_err = _float(getattr(args, "zoom", ""), 1.0)
    if zoom_err:
        # A bad --zoom is a refusal: FAIL, like this command's bad
        # --seed/--floor refusals above. (Round-17 audit F1.)
        ctx.out.line(f"Bad --zoom: {zoom_err}.")
        return "FAIL", {"found": 0}
    max_px = int(getattr(args, "max_px", 8192) or 0)
    keep = bool(getattr(args, "keep_tiles", False))
    log_dir = _log_dir(ctx, root)
    stem = f"fullmap-s{seed}-f{floor_n}"
    out_arg = getattr(args, "out", None)
    out_png = Path(str(out_arg)).expanduser() if out_arg else log_dir / f"{stem}.png"
    if not out_png.is_absolute():
        out_png = root / out_png
    bad_out = _bad_png_out(out_png)
    if bad_out is not None:
        ctx.out.extend(bad_out.lines)
        return bad_out.status, bad_out.fields
    tiles = out_png.parent / f"{stem}-tiles"
    try:
        tiles.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        # An output folder that cannot be created is a write
        # refusal: FAIL, like the img group's unwritable-out
        # refusals. (Round-17 audit F1.)
        ctx.out.line(f"Could not create the tiles folder {tiles}: {exc.strerror or exc}.")
        return "FAIL", {"found": 0}
    flow = {
        "name": "full-map", "scene": "dungeon", "seed": seed, "floor": floor_n,
        "zoom": zoom_v, "hud": 0, "settle_ms": 0, "fixed_fps": 60,
        "steps": [{"op": "sweep"}],
    }
    flow_path = tiles / "full-map-flow.json"
    flow_path.write_text(json.dumps(flow, indent=1) + "\n", encoding="utf-8")
    cfg = _cfg_from_flow(flow)
    cfg.steps = str(flow_path)
    cfg.frames_dir = str(tiles)
    timeout = max(int(getattr(args, "timeout", 900) or 900), 900)
    _ensure_imported(root, binary, timeout)
    ref_notes = _absent_ref_notes(root)
    outcome = _run_godot(root, binary, tiles / "last.png", cfg, timeout)
    lines = [f"# shot fullmap: seed={seed} floor={floor_n}"]
    lines += ref_notes
    lines += outcome.lines
    if outcome.status != "PASS":
        ctx.out.extend(lines)
        return outcome.status, dict(outcome.fields)
    try:
        facts = stitch_full_map(tiles, out_png, max_px, keep)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        lines.append(f"stitch failed: {exc}")
        ctx.out.extend(lines)
        return "FAIL", {"found": 1}
    lines.append(
        f"map: {_rel(root, out_png)} size={facts['out'][0]}x{facts['out'][1]} "
        f"(full {facts['full'][0]}x{facts['full'][1]}, reduce {facts['reduce']}x, "
        f"tiles={facts['tiles']}, ppu={facts['ppu']})"
    )
    lines.append(
        f"seams: pairs={facts['seam_pairs']} mean_diff={facts['seam_mean_diff']} "
        f"worst={facts['seam_worst_pair']} over_4={facts['seam_pairs_over_4']} "
        f"bad_px={facts['seam_bad_px']} offset_resid={facts['offset_resid']}"
    )
    ctx.out.extend(lines)
    fields = {"out": str(out_png), "tiles": facts["tiles"],
              "seam_bad_px": facts["seam_bad_px"], "found": 1}
    log_file = _write_run_log(root, log_dir, lines, "PASS", fields)
    ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
    return "PASS", fields


TUTORIAL_DATA = "tools/data/tutorial_shots.json"


TUTORIAL_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _flow_shot_names(flow: dict) -> set[str]:
    """Every shot name a flow produces, including inside repeats."""
    names: set[str] = set()

    def walk(steps: list) -> None:
        for step in steps:
            if isinstance(step, dict):
                if step.get("op") == "shot" and step.get("name"):
                    names.add(str(step["name"]))
                if isinstance(step.get("steps"), list):
                    walk(step["steps"])

    walk(flow.get("steps", []) if isinstance(flow, dict) else [])
    return names


def tutorial_problems(root: Path, data: dict) -> list[str]:
    """Manifest mistakes, checked without running the game."""
    problems: list[str] = []
    dest = str(data.get("dest", ""))
    if not dest or dest.startswith(("/", "\\")) or ".." in Path(dest).parts:
        problems.append(f"dest {dest!r} must be a folder inside the tree")
    topics = data.get("topics")
    if not isinstance(topics, dict) or not topics:
        problems.append("topics is empty")
        return problems
    for tid, spec in sorted(topics.items()):
        if not TUTORIAL_ID_RE.match(tid):
            problems.append(f"{tid}: id must be lower_snake")
            continue
        if not isinstance(spec, dict):
            problems.append(f"{tid}: topic must name a flow and a shot")
            continue
        flow_name, shot = str(spec.get("flow", "")), str(spec.get("shot", ""))
        path = root / FLOW_DIR / f"{flow_name}.json"
        flow = load_flow(path)
        if flow is None:
            problems.append(f"{tid}: no flow {flow_name} in {FLOW_DIR}")
        else:
            header_err = flow_header_error(flow)
            if header_err:
                problems.append(f"{tid}: flow {flow_name} header {header_err}")
            elif shot not in _flow_shot_names(flow):
                problems.append(f"{tid}: flow {flow_name} has no shot {shot!r}")
    return problems


def tutorial(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the tutorial manifest")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    data_path = root / TUTORIAL_DATA
    if not data_path.is_file():
        ctx.out.line(f"No {_rel(root, data_path)} under this root.")
        ctx.out.line("Tutorial shots are driven by that manifest "
                     "(a dest folder and one flow+shot per topic); this tree has none.")
        return "INFO", {"found": 0}
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        ctx.out.line(f"{_rel(root, data_path)} is not readable JSON.")
        return "FAIL", {"found": 1, "unreadable": 1}
    if not isinstance(data, dict):
        ctx.out.line(f"{_rel(root, data_path)} is not a JSON object.")
        ctx.out.line("The tutorial manifest is an object in that file "
                     "(a dest folder and one flow+shot per topic); a bare "
                     "value has no topics to check.")
        return "FAIL", {"found": 1, "unreadable": 1}
    problems = tutorial_problems(root, data)
    topics = data.get("topics", {}) if isinstance(data.get("topics"), dict) else {}
    if problems or not bool(getattr(args, "run", False)):
        lines = [f"# shot tutorial: {len(topics)} topic(s), problems={len(problems)}"]
        lines += [f"  {p}" for p in problems]
        if not problems:
            lines.append("manifest checks pass; --run captures the frames.")
        ctx.out.extend(lines)
        return ("FAIL" if problems else "PASS"), {
            "topics": len(topics), "problems": len(problems), "found": 1}
    out_arg = getattr(args, "out", None)
    out = Path(str(out_arg)).expanduser() if out_arg else root / "_out" / "tutorial"
    if not out.is_absolute():
        out = root / out
    try:
        rel_out = out.resolve().relative_to(root.resolve())
    except ValueError:
        rel_out = None
    if rel_out is not None and rel_out.parts and rel_out.parts[0] == "assets":
        ctx.out.line(f"Refused: {out} is under assets/ — tooling never writes there.")
        return "FAIL", {"found": 1}
    binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    timeout = int(getattr(args, "timeout", 600) or 600)
    _ensure_imported(root, binary, timeout)
    for note in _absent_ref_notes(root):
        ctx.out.line(note)
    log_dir = _log_dir(ctx, root)
    by_flow: dict[str, list[str]] = {}
    for tid, spec in topics.items():
        by_flow.setdefault(str(spec.get("flow", "")), []).append(tid)
    run_problems: list[str] = []
    frames_for: dict[str, Path] = {}
    for flow_name, ids in sorted(by_flow.items()):
        flow_path = root / FLOW_DIR / f"{flow_name}.json"
        fdir = log_dir / flow_name
        fdir.mkdir(parents=True, exist_ok=True)
        flow_data = load_flow(flow_path)
        if flow_data is None:
            run_problems.append(f"flow {flow_name} is not readable JSON")
            continue
        header_err = flow_header_error(flow_data)
        if header_err:
            # The run coerces the header it loads HERE, so the
            # header is checked here: tutorial_problems validated
            # the file it read, but _cfg_from_flow's bare int()
            # coercions assume a check on THIS read — without one,
            # a bad header reaching this load died as a traceback
            # mid-run (the GR-04 sweep's _cfg_from_flow finding).
            run_problems.append(f"flow {flow_name} header {header_err}")
            continue
        cfg = _cfg_from_flow(flow_data)
        cfg.steps = str(flow_path)
        cfg.frames_dir = str(fdir)
        outcome = _run_godot(root, binary, fdir / "last.png", cfg, timeout)
        if outcome.status != "PASS":
            run_problems.append(f"flow {flow_name} did not run clean ({outcome.status})")
            continue
        for tid in ids:
            shot = str(topics[tid].get("shot", ""))
            hits = sorted(fdir.glob(f"*-{shot}.png")) or sorted(fdir.glob(f"{shot}.png"))
            if hits:
                frames_for[tid] = hits[0]
            else:
                run_problems.append(f"{tid}: flow {flow_name} wrote no frame for shot {shot!r}")
    if run_problems:
        lines = ["# shot tutorial: the run did not produce every frame"]
        lines += [f"  {p}" for p in run_problems]
        ctx.out.extend(lines)
        return "FAIL", {"topics": len(topics), "problems": len(run_problems), "found": 1}
    out.mkdir(parents=True, exist_ok=True)
    staged: dict[str, dict] = {}
    for tid in sorted(topics):
        src_frame = frames_for[tid]
        target = out / f"{tid}.png"
        shutil.copy2(src_frame, target)
        staged[tid] = {
            "file": target.name, "flow": str(topics[tid].get("flow", "")),
            "shot": str(topics[tid].get("shot", "")),
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        }
    (out / "tutorial_shots.json").write_text(
        json.dumps({"dest": data.get("dest", ""), "topics": staged}, indent=1) + "\n",
        encoding="utf-8",
    )
    lines = [f"# shot tutorial: staged {len(staged)} frame(s) in {out}"]
    lines += [f"  {tid}: {s['file']} (flow {s['flow']}, shot {s['shot']})"
              for tid, s in sorted(staged.items())]
    lines.append(f"staged manifest: {out / 'tutorial_shots.json'} "
                 f"(copy it to {data.get('dest', '')} when it looks right)")
    ctx.out.extend(lines)
    return "PASS", {"topics": len(staged), "problems": 0, "found": 1}
