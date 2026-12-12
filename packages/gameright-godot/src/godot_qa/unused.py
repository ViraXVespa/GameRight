"""Report side of the godot-qa unused checker: the name-count sweep, dead
preload aliases, facade forwarders, and the verified/refused split.

Extracted from the demo's tools/lib/lint/list_unused_funcs.py; the
semantics are the demo's. The reference graph (graph.py) does the
reachability analysis; this module carries the demo's second, older
sweep (a plain name count over every file that can name a func), whose
rows the demo reports as the legacy decl/maybe/dynamic categories, plus
plan_of: the demo's verified-removal classification. The kit is
read-only — plan_of's split is reported, never applied: `verified`
rows are the ones the demo's --apply would have removed, `refused`
rows carry the reason each other row is held back.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import graph as _graph
# VIRTUAL is graph's definition, imported not copied (issue #316): the
# name-count sweep and the reference graph must agree on which funcs are
# engine-called entry points, or the sweep flags live hooks as dead.
from .graph import GraphConfig, VIRTUAL


@dataclass(frozen=True)
class UnusedConfig:
    """Layout conventions for the unused checker; defaults are the demo's."""

    graph: GraphConfig = field(default_factory=GraphConfig)
    # Tunable registry files: read by docs/tooling, so an unreferenced
    # const there is a knob, not dead code (the demo's KEEP_DECLS).
    keep_decls: frozenset = frozenset({"scripts/data/tunables.gd"})
    # Balance data: unused vars there are not auto-promoted (the demo's rule).
    balance_prefix: str = "scripts/data/balance/"


DEFAULT_CONFIG = UnusedConfig()

FUNC_RE = re.compile(
    r"^(?:static[ \t]+)?func[ \t]+([A-Za-z_][A-Za-z0-9_]*)[ \t]*\("
)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
KEY_AFTER = re.compile(r"[ \t]*:(?!=)")  # {"key": v}
KEY_BEFORE = re.compile(r"(?:\.get|\.has|\.erase)\([ \t]*$|(?<=[\w)\]])\[[ \t]*$")  # d.get("key"), d["key"]
DYN = re.compile(r"call|connect|Callable|has_method|emit_signal|method=|bind|callback")

def scan(line: str):
    """Yield (identifier, in_quote). A string literal only yields when the whole literal is one
    identifier (a method/signal name); prose such as "sweep drop %s" is not a reference."""
    i = 0
    n = len(line)
    triple = '"""' in line or "'''" in line  # multi-line string edge (GLSL): count every word, never lose a hit
    while i < n:
        ch = line[i]
        if ch == "#" and not triple:
            return
        if ch in "\"'" and not triple:
            j = i + 1
            while j < n and line[j] != ch:
                j += 2 if line[j] == "\\" else 1
            lit = line[i + 1:j]
            if IDENT.fullmatch(lit) and not (KEY_AFTER.match(line, j + 1) or KEY_BEFORE.search(line, 0, i)):
                yield lit, True
            i = j + 1
            continue
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (line[j].isalnum() or line[j] == "_"):
                j += 1
            yield line[i:j], False
            i = j
            continue
        i += 1

SCAN_SUFFIX = (".gd", ".tscn", ".tres", ".json", ".js", ".html", ".godot", ".gdshader", ".gdshaderinc", ".py", ".cfg")

def files_of(root: Path) -> list[Path]:
    """GDScript plus every non-script file that can name a func (scenes, flow json, web shells).
    Tracked + untracked-not-ignored files only; node_modules, caches, logs and archives are skipped
    (graph.listing), so a vendored directory named like a file can no longer crash the walk."""
    return [p for p in _graph.listing(root) if p.suffix in SCAN_SUFFIX and p.is_file()]

DECL_RE = re.compile(r"^(const|signal)[ \t]+([A-Za-z_][A-Za-z0-9_]*)")

