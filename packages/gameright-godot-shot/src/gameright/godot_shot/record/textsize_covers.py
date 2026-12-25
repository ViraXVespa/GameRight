from __future__ import annotations
import json
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from .textsize import _is_number, textsize_cover_share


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


def _load_json_object(ctx, root: Path, path: Path, not_object_line: str):
    """(data, failure) for a command's JSON data file.

    The load every catalog command (textsize, movie, tutorial,
    timeline) stands on: the file parses as JSON and is an
    object. Present but unreadable is not absent — the file is
    reported found and unreadable, never found=0 (the flows
    survey's unreadable count is the model). ``failure`` is the
    (status, fields) pair to return; ``not_object_line`` is the
    caller's own explanation of what a bare value cannot hold,
    printed after the shared not-an-object line."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        ctx.out.line(f"{_rel(root, path)} is not readable JSON.")
        return None, ("FAIL", {"found": 1, "unreadable": 1})
    if not isinstance(data, dict):
        ctx.out.line(f"{_rel(root, path)} is not a JSON object.")
        ctx.out.line(not_object_line)
        return None, ("FAIL", {"found": 1, "unreadable": 1})
    return data, None
