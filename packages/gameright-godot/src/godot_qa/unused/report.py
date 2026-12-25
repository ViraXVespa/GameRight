from __future__ import annotations
import re
from collections import Counter, defaultdict
from pathlib import Path
from .. import graph as _graph
from .config import DEFAULT_CONFIG, UnusedConfig
from .scan import IDENT, collect
from .aliases import dead_aliases
from .facade import facade_auto


REPORT = ("orphan_file", "unused", "shadowed", "dead_chain", "unused_var", "write_only_var", "init_only_var",
          "arity_mismatch", "debug_only", "ambiguous")


LEGACY = ("decl", "maybe", "facade_auto", "dynamic")


VAR_LINE = re.compile(r"^(?:static[ \t]+)?var[ \t]+([A-Za-z_]\w*)\b")


PURE_INIT = re.compile(r"^[^()]*$|^(?:Vector[234]i?|Color|Rect2i?|Transform[23]D|Basis|Quaternion|Packed\w+Array|Array|Dictionary|StringName|NodePath)\([^()]*\)[ \t]*$")


def analyse(root: Path, config: UnusedConfig = DEFAULT_CONFIG):
    """(Graph, rows): the reference graph and its category rows."""
    g = _graph.Graph(root, config=config.graph)
    return g, g.analyse()


def multiline_decl(lines: list[str], idx: int) -> bool:
    """A var/const/signal line that opens a block, continues, or has an indented body under it."""
    head = lines[idx].split("#", 1)[0].rstrip() if 0 <= idx < len(lines) else ""
    nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
    return head.endswith(("(", "[", "{", ",", "\\", ":")) or bool(nxt.strip() and nxt[:1].isspace())


def _is_design_md(rel: str) -> bool:
    """True when the only mention is a design doc (not a live call, shot-flow, or tool runner)."""
    p = rel.replace("\\", "/")
    return p.startswith("design/") and p.endswith(".md")


def plan_of(root: Path, g, rows: dict, decls: list, config: UnusedConfig = DEFAULT_CONFIG) -> tuple[list[dict], list[dict]]:
    """Verified removals (graph.verified + var/decl side-effect checks) and refusals, each with evidence."""
    hold = _graph.load_hold(root, config.graph.hold_rel)
    ok, refused = _graph.verified(g, rows, hold)
    plan = []
    words = text_words(root, config)
    for r in ok + [dict(kind="decl", rel=a, line=b, name=c, conf="high", why="const/signal/alias with zero references in any scanned file") for a, b, c, _n in decls]:
        if (r["rel"], r["name"]) in hold:
            continue
        seen = [w for w in words.get(r["name"], []) if w != r["rel"]] if r["kind"] != "orphan_file" else []
        # 0c: a design/*.md word-hit alone must not block high-confidence shadowed/dead_chain.
        # 0d: the same doc-only mention must not block a high unused_var (JSON, tools, and other
        # docs still hold). Unused funcs + any doc mention stay refused (documented_fn).
        if r["kind"] in ("shadowed", "dead_chain"):
            hold_hits = [w for w in seen if not _is_design_md(w)]
        elif r["kind"] == "unused_var":
            if r["rel"].replace("\\", "/").startswith(config.balance_prefix):
                refused.append(dict(r, refuse="balance unused_var is not auto-promoted"))
                continue
            hold_hits = [w for w in seen if not _is_design_md(w)]
        else:
            hold_hits = seen
        if hold_hits:
            refused.append(dict(r, refuse="name appears in non-GDScript text: " + ", ".join(sorted(hold_hits)[:3])))
            continue
        if r["kind"] == "decl" and r["rel"] in g.scripts and multiline_decl(g.scripts[r["rel"]].lines, r["line"] - 1):
            refused.append(dict(r, refuse="multi-line declaration"))
            continue
        if r["kind"] == "unused_var":
            raw = g.scripts[r["rel"]].lines[r["line"] - 1]
            init = raw.split("#", 1)[0].split("=", 1)[1].strip() if "=" in raw.split("#", 1)[0] else ""
            init = init.lstrip(":= ").strip() if init else ""
            lines = g.scripts[r["rel"]].lines
            nxt = lines[r["line"]] if r["line"] < len(lines) else ""
            block = raw.split("#", 1)[0].rstrip().endswith((":", "(", "[", "{", "\\")) or (nxt.strip() and nxt[:1].isspace())
            if VAR_LINE.match(raw) is None or (init and PURE_INIT.match(init) is None) or block or "set(" in raw or "get:" in raw:
                refused.append(dict(r, refuse="property block (get/set), multi-line or call initializer: side effects possible"))
                continue
        plan.append(dict(r, evidence=r["why"] + "; no word match in docs/tools/data text"))
    return plan, refused