def collect(root: Path, config: UnusedConfig = DEFAULT_CONFIG):
    """Returns (unused funcs, maybe funcs, defs, dynamic funcs, unused const/signal decls).
    maybe = named only by a whole-string literal outside a call context; dynamic = such a literal
    on a call/connect/Callable line (live)."""
    hits: Counter[str] = Counter()
    quoted: Counter[str] = Counter()
    dyn: Counter[str] = Counter()
    defs: list[tuple[str, int, str]] = []
    decls: list[tuple[str, int, str, int]] = []
    sizes: dict[str, int] = {}
    for path in files_of(root):
        rel = path.relative_to(root).as_posix()
        is_gd = rel.endswith(".gd")
        if is_gd:
            sizes[rel] = path.stat().st_size
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, raw in enumerate(text.splitlines(), 1):
            skip = ""
            if is_gd:
                head = raw.split("#", 1)[0]
                matched = FUNC_RE.match(head)
                if matched:
                    skip = matched.group(1)
                    if skip not in VIRTUAL:
                        defs.append((rel, lineno, skip))
                matched = DECL_RE.match(head)
                if matched and rel not in config.keep_decls:
                    skip = matched.group(2)
                    decls.append((rel, lineno, skip, sizes.get(rel, 0)))
            skipped = False
            for name, in_quote in scan(raw):
                if skip and not skipped and not in_quote and name == skip:
                    skipped = True
                    continue
                hits[name] += 1
                if in_quote:
                    quoted[name] += 1
                    if DYN.search(raw) or not is_gd:
                        dyn[name] += 1
    unused = []
    maybe = []
    dynamic = []
    for rel, lineno, name in defs:
        used = hits[name]
        row = (rel, lineno, name, sizes.get(rel, 0))
        if used == 0:
            unused.append(row)
        elif quoted[name] == used:
            (dynamic if dyn[name] else maybe).append(row)
    dead_decls = [row for row in decls if hits[row[2]] == 0]
    return unused, maybe, defs, dynamic, dead_decls

ALIAS_RE = re.compile(r"^(?:static[ \t]+)?const[ \t]+([A-Za-z_]\w*)[ \t]*(?::[^=]*)?:?=[ \t]*(?:pre)?load\([ \t]*[\"']res://([^\"']+\.gd)[\"']")
def code_of(raw: str) -> str:
    """Line with comments and string literals blanked (whole-identifier literals are kept as dynamic refs elsewhere).

    Deliberately NOT graph.code_of, which shares this scan's
    shape: that one keeps the quotes and the literal's width
    (its analyses read string positions); this one blanks the
    whole literal including quotes (its callers count names,
    so a literal must leave no trace) and passes a line
    carrying a triple-quote marker through untouched, since a
    multiline string's extent is not this line's to judge.
    Two readers, two truths — the split is a decision, not a
    copy waiting to be merged."""
    if '"""' in raw or "'''" in raw:
        return raw
    out = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == "#":
            break
        if ch in "\"'":
            j = i + 1
            while j < n and raw[j] != ch:
                j += 2 if raw[j] == "\\" else 1
            out.append(" " * (j + 1 - i))
            i = j + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)

