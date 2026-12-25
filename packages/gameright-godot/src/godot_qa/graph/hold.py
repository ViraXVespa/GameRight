from __future__ import annotations
import json
from pathlib import Path
from ..model import DataFileError
from .config import DEFAULT_CONFIG, VIRTUAL
from .files import Graph
from .script import Script
from .patterns import WEAK


def load_hold(root: Path, hold_rel: str = DEFAULT_CONFIG.hold_rel) -> dict[tuple[str, str], str]:
    """The hold file's entries as {(path, name): why}, validated at
    the load: the file is user-maintained, so unreadable JSON, a
    top level that is not an object with a "hold" list, an entry
    missing "path"/"name"/"why", or one of those fields not a
    string raises DataFileError naming the problem instead of
    crashing the sweep further down."""
    p = root / hold_rel
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise DataFileError(f"hold file {hold_rel} cannot be read as JSON: {e}") from None
    if not isinstance(data, dict) or not isinstance(data.get("hold"), list):
        raise DataFileError(f"hold file {hold_rel} must be a JSON object with a \"hold\" list")
    out: dict[tuple[str, str], str] = {}
    for n, h in enumerate(data["hold"], 1):
        if not isinstance(h, dict) or any(k not in h for k in ("path", "name", "why")):
            raise DataFileError(f"hold file {hold_rel} entry {n} must name \"path\", \"name\" and \"why\"")
        for k in ("path", "name", "why"):
            if not isinstance(h[k], str):
                raise DataFileError(f"hold file {hold_rel} entry {n} \"{k}\" is not a string")
        out[(h["path"], h["name"])] = h["why"]
    return out


def verified(g: Graph, rows: dict, hold: dict) -> tuple[list[dict], list[dict]]:
    """(removable, refused). A row is removable only when it is high confidence, has no plain-string or
    non-GDScript mention, no override/inherited twin, no hook-like name, no dynamic name pattern match,
    is not held, and (dead_chain) every caller is itself removable. Files: high-confidence orphans only."""
    pats = [(how, text) for _r, _f, how, text, _l in g.patterns]
    weak_in = {t for outs in g.edges.values() for t, _n, k, _l in outs if k in WEAK}
    ok, refused = [], []
    cand = {}
    for kind in ("unused", "shadowed", "dead_chain", "orphan_file", "unused_var"):
        for r in rows.get(kind, []):
            reason = ""
            name, rel = r["name"], r["rel"]
            if (rel, name) in hold or (rel, "*") in hold:
                reason = "held: " + hold.get((rel, name), hold.get((rel, "*"), ""))
            elif r["conf"] != "high":
                reason = f"confidence {r['conf']}"
            elif rel.startswith("addons/") or (rel in g.scripts and any(ln.strip().startswith("@tool") for ln in g.scripts[rel].lines[:5])):
                reason = "editor/@tool or addon script"
            elif kind != "orphan_file" and rel in g.scripts and any(name in c[3] for c in g.scripts[rel].inner):
                reason = "also declared inside an inner class of this file (ambiguous owner)"
            elif kind == "orphan_file" and rel in weak_in:
                reason = "untyped/dynamic calls elsewhere may target its funcs"
            elif kind != "orphan_file" and (name.startswith(("_on_", "_js_")) or name in VIRTUAL):
                reason = "hook-like name"
            elif kind != "orphan_file" and any((n.startswith(t) if h == "prefix" else n.endswith(t)) for h, t in pats for n in [name]):
                reason = "matches a dynamic name pattern"
            elif kind not in ("orphan_file", "unused_var") and any(name in g.scripts[x].funcs for x in g.chain(rel)[1:] + [o for o in g.scripts if rel in g.chain(o)[1:]]):
                reason = "inherited/overridden twin"
            elif kind != "orphan_file" and rel in g.scripts and _annotated(g.scripts[rel], r["line"]):
                reason = "annotated declaration"
            if reason:
                refused.append(dict(r, kind=kind, refuse=reason))
            else:
                cand[(rel, name)] = dict(r, kind=kind)
    changed = True
    while changed:
        changed = False
        for key, r in list(cand.items()):
            if r["kind"] == "dead_chain" and any(tuple(c) not in cand for c in r.get("callers", [])):
                refused.append(dict(r, refuse="a caller is not itself verified-removable"))
                del cand[key]
                changed = True
    ok = list(cand.values())
    return ok, refused


def _annotated(s: Script, line: int) -> bool:
    i = line - 2
    while i >= 0 and s.lines[i].strip().startswith("##"):
        i -= 1
    return i >= 0 and s.lines[i].strip().startswith("@") and not s.lines[i].strip().startswith("@warning_ignore")