_WORDS: dict = {}


def text_words(root: Path, config: UnusedConfig = DEFAULT_CONFIG) -> dict[str, list[str]]:
    """word -> non-.gd text files (docs, tools, data, shaders) naming it: any such mention blocks verification."""
    key = (str(root.resolve()), config.graph.text_skip_prefixes)
    if key not in _WORDS:
        idx: dict[str, set[str]] = defaultdict(set)
        for p in _graph.listing(root):
            if p.suffix in (".gd", ".png", ".jpg", ".webp", ".glb", ".ogg", ".wav", ".mp3", ".ttf", ".otf", ".import", ".uid", ".res", ".scn", ".exr", ".zip", ".wasm", ".pck"):
                continue
            try:
                if p.stat().st_size > 4_000_000:
                    continue
                text = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            rel = p.relative_to(root).as_posix()
            # The unused linter's own sources mention symbol names in docs and fixtures;
            # those are not live calls and must not hold --apply.
            if rel.startswith(config.graph.text_skip_prefixes):
                continue
            for w in set(IDENT.findall(text)):
                idx[w].add(rel)
        _WORDS[key] = {k: sorted(v) for k, v in idx.items()}
    return _WORDS[key]


def sweep(root: Path, config: UnusedConfig = DEFAULT_CONFIG) -> dict:
    """The full unused sweep over a tree, as data.

    Returns {"rows": {kind: [row, ...]}, "legacy": {kind: [row, ...]},
    "verified": [...], "refused": [...], "graph": Graph}. Row kinds are
    the demo's: REPORT kinds from the reference graph (orphan_file,
    unused, shadowed, dead_chain, unused_var, write_only_var,
    init_only_var, arity_mismatch, debug_only, ambiguous) and LEGACY
    kinds from the name-count sweep (decl, maybe, facade_auto, dynamic).
    """
    g, rows = analyse(root, config)
    _unused, maybe, _defs, dynamic, decls = collect(root, config)
    decls = decls + dead_aliases(root, decls, config)
    plan, refused = plan_of(root, g, rows, decls, config)
    legacy = {"decl": decls, "maybe": maybe, "facade_auto": facade_auto(root), "dynamic": dynamic}
    return {"rows": rows, "legacy": legacy, "verified": plan, "refused": refused, "graph": g}


def run(root: Path, *, limit: int = 24, config: UnusedConfig = DEFAULT_CONFIG):
    """The unused checker as a Report (see godot_qa.model).

    Report mode, like the demo's default: status PASS with the counts
    as the verdict (the demo emits PASS in report mode; its --apply is
    a writer and the kit does not delete). `verified` rows are the
    demo's apply_ready set — high-confidence removals, reported, never
    applied — and `refused` rows carry why each other candidate is held.
    A hold file that cannot be used FAILs the report naming the file
    instead of raising.
    """
    from ..model import DataFileError, Report

    try:
        res = sweep(root, config)
    except DataFileError as e:
        return Report(checker="unused", status="FAIL", counts={}, rows=[],
                      lines=[str(e)], fields={})
    rows_by_kind, legacy = res["rows"], res["legacy"]
    counts = {k: len(rows_by_kind.get(k, [])) for k in REPORT}
    counts.update({k: len(legacy.get(k, [])) for k in LEGACY})
    counts.update({"apply_ready": len(res["verified"]),
                   "apply_refused": len(res["refused"]), "applied": 0})
    flat: list[dict] = []
    for kind in REPORT:
        flat += [dict(r, kind=kind) for r in rows_by_kind.get(kind, [])]
    for kind in LEGACY:
        flat += [{"kind": kind, "rel": a, "line": b, "name": c, "bytes": d} for a, b, c, d in legacy.get(kind, [])]
    lines = ["# unused: categories (conf: high = no resolvable or plain-string reference; medium = a plain string or",
             "# non-GDScript word could name it; low = only untyped/ambiguous references; info = live but debug-only)"]
    shown: list[str] = []
    for kind in ("orphan_file", "unused", "shadowed", "dead_chain", "arity_mismatch", "unused_var", "init_only_var"):
        for r in rows_by_kind.get(kind, []):
            if r["conf"] in ("high", "medium") or kind in ("init_only_var", "arity_mismatch"):
                shown.append("%s\t%s\t%s:%d\t%s" % (kind, r["conf"], r["rel"], r["line"], r["name"]))
    lines += shown[:limit]
    if len(shown) > limit:
        lines.append("... %d more rows (raise limit to see them; the Report rows carry all)" % (len(shown) - limit))
    fields = {k: v for k, v in counts.items() if v}
    return Report(checker="unused", status="PASS", counts=counts, rows=flat, lines=lines, fields=fields,
                  data={"verified": res["verified"], "refused": res["refused"]})