def dead_aliases(root: Path, known: list, config: UnusedConfig = DEFAULT_CONFIG) -> list[tuple[str, int, str, int]]:
    """`const X := preload(...)` aliases never used in their own file and never read as `.X` elsewhere
    (the bare-name count cannot see these when other files reuse the alias name)."""
    texts: dict[str, list[str]] = {}
    for path in files_of(root):
        if path.suffix == ".gd":
            texts[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8", errors="replace").splitlines()
    dotted: set[str] = set()
    for lines in texts.values():
        for raw in lines:
            dotted.update(re.findall(r"\.[ \t]*([A-Za-z_]\w*)", code_of(raw)))
    seen = {(r, ln) for r, ln, _n, _s in known}
    dead = []
    # scan() runs once per line per file, not per line per alias:
    # the first candidate in a file builds its per-line name counts;
    # an alias's uses are the file total minus its own line's count.
    counts: dict[str, tuple[list[Counter], Counter]] = {}
    for rel, lines in texts.items():
        for lineno, raw in enumerate(lines, 1):
            matched = ALIAS_RE.match(raw.split("#", 1)[0])
            if not matched or (rel, lineno) in seen or rel in config.keep_decls:
                continue
            name = matched.group(1)
            if name in dotted:
                continue
            if rel not in counts:
                per_line = [Counter(n for n, _q in scan(ln)) for ln in lines]
                counts[rel] = (per_line, sum(per_line, Counter()))
            per_line, total = counts[rel]
            uses = total[name] - per_line[lineno - 1][name]
            if uses == 0:
                dead.append((rel, lineno, name, 0))
    return dead

DECL_END = re.compile(
    "^(?P<indent>[ " + chr(9) + "]*)(?:static[ " + chr(9) + "]+)?(?:func|const|var|class_name|enum|signal)[ " + chr(9) + "]+"
)

def span_end(lines: list[str], start: int) -> int:
    base = re.match(r"[ \t]*", lines[start]).group(0)
    end = start + 1
    while end < len(lines):
        raw = lines[end]
        if raw.strip() == "":
            end += 1
            continue
        body = raw.lstrip(" \t")
        indent = raw[: len(raw) - len(body)]
        if indent == base and body.startswith("#") and not body.startswith("##"):
            break
        matched = DECL_END.match(raw)
        if matched and matched.group("indent") == base:
            break
        if len(indent) < len(base) and not body.startswith("#"):
            break
        end += 1
    while end > start + 1 and lines[end - 1].strip() == "":
        end -= 1
    return end

def collapse_blanks(lines: list[str]) -> str:
    out: list[str] = []
    blank = 0
    for line in lines:
        if line.strip() == "":
            blank += 1
            if blank == 1:
                out.append("")
            continue
        blank = 0
        out.append(line)
    while out and out[0] == "":
        out.pop(0)
    text = "\n".join(out)
    if text and not text.endswith("\n"):
        text += "\n"
    return text

def facade_auto(root: Path) -> list[tuple[str, int, str, int]]:
    """One-line private forwarders whose twin in a preloaded sibling is live and never calls back: report only."""
    import re
    from collections import defaultdict
    path_re = re.compile(r"res://([A-Za-z0-9_./]+\.gd)")
    load_re = re.compile(r"(?:preload|load)\(\s*[\"']res://([A-Za-z0-9_./]+\.gd)[\"']")
    method_re = re.compile(r'method="([A-Za-z_][A-Za-z0-9_]*)"')
    alias_re = re.compile(
        r"^(?:static[ \t]+)?(?:const|var)[ \t]+([A-Za-z_][A-Za-z0-9_]*)"
        r"[ \t]*(?::[ \t]*[A-Za-z0-9_., \"\[\]]+)?[ \t]*:?=[ \t]*preload\(\s*[\"']res://([^\"']+\.gd)[\"']"
    )
    class_re = re.compile(r"^class_name[ \t]+([A-Za-z_][A-Za-z0-9_]*)")
    qual_re = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\s*\(")
    pre_call = re.compile(r"preload\(\s*[\"']res://([^\"']+\.gd)[\"']\s*\)\.([A-Za-z_][A-Za-z0-9_]*)")
    callback_line = re.compile(r"connect|Callable|method=|JavaScriptBridge|javascript_bridge", re.I)
    skip_name = re.compile(r"^_(on_|js_|back$|focus|rebuild|play$|wake|wipe$|cap$|joy_)")
    forward = re.compile(r"^[ \t]*(?:return[ \t]+)?[A-Za-z_][A-Za-z0-9_]*\.([A-Za-z_][A-Za-z0-9_]*)\s*\(")
    defs = defaultdict(list)
    by_name = defaultdict(list)
    texts = {}
    alias = defaultdict(dict)
    class_of = {}
    preloads = defaultdict(set)
    quoted_names = set()
    callback_names = set()
    for path in files_of(root):
        blob = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix != ".gd":
            for match in method_re.finditer(blob):
                callback_names.add(match.group(1))
            continue
        rel = path.relative_to(root).as_posix()
        lines = blob.splitlines()
        texts[rel] = lines
        for match in load_re.finditer(blob):
            preloads[rel].add(match.group(1))
        for i, raw in enumerate(lines):
            head = raw.split("#", 1)[0]
            if callback_line.search(head):
                for name, in_quote in scan(raw):
                    if in_quote or name.startswith("_"):
                        callback_names.add(name)
            for name, in_quote in scan(raw):
                if in_quote:
                    quoted_names.add(name)
            matched = FUNC_RE.match(head)
            if matched:
                name = matched.group(1)
                defs[rel].append((i + 1, name, i, span_end(lines, i)))
                by_name[name].append(rel)
            aliased = alias_re.match(head)
            if aliased:
                alias[rel][aliased.group(1)] = aliased.group(2)
                preloads[rel].add(aliased.group(2))
            named = class_re.match(head)
            if named:
                class_of[named.group(1)] = rel
    root_files = set()
    for path in files_of(root):
        blob = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix != ".gd":
            for match in path_re.finditer(blob):
                root_files.add(match.group(1))
            continue
        root_files |= preloads[path.relative_to(root).as_posix()]
    reached = set()
    queue = []

    def add(rel, name):
        key = (rel, name)
        if key in reached or rel not in defs:
            return
        if not any(item[1] == name for item in defs[rel]):
            return
        reached.add(key)
        queue.append(key)

    for rel in root_files:
        for _lineno, name, _start, _end in defs.get(rel, []):
            if name in VIRTUAL or not name.startswith("_"):
                add(rel, name)
    for name in callback_names:
        for rel in by_name.get(name, []):
            add(rel, name)
    while queue:
        rel, name = queue.pop()
        span = next(item for item in defs[rel] if item[1] == name)
        for raw in texts[rel][span[2]:span[3]]:
            head = raw.split("#", 1)[0]
            connectish = callback_line.search(head) is not None
            skipped = False
            matched = FUNC_RE.match(head)
            for called, in_quote in scan(raw):
                if matched and not skipped and not in_quote and called == matched.group(1):
                    skipped = True
                    continue
                if in_quote and not connectish:
                    continue
                if any(item[1] == called for item in defs[rel]):
                    add(rel, called)
                    continue
                owners = by_name.get(called, [])
                if len(owners) == 1:
                    add(owners[0], called)
            for match in pre_call.finditer(head):
                add(match.group(1), match.group(2))
            for match in qual_re.finditer(head):
                target = alias[rel].get(match.group(1)) or class_of.get(match.group(1))
                if target:
                    add(target, match.group(2))
    auto = []
    for rel, items in defs.items():
        if "/ui/" in rel:
            continue
        for lineno, name, start, end in items:
            if not name.startswith("_") or name in VIRTUAL or (rel, name) in reached:
                continue
            if name.startswith("_on_") or name.startswith("_js_") or name in callback_names:
                continue
            if skip_name.search(name) or name in quoted_names:
                continue
            sibling = ""
            for target in preloads.get(rel, ()):
                if (target, name) in reached:
                    sibling = target
                    break
            if not sibling:
                continue
            back = "." + name + "("
            sibling_text = texts.get(sibling, [])
            called_back = False
            for raw in sibling_text:
                head = raw.split("#", 1)[0]
                if back not in head:
                    continue
                alias_call = False
                for alias_name, target in alias.get(sibling, {}).items():
                    if target == rel and (alias_name + back) in head:
                        alias_call = True
                        break
                if not alias_call:
                    called_back = True
                    break
            if called_back:
                continue
            body = [ln.strip() for ln in texts[rel][start + 1:end] if ln.strip()]
            matched = forward.match(body[0]) if len(body) == 1 else None
            if matched and matched.group(1) == name:
                auto.append((rel, lineno, name))
    return [(rel, lineno, name, 0) for rel, lineno, name in sorted(auto)]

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
    from .model import DataFileError, Report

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
