from __future__ import annotations
import json
import re
from pathlib import Path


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
