"""``gameright lint``: the GDScript hygiene *writers* — split, move, requal, blanks.

The demo's ``lint.py`` mixed read-only reports (dupes, unused, hostify)
with four commands that rewrite code. The reports live in the godot-qa
kit (folded into this distribution as the ``godot_qa`` import
package); the writers are the last unported piece of the demo's lint
surface, and they live here, in a group of their own. This module
moved from the root distribution's ``wdbtools`` into the Godot
toolset in step 5 of the reorganization — inside this package,
because its post-write verification runs the gates' gd-load, which
is here too.

Placement: a new ``lint`` group, following the media precedent (a group
of their own when none of the phase groups fit). ``prove`` is a
read-only verification surface — its commands return verdicts and never
mutate the tree — and ``doc`` writes documents, not code. These four
commands restructure GDScript, so they get their own group rather than
blurring either contract; moving them later is a registry edit.

Safety (the bar is `gameright doc patch`'s, raised where the demo was lax):

- Every refusal happens *before* a byte is written: plan errors, a
  destination that already exists, a move whose references would not
  resolve afterwards, a split whose result fails the in-memory requal
  check or loses lines. A refused op leaves every file byte-identical.
- Writes are staged and rolled back: if a write fails midway, or if a
  split's result fails the post-write Godot compile check (``gameright prove
  gd-load`` on the written files), the originals are restored and new
  files removed — a failed op leaves the tree as it was. The demo
  reported those failures *after* writing; this port rolls back.
- ``--dry-run`` validates and reports without writing (move and split
  run their full check pipelines in dry-run too).
- Idempotent no-ops are reported as such (``changed=0``), never
  rewritten.
- Targets resolve under ``--root``; a path escaping the tree is
  refused. BOM and line endings are preserved on every file written.

Demo semantics are ported faithfully — the split planner's rewrites,
requal's code/comment/string classification, move's single-pass
reference rewrite and residual scan, blanks' protected regions — with
the demo's own safeguards kept and the write-order ones strengthened
as described above. Two deliberate respellings, both following the
codemap precedent: move's ``--files`` is a repeatable flag (one file
per use) instead of the demo's nargs list, and blanks' paths are a
repeatable ``--path`` instead of positionals (the registry has no
optional-positional shape; no ``--path`` still means the whole tree).
"""
from __future__ import annotations

import collections
import json
import re
import subprocess
from bisect import bisect_right
from datetime import datetime
from pathlib import Path

from . import gates
from gameright.doc import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down


class Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _tree_root(ctx, anchor: Path | None = None) -> Path:
    """The target tree: --root when given, else the anchor file's project.

    The demo's lint tools default to the project the target file lives
    in (walk up to project.godot); --root overrides.
    """
    arg = getattr(ctx.args, "root", None)
    if arg:
        return Path(str(arg)).expanduser().resolve()
    if anchor is not None:
        return project_root(anchor)
    return Path.cwd()


def _under_root(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _write_all(writes: dict[Path, bytes]) -> dict[Path, bytes | None]:
    """Write every file or none: stage to temp siblings, then rename over.

    Returns the backups ({path: original bytes, or None when the file
    did not exist}) so a later check can still roll the write back.
    On any OSError the originals are restored and the error re-raised.
    """
    backups: dict[Path, bytes | None] = {}
    staged: list[tuple[Path, Path]] = []
    try:
        for path, data in writes.items():
            backups[path] = path.read_bytes() if path.is_file() else None
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".wdb-tmp")
            tmp.write_bytes(data)
            staged.append((tmp, path))
        for tmp, path in staged:
            tmp.replace(path)
    except OSError:
        _restore(backups)
        for tmp, _ in staged:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
        raise
    return backups


def _restore(backups: dict[Path, bytes | None]) -> None:
    """Put back what _write_all (or a move) overwrote; best effort per file.

    Files that did not exist are removed, and directories the write
    created are removed again while they stand empty (deepest first),
    so a rolled-back op leaves the tree as it was.
    """
    emptied: list[Path] = []
    for path, data in backups.items():
        try:
            if data is None:
                path.unlink(missing_ok=True)
                emptied.append(path.parent)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        except OSError:
            pass
    for d in sorted(set(emptied), key=lambda p: len(p.parts), reverse=True):
        try:
            d.rmdir()  # only succeeds while the directory is empty
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Shared GDScript text machinery (the demo's gd_lib + facade_requal core)
# ---------------------------------------------------------------------------

SKIP_PARTS = ("archives", ".archive_worktrees")  # top-level dirs every walker skips
LIVE_GD_DIRS = DEFAULT_CODE_ROOTS  # the default live set; a tree may declare its own (design/routes.yaml code_roots)


def iter_gd(root: Path, *, sub: str = "scripts") -> list[Path]:
    """Live .gd files under root/sub (archives and worktrees skipped), sorted."""
    base = root / sub
    if not base.is_dir():
        return []
    return sorted(
        p
        for p in base.rglob("*.gd")
        if p.is_file() and p.relative_to(root).parts[0] not in SKIP_PARTS
    )


def live_gd(root: Path) -> list[Path]:
    """Every live .gd: game + debug code under the tree's code roots,
    no folder exempt. The roots are the tree's declared code roots
    (core's code_roots, shared with code-map check and script-cap);
    a declaration that cannot be read falls back to the default set
    here — the verdict consumers refuse that same declaration
    plainly, so the tree is never silently green overall."""
    roots, problem = code_roots(root)
    if problem:
        roots = list(LIVE_GD_DIRS)
    return sorted(p for d in roots for p in iter_gd(root, sub=d))


# Cluster-folder naming rule (the demo's design/refactor.md "Cluster
# folders"): helper `<stem>_<rest>.gd` lives at `<dir>/<stem>/<name>.gd`
# with the repeated stem trimmed (`<rest>`), unless `<rest>` is generic
# or too short or collides with another basename in the repo; then a
# qualifier is kept (last stem token, then more tokens, up to the full
# old name).
GENERIC = frozenset(
    "util utils parts misc core data base common helper helpers main types fx io act view flow text build host node page pages "
    "ui hub sub api ready near best late early step walk door draw kit norm make town bag req use meta prog roll geo quad span "
    "fold args pose rim spec emit dump set run stream bake val lock tick pack gate cells web desk pool anim chest prompt".split()
)


def helper_basenames(stem: str, keys: list[str], taken: set[str]) -> dict[str, str]:
    """{key: file basename without .gd} for helper keys in cluster folder `<stem>/`.

    `taken` = basenames (no .gd) already in the repo that these must not
    equal (facades, loose scripts, other helpers).
    """
    toks = stem.split("_")
    rest = {k: (k[len(stem) + 1 :] if k.startswith(stem + "_") else k) for k in keys}
    level = {k: (1 if rest[k] in GENERIC or len(rest[k]) <= 2 else 0) for k in keys}

    def cand(k: str) -> str:
        n = level[k]
        if n == 0:
            return rest[k]
        return "_".join(toks[-n:] + [rest[k]]) if n <= len(toks) else stem + "_" + rest[k]

    for _ in range(len(toks) + 3):
        groups: dict[str, list[str]] = {}
        for k in keys:
            groups.setdefault(cand(k), []).append(k)
        bump = False
        for name, ks in groups.items():
            if len(ks) > 1 or name in taken:
                for k in ks:
                    if level[k] <= len(toks):
                        level[k] += 1
                        bump = True
        if not bump:
            break
    return {k: cand(k) for k in keys}


DEF = re.compile(r"^(?:static\s+)?func\s+(\w+)|^const\s+(\w+)|^(?:static\s+)?var\s+(\w+)", re.M)


def kinds(text: str) -> list[str]:
    """Per-char class: c code, m comment, s string (single-line and triple quotes)."""
    out = ["c"] * len(text)
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "#":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out[i:j] = "m" * (j - i)
            i = j
        elif ch in "\"'":
            tri = text.startswith(ch * 3, i)
            q = ch * 3 if tri else ch
            j = i + len(q)
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text.startswith(q, j):
                    j += len(q)
                    break
                if not tri and text[j] == "\n":
                    break
                j += 1
            j = min(j, n)
            out[i:j] = "s" * (j - i)
            i = j
        else:
            i += 1
    return out


def defs(text: str) -> dict[str, str]:
    """name -> 'f' (func) or 'v' (const/var), top level only."""
    d = {}
    for m in DEF.finditer(text):
        d[m.group(1) or m.group(2) or m.group(3)] = "f" if m.group(1) else "v"
    return d


def find(text: str, name: str, cls: list[str], call: bool) -> dict[str, list[int]]:
    hits: dict[str, list[int]] = {"c": [], "m": [], "s": []}
    for m in re.finditer(r"(?<![\w.])" + re.escape(name) + (r"(?=\()" if call else r"\b"), text):
        ls = text.rfind("\n", 0, m.start()) + 1
        if re.match(r"\s*(static\s+)?(func|var|const)\s+$", text[ls : m.start()]):
            continue
        hits[cls[m.start()]].append(m.start())
    return hits


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _line_starts(text: str) -> list[int]:
    """Offsets where each line of TEXT starts, built in one pass:
    _line_at(starts, pos) == line_of(text, pos), without rescanning
    the text per position."""
    return [0] + [m.end() for m in re.finditer("\n", text)]


def _line_at(starts: list[int], pos: int) -> int:
    return bisect_right(starts, pos)


def project_root(p: Path) -> Path:
    for d in [p.resolve().parent, *p.resolve().parents]:
        if (d / "project.godot").is_file():
            return d
    return Path.cwd()


def _read_from(path: Path, overlay: dict[Path, str] | None) -> str | None:
    """A file's text, from the overlay (unwritten outputs) when present."""
    if overlay is not None and path.resolve() in overlay:
        return overlay[path.resolve()]
    if not path.is_file():
        return None
    try:
        return docio.read_text(path).text
    except (OSError, UnicodeDecodeError):
        return None


# ---------------------------------------------------------------------------
# requal — qualify names that moved to helper modules after a split
# ---------------------------------------------------------------------------


def modules(
    text: str, path: Path, root: Path, overlay: dict[Path, str] | None = None
) -> dict[str, dict[str, str]]:
    """{preload alias: defs} for FILE's own preloads in its folder or cluster folder."""
    mods = {}
    for m in re.finditer(r'^const\s+(\w+)\s*(?::[^=]*)?:?=\s*preload\("res://([^"]+)"\)', text, re.M):
        f = root / m.group(2)
        here = path.resolve().parent
        body = _read_from(f, overlay)
        if body is not None and f.resolve() != path.resolve() and f.parent.resolve() in (here, here / path.stem):
            mods[m.group(1)] = defs(body)
    return mods


def auto_syms(
    text: str, path: Path, root: Path, overlay: dict[Path, str] | None = None
) -> tuple[list[tuple[str, str, bool]], list[str]]:
    """(name, module, call-only) triples a bare name should be qualified with."""
    own, mods = defs(text), modules(text, path, root, overlay)
    owners: dict[str, list[str]] = {}
    for mod, d in mods.items():
        for n in d:
            if n not in own:
                owners.setdefault(n, []).append(mod)
    cls = kinds(text)
    syms, notes = [], []
    for n, mm in sorted(owners.items()):
        kind = {mods[m][n] for m in mm}
        call = kind == {"f"}
        hits = find(text, n, cls, call)
        if not hits["c"] and not any(hits[k] for k in "ms"):
            continue
        if len(mm) > 1:
            notes.append(f"ambiguous {n}: {', '.join(mm)} (use --sym)")
            continue
        syms.append((n, mm[0], call))
    return syms, notes


def bad_callers(
    text: str, path: Path, root: Path, overlay: dict[Path, str] | None = None
) -> list[str]:
    """BAD-CALLER rows: names FILE defined at git HEAD, gone now, still called.

    Callers found: a preload alias or an autoload of FILE in any live .gd,
    a by-name call("name") / has_method("name") no other live script
    defines, and a .tscn [connection] method= in a scene using FILE.
    """
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return []
    try:
        old = subprocess.run(
            ["git", "show", f"HEAD:{rel}"], cwd=root, capture_output=True, check=True
        ).stdout.decode("utf-8-sig")
    except Exception:
        return []
    gone = set(defs(old)) - set(defs(text))
    if not gone:
        return []
    out = []
    alias = re.compile(
        r'(?:const|var)\s+(\w+)\s*(?::[^=]*)?:?=\s*(?:preload|load)\("res://' + re.escape(rel) + r'"\)'
    )
    pg = root / "project.godot"  # an autoload of FILE is a global alias in every script
    auto = (
        set(re.findall(r'^(\w+)="\*?res://' + re.escape(rel) + '"', pg.read_text(encoding="utf-8", errors="replace"), re.M))
        if pg.is_file()
        else set()
    )
    files = live_gd(root)
    elsewhere = set()
    for f in files:
        if f.resolve() == path.resolve():
            continue
        body = _read_from(f, overlay)
        if body is not None:
            elsewhere |= set(defs(body))
    strcall = re.compile(r"""(?:call_deferred|callv|call|has_method|Callable\(\s*\w+\s*,)\(?\s*["'](\w+)["']""")
    for f in files:
        if f.resolve() == path.resolve():
            continue
        t = _read_from(f, overlay)
        if t is None:
            continue
        starts = _line_starts(t)
        for a in {m.group(1) for m in alias.finditer(t)} | auto:
            for m in re.finditer(r"(?<![\w.])" + re.escape(a) + r"\.(\w+)", t):
                if m.group(1) in gone:
                    out.append(f"BAD-CALLER {_rel(root, f)}:{_line_at(starts, m.start())}: {a}.{m.group(1)}")
        for m in strcall.finditer(t):  # by-name call of a gone func no other live script defines
            if m.group(1) in gone and m.group(1) not in elsewhere:
                out.append(f"BAD-CALLER {_rel(root, f)}:{_line_at(starts, m.start())}: \"{m.group(1)}\" by name")
    for f in sorted(p for d in ("scenes", "scripts") for p in (root / d).rglob("*.tscn")):
        t = f.read_text(encoding="utf-8", errors="replace")
        if f'path="res://{rel}"' not in t:
            continue
        starts = _line_starts(t)
        for m in re.finditer(r'^\[connection [^\n]*method="(\w+)"', t, re.M):  # signal wired in the scene FILE is attached to
            if m.group(1) in gone:
                out.append(f"BAD-CALLER {_rel(root, f)}:{_line_at(starts, m.start())}: connection method=\"{m.group(1)}\"")
    return out


def _qualify_text(text: str, syms: list[tuple[str, str, bool]], include_all: bool) -> tuple[str, list[str]]:
    """Insert `Mod.` at each sym's code sites (and comment/string with --all)."""
    lines: list[str] = []
    # kinds() is computed once, not per sym: an insertion is `Mod.` —
    # no quote, backslash, # or newline — so it cannot open or close
    # a string or comment, every existing char keeps its class, and
    # the inserted run takes the class of the hit it precedes.
    cls = kinds(text)
    for n, mod, call in syms:
        h = find(text, n, cls, call)
        todo = h["c"] + (h["m"] + h["s"] if include_all else [])
        lines.append(f"{n} -> {mod}.{n}: code={len(h['c'])} comment={len(h['m'])} string={len(h['s'])}")
        starts = _line_starts(text)
        for k, label in (("m", "comment"), ("s", "string")):
            for pos in h[k]:
                lines.append(f"  {label} line {_line_at(starts, pos)}{'' if include_all else ' (left as is)'}")
        for pos in sorted(todo, reverse=True):
            text = text[:pos] + f"{mod}." + text[pos:]
            cls[pos:pos] = [cls[pos]] * (len(mod) + 1)
    return text, lines


def _gd_file(root: Path, file_arg: str, *, resolve: bool = False):
    """(path, text file) for a named GDScript file, or a Found
    refusal — the preamble both lint builders stand on: the
    file must be named, exist, resolve inside the tree, and
    read. split passes resolve=True (its outputs are written
    relative to the real location); requal reads the path as
    named."""
    cand = Path(file_arg)
    path = cand if cand.is_absolute() else root / cand
    if resolve:
        path = path.resolve()
    if not file_arg or not path.is_file():
        return _fail([f"want a GDScript file, got {file_arg or '(none)'!r}."], file=file_arg)
    if not _under_root(root, path):
        return _fail([f"{file_arg} resolves outside the tree at {root}; refused."], file=file_arg)
    try:
        tf = docio.read_text(path)
    except (OSError, UnicodeDecodeError) as exc:
        return _fail([f"cannot read {file_arg}: {exc}"], file=file_arg)
    return path, tf


def build_requal(root: Path, file_arg: str, opts: dict) -> Found:
    """opts: sym (list[str]), check, all, dry_run."""
    if not root.is_dir():
        return _missing_root(root, "a file to requalify")
    got = _gd_file(root, file_arg)
    if isinstance(got, Found):
        return got
    path, tf = got
    text = tf.text
    sym_specs: list[str] = opts.get("sym") or []
    if sym_specs:
        syms = []
        for spec in sym_specs:
            if "=" not in spec:
                return _fail([f"bad --sym {spec!r} (want NAME=Mod)."], file=file_arg)
            n, mod = spec.split("=", 1)
            syms.append((n[:-2] if n.endswith("()") else n, mod, n.endswith("()")))
        notes: list[str] = []
    else:
        syms, notes = auto_syms(text, path, root)
    lines = [f"note {n}" for n in notes]
    if opts.get("check"):
        cls, bad = kinds(text), 0
        starts = _line_starts(text)
        for n, mod, call in syms:
            h = find(text, n, cls, call)
            for pos in h["c"]:
                bad += 1
                lines.append(f"BARE {_rel(root, path)}:{_line_at(starts, pos)}: {n} (use {mod}.{n})")
        for row in bad_callers(text, path, root):
            bad += 1
            lines.append(row)
        lines.append(f"check: problems={bad}")
        return Found(
            lines=lines,
            status="FAIL" if bad else "PASS",
            fields={"mode": "check", "problems": bad, "file": _rel(root, path)},
        )
    new_text, qlines = _qualify_text(text, syms, bool(opts.get("all")))
    lines += qlines
    changed = 1 if new_text != text else 0
    if changed and not opts.get("dry_run"):
        data = docio.render(new_text, eol=tf.eol, bom=tf.bom)
        try:
            _write_all({path: data})
        except OSError as exc:
            return _fail(lines + [f"write failed, original restored: {exc}"], file=file_arg)
    return _pass(
        lines,
        mode="rewrite",
        syms=len(syms),
        changed=changed,
        dry_run=bool(opts.get("dry_run")),
        file=_rel(root, path),
    )


# ---------------------------------------------------------------------------
# split — split a GDScript into a facade plus helper modules
# ---------------------------------------------------------------------------

HOSTCALLS = (
    "get_tree get_node get_node_or_null get_viewport get_window add_child remove_child queue_free "
    "get_children get_child get_child_count get_parent get set has_method call call_deferred "
    "is_inside_tree create_tween set_process set_process_input set_physics_process add_to_group remove_from_group "
    "is_in_group tr tr_n emit_signal connect disconnect is_connected get_meta set_meta has_meta notification "
    "to_global to_local look_at get_instance_id is_queued_for_deletion find_child get_index "
    "is_processing is_physics_processing set_process_unhandled_input is_visible_in_tree"
).split()
HOSTVALS = frozenset(HOSTCALLS) - {"get", "set", "call"}  # bare (no `(`) = a bound Callable: tw.finished.connect(queue_free)
HOSTPROPS = frozenset(
    (
        "position global_position rotation global_rotation scale transform global_transform basis "
        "visible name owner modulate process_mode"
    ).split()
)  # bare Node/Node3D/CanvasItem members
STRCALL = re.compile(r"(?:call_deferred|callv|call|has_method)\(\s*[\"'](\w+)[\"']")

START = re.compile(
    r"^(?P<func>(?:static\s+)?func\s+(?P<fn>\w+))|^const\s+(?P<cn>\w+)|^(?:@[\w()\", ]+\s+)?(?:static\s+)?var\s+(?P<vn>\w+)"
    r"|^(?:extends|class_name|signal|enum|class|@)\b"
)


def parse_items(text: str):
    """-> items: dicts kind(pre/func/const/var/other) name lines."""
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if START.match(l)]
    for k, i in enumerate(starts):  # pull directly-attached comment lines up to this item
        j = i
        floor = starts[k - 1] + 1 if k else 0
        while j - 1 >= floor and lines[j - 1].startswith("#"):
            j -= 1
        starts[k] = j
    items = []
    if starts and starts[0] > 0:
        items.append({"kind": "pre", "name": None, "lines": lines[: starts[0]]})
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        block = lines[i:end]
        head = next(l for l in block if not l.startswith("#"))
        m = START.match(head)
        kind, name = ("other", None)
        if m.group("fn"):
            kind, name = "func", m.group("fn")
        elif m.group("cn"):
            kind, name = "const", m.group("cn")
        elif m.group("vn"):
            kind, name = "var", m.group("vn")
        items.append(
            {"kind": kind, "name": name, "lines": block, "static": head.startswith("static") if kind == "func" else None}
        )
    return items


def _body(it) -> str:
    return "\n".join(it["lines"])


def _refs(it, names) -> set[str]:
    t = _body(it)
    cls = kinds(t)
    out = set()
    for n, k in names.items():
        for m in re.finditer(r"(?<![\w.])" + re.escape(n) + (r"(?=\()" if k == "func" else r"\b"), t):
            ls = t.rfind("\n", 0, m.start()) + 1
            if cls[m.start()] == "c" and not re.match(r"\s*(static\s+)?(func|var|const)\s+$", t[ls : m.start()]):
                out.add(n)
                break
    return out - {it["name"]}


def _host_body(it, facade, owner, inst, pre, stem, alias, htype="Node"):
    """Rewrite an instance func into a static host-first func -> (text, helper stems used)."""
    t = _body(it)
    cls = kinds(t)
    deps = set()
    loc = set(re.findall(r"\b(?:var|const|for)\s+(\w+)", t)) | set(re.findall(r"[(,]\s*(\w+)\s*[:,)=]", t[: t.index(":\n")]))
    head = re.search(r"^[ \t]*(?:static\s+)?func\s+" + re.escape(it["name"]) + r"\(", t, re.M)
    if "host" in loc:
        raise Refused(f"{it['name']} has a local or param named host (the injected node param); rename it first")
    out, last = [], 0
    for m in re.finditer(r"(?<![\w.$%&@\"'])[A-Za-z_]\w*", t):
        if cls[m.start()] != "c" or m.start() < head.end():
            continue
        n, e = m.group(), m.end()
        call = t[e : e + 1] == "("
        ls = t.rfind("\n", 0, m.start()) + 1
        if re.match(r"\s*(static\s+)?(func|var|const)\s+$", t[ls : m.start()]) or re.search(r"\bfor\s+$", t[ls : m.start()]):
            continue
        rep_ = None
        if n == "self":
            rep_ = "host"
        elif n in inst:
            if not call:
                raise Refused(f"{it['name']} uses func {n} without '('; wrap it by hand")
            q = "" if owner[n] == stem else alias[owner[n]] + "."
            if q:
                deps.add(owner[n])
            rep_ = q + n + "(host" + ("" if t[e + 1 : e + 2] == ")" else ", ")
            e += 1
        elif n in facade and n not in owner and not (facade[n] == "const" and n in pre):
            if n in loc:
                raise Refused(f"{it['name']} has a local named like facade {n}; rename it first")
            if facade[n] == "func" and not call:
                raise Refused(f"{it['name']} uses func {n} without '('; wrap it by hand")
            rep_ = "host." + n
        elif ((n in HOSTCALLS and call) or (not call and (n in HOSTVALS or n in HOSTPROPS))) and n not in loc and n not in facade:
            rep_ = "host." + n
        if rep_:
            out.append(t[last : m.start()] + rep_)
            last = e
    out.append(t[last:])
    t = "".join(out)
    code = kinds(t)
    used_host = any(code[m.start()] == "c" for m in re.finditer(r"\bhost\b", t))
    host_name = "host" if used_host or "_host" in loc else "_host"
    t = t[: head.start()] + re.sub(
        r"^([ \t]*)(?:static\s+)?func\s+(\w+)\(\)?",
        lambda k: k.group(1) + "static func " + k.group(2) + ("(%s: %s)" if k.group(0).endswith(")") else "(%s: %s, ") % (host_name, htype),
        t[head.start() :],
        count=1,
        flags=re.M,
    )
    return t, deps


def _sig_of(it):
    b = _body(it)
    i0 = b.index("(", b.index("func"))
    d = 0
    i1 = len(b) - 1
    for k in range(i0, len(b)):
        d += (b[k] == "(") - (b[k] == ")")
        if d == 0:
            i1 = k
            break
    e = b.index(":\n", i1) if ":\n" in b[i1:] else len(b)
    sig = b[: e + 1]
    inner, depth, cur, params = b[i0 + 1 : i1], 0, "", []
    for ch in inner:
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == "," and depth == 0:
            params.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        params.append(cur)
    names = [re.match(r"\s*(\w+)", p).group(1) for p in params]
    ret = re.search(r"->\s*(\w+)", b[i1:e])
    return sig, names, (ret.group(1) if ret else None)


def _outside(path: Path, root: Path) -> collections.Counter:
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    alias = re.compile(r'(?:const|var)\s+(\w+)\s*(?::[^=]*)?:?=\s*(?:preload|load)\("res://' + re.escape(rel) + r'"\)')
    cnt: collections.Counter = collections.Counter()
    for f in live_gd(root):
        if f.resolve() == path.resolve():
            continue
        t = f.read_text(encoding="utf-8-sig", errors="replace")
        for a in {m.group(1) for m in alias.finditer(t)}:
            for m in re.finditer(r"\b" + re.escape(a) + r"\.(\w+)", t):
                cnt[m.group(1)] += 1
    return cnt


def _outside_strs(root: Path) -> collections.Counter:
    cnt: collections.Counter = collections.Counter()
    for f in [*live_gd(root), *iter_gd(root, sub="tests")]:
        cnt.update(STRCALL.findall(f.read_text(encoding="utf-8-sig", errors="replace")))
    return cnt


def _camel(s: str) -> str:
    return "".join(w.capitalize() for w in s.split("_") if w)


def _helper_dir(path: Path, in_folder: bool = False) -> tuple[Path, str]:
    """(folder for new helpers, cluster stem). Facade beside its folder -> `<dir>/<stem>/`; a helper
    already inside a cluster folder (`<dir>/<stem>/x.gd` with `<dir>/<stem>.gd` present, or --in-folder
    for facade-less families) -> the same folder."""
    par = path.resolve().parent
    if path.stem != par.name and ((par.parent / (par.name + ".gd")).is_file() or in_folder):
        return par, par.name
    return par / path.stem, path.stem


def _split_build(items, plan, path: Path, root: Path, in_folder: bool = False):
    """The demo's split planner: {path: new text} for the facade + helpers, and the alias map.

    Raises Refused (nothing written) on the demo's error conditions:
    unknown or twice-listed names, moved code using a facade-only name,
    a facade func used as a bare callable, a local shadowing a facade
    name, helper cycles.
    """
    names = {it["name"]: it["kind"] for it in items if it["name"]}
    owner = {}
    for stem, lst in plan.items():
        for n in lst:
            if n not in names:
                raise Refused(f"{n} (helper {stem}) is not a top-level func/const/var")
            if n in owner:
                raise Refused(f"{n} listed twice")
            owner[n] = stem
    byname = {it["name"]: it for it in items if it["name"]}
    ext_m = re.search(
        r"^extends\s+(\w+)", "\n".join(l for it in items if it["kind"] in ("pre", "other") for l in it["lines"]), re.M
    )
    htype = ext_m.group(1) if ext_m else "Node"
    inst = {n for n in owner if byname[n]["kind"] == "func" and not byname[n]["static"]}
    base = path.stem
    alias = {}
    for stem in plan:
        a = _camel(stem[len(base) + 1 :] if stem.startswith(base + "_") else stem)
        alias[stem] = a if a not in names else a + "S"
    preloads = {it["name"]: it for it in items if it["kind"] == "const" and "preload(" in _body(it)}
    pre_unmoved = {n: it for n, it in preloads.items() if n not in owner}
    dep = {s: set() for s in plan}
    copy = {s: [] for s in plan}
    htxt = {}
    for n in sorted(inst):
        htxt[n], ds = _host_body(byname[n], names, owner, inst, pre_unmoved, owner[n], alias, htype)
        dep[owner[n]] |= {d for d in ds if d != owner[n]}
    for n, stem in owner.items():
        for r in sorted(_refs(byname[n], {k: v for k, v in names.items() if k != n})):
            if owner.get(r) == stem or (n in inst and r not in owner and r not in pre_unmoved):
                continue
            if r in owner:
                dep[stem].add(owner[r])
            elif r in pre_unmoved:
                if r not in copy[stem]:
                    copy[stem].append(r)
            else:
                raise Refused(f"moved {n} ({stem}) uses facade-only {names[r]} {r}; add {r} to the plan")
    for s in plan:  # cycle check
        seen, stack = set(), [s]
        while stack:
            for d in dep[stack.pop()]:
                if d == s:
                    raise Refused(f"helper cycle through {s}")
                if d not in seen:
                    seen.add(d)
                    stack.append(d)
    ext = _outside(path, root)
    strs = _outside_strs(root)
    hdir, hstem = _helper_dir(path, in_folder)
    taken = {f.stem for f in live_gd(root)} - {s for s in plan if (hdir / (s + ".gd")).exists()}
    fname = helper_basenames(hstem, list(plan), taken)
    hres = {s: f"res://{(hdir / (fname[s] + '.gd')).relative_to(root.resolve()).as_posix()}" for s in plan}
    out = {}
    for stem, lst in plan.items():
        parts = [f"extends Object\n\n## Split from {path.name}: {', '.join(lst[:3])}{'...' if len(lst) > 3 else ''}.\n"]
        for r in copy[stem]:
            parts.append(_body(preloads[r]).rstrip("\n"))
        for d in sorted(dep[stem]):
            parts.append(f'const {alias[d]} := preload("{hres[d]}")')
        pre = "\n".join(parts[1:])
        decls = [_body(byname[n]) for n in lst if byname[n]["kind"] != "func"]
        funcs = [htxt.get(n) or _body(byname[n]) for n in lst if byname[n]["kind"] == "func"]
        txt = parts[0] + "\n" + (pre + "\n\n" if pre else "") + ("\n".join(decls) + "\n\n" if decls else "") + "\n".join(funcs)
        out[hdir / (fname[stem] + ".gd")] = txt
    fac, added = [], False
    bound = set()
    for it in items:
        if it["name"] in owner:
            continue
        text = _body(it)
        cls = kinds(text)
        for n in inst & owner.keys():
            if any(cls[m.start()] == "c" for m in re.finditer(r"(?<![\w.])" + re.escape(n) + r"\b(?!\s*\()", text)):
                bound.add(n)
    keep = {
        n
        for n in owner
        if byname[n]["kind"] == "func" and (not n.startswith("_") or ext[n] or n in bound or (n in inst and strs[n]))
    }
    hostcall = re.compile(
        r"(?<![\w.$\"'])(" + "|".join(sorted(re.escape(n) for n in inst if n in owner and n not in keep) or ["(?!x)x"]) + r")\((\)?)"
    )
    new_pre = "\n".join(f'const {alias[s]} := preload("{hres[s]}")' for s in plan)
    last_pre = max([i for i, it in enumerate(items) if it["name"] in preloads and it["name"] not in owner], default=-1)
    if last_pre < 0:
        last_pre = max([i for i, it in enumerate(items) if it["kind"] in ("pre", "other")], default=-1)
    for i, it in enumerate(items):
        n = it["name"]
        if n in owner:
            if it["kind"] == "func" and n in keep:
                sig, args, ret = _sig_of(it)
                if n in inst:
                    args = ["self"] + args
                call = f"{alias[owner[n]]}.{n}({', '.join(args)})"
                if re.search(r"(?<![\w.])await\b", _body(it)):  # coroutine: keep the delegate awaiting it
                    call = "await " + call
                fac.append(sig + "\n\t" + ("" if ret == "void" else "return ") + call + "\n")
            elif it["kind"] == "const" and (
                ext[n] or any(re.search(r"(?<![\w.])" + n + r"\b", _body(o)) for o in items if o["name"] not in owner)
            ):
                fac.append(f"const {n} := {alias[owner[n]]}.{n}")
        else:  # a moved instance func with no delegate is called as Mod.f(self, ...) from the facade
            fac.append(
                hostcall.sub(
                    lambda k: f"{alias[owner[k.group(1)]]}.{k.group(1)}(self" + (")" if k.group(2) else ", "), _body(it)
                )
            )
        if i == last_pre:
            fac.append(new_pre)
            added = True
    if not added:
        fac.insert(0, new_pre)
    out[path] = "\n".join(fac)
    return out, alias


def _split_list_lines(items, path: Path, root: Path) -> list[str]:
    names = {it["name"]: it["kind"] for it in items if it["name"]}
    ext = _outside(path, root)
    lines = []
    for it in items:
        if not it["name"]:
            continue
        sz = len(_body(it).encode()) + len(it["lines"])
        r = sorted(_refs(it, names))
        extra = f" ext={ext[it['name']]}" if ext[it["name"]] else ""
        lines.append(f"{it['kind']:5} {it['name']:<28}{sz:>6}B uses={r}{extra}")
    return lines


def _line_missing(before: str, out_texts: list[str], alias: dict) -> tuple[int, list[str]]:
    """The demo's line-multiset check: no source line may vanish in a split."""
    strip = re.compile(
        r"\b(" + "|".join(alias.values()) + r")\.|\b_?host(: \w+)?(\.|, ?)?|\bself\b,? ?|^static ", re.M
    )
    ign = ("extends", "##", "const ")

    def lines(t):
        return collections.Counter(
            l.strip() for l in strip.sub("", t).split("\n") if l.strip() and not l.strip().startswith(ign)
        )

    new = "\n".join(out_texts)
    miss = lines(before) - lines(new)
    return sum(miss.values()), list(miss)[:3]


def _split_normalize(t: str) -> str:
    """The demo split writer's normalization: blank runs capped, one trailing newline."""
    return re.sub(r"\n{3,}", "\n\n", t).rstrip("\n") + "\n"


def build_split(root: Path, file_arg: str, opts: dict) -> Found:
    """opts: plan (path str), list, in_folder, dry_run."""
    if not root.is_dir():
        return _missing_root(root, "a file to split")
    got = _gd_file(root, file_arg, resolve=True)
    if isinstance(got, Found):
        return got
    path, tf = got
    items = parse_items(tf.text)
    if opts.get("list") or not opts.get("plan"):
        lines = _split_list_lines(items, path, root)
        return Found(lines=lines, status="INFO", fields={"mode": "list", "items": len(items), "file": _rel(root, path)})
    plan_arg = str(opts["plan"])
    plan_path = Path(plan_arg)
    if not plan_path.is_file() and not plan_path.is_absolute():
        plan_path = root / plan_arg
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _fail([f"cannot read plan {plan_arg}: {exc}"], file=file_arg)
    if not isinstance(plan, dict) or not all(
        isinstance(k, str) and isinstance(v, list) and all(isinstance(n, str) for n in v) for k, v in plan.items()
    ):
        return _fail(["plan must be a JSON object mapping helper key -> [names to move]."], file=file_arg)
    try:
        out, alias = _split_build(items, plan, path, root, bool(opts.get("in_folder")))
    except Refused as exc:
        return _fail([f"refused, nothing written: {exc}"], file=file_arg)
    # In-memory requal: qualify cross-references among the outputs, then
    # check nothing bare and no outside caller is left dangling — all
    # before a byte is written (the demo ran this after writing).
    overlay = {p.resolve(): t for p, t in out.items()}
    problems: list[str] = []
    for p in list(out):
        syms, _notes = auto_syms(out[p], p, root, overlay)
        new_text, _ = _qualify_text(out[p], syms, False)
        out[p] = new_text
        overlay[p.resolve()] = new_text
    for p, t in out.items():
        syms, _notes = auto_syms(t, p, root, overlay)
        cls = kinds(t)
        starts = _line_starts(t)
        for n, mod, call in syms:
            for pos in find(t, n, cls, call)["c"]:
                problems.append(f"BARE {_rel(root, p)}:{_line_at(starts, pos)}: {n} (use {mod}.{n})")
        problems += bad_callers(t, p, root, overlay)
    if problems:
        return _fail(
            ["refused, nothing written: the split result does not requalify cleanly:"] + problems,
            file=file_arg,
            problems=len(problems),
        )
    missing, examples = _line_missing(tf.text, list(out.values()), alias)
    if missing:
        return _fail(
            [f"refused, nothing written: line-multiset check loses {missing} line(s), e.g. {examples}"],
            file=file_arg,
            line_missing=missing,
        )
    before = path.stat().st_size
    writes = {p: docio.render(_split_normalize(t), eol=tf.eol, bom=tf.bom) for p, t in out.items()}
    if opts.get("dry_run"):
        lines = [
            f"would write {_rel(root, p)}  ~{len(data)}B" + (f"  (was {before}B)" if p == path else "")
            for p, data in writes.items()
        ]
        lines.append("checks: requal clean, line-multiset missing=0 (compile check runs after a real write)")
        return _pass(lines, mode="plan", dry_run=True, files=len(out), file=_rel(root, path))
    try:
        backups = _write_all(writes)
    except OSError as exc:
        return _fail([f"write failed; every file restored: {exc}"], file=file_arg)
    lines = [f"{len(data):>7}B {_rel(root, p)}" + (f"  (was {before}B)" if p == path else "") for p, data in writes.items()]
    lines.append("line-multiset: missing=0")
    lines.append("requal --check problems in 0 file(s)")
    compile_state = "skipped"
    if not (root / "project.godot").is_file():
        lines.append("compile check skipped: no project.godot at the root")
    elif gates.godot_bin() is None:
        lines.append("compile check skipped: no Godot binary found (see gameright prove deps)")
    else:
        found = gates.gd_load(root, files=[_rel(root, p) for p in writes])
        if found.status == "FAIL":
            _restore(backups)
            lines.append("compile (gameright prove gd-load): FAIL — rolled back, every file restored")
            lines += found.lines[:6]
            return _fail(lines, mode="plan", files=len(out), compile_fail=1, file=_rel(root, path))
        compile_state = "pass"
        lines.append("compile (gameright prove gd-load): PASS")
    return _pass(
        lines,
        mode="plan",
        files=len(out),
        requal_bad=0,
        line_missing=0,
        compile=compile_state,
        file=_rel(root, path),
    )


# ---------------------------------------------------------------------------
# move — move or rename a facade cluster and rewrite references
# ---------------------------------------------------------------------------

SCAN_ROOTS = ("scripts", "design", "scenes", "assets", "tools", ".grok", ".github")
SCAN_FILES = ("project.godot", "AGENTS.md", "README.md", "BOT.md", "GROK-BOT.md", "export_presets.cfg")
SCAN_SUFFIXES = {".gd", ".tscn", ".tres", ".gdshader", ".md", ".json", ".godot", ".cfg", ".txt", ".py", ".yml", ".yaml"}
MOVE_SKIP_PREFIXES = (*(d + "/" for d in SKIP_PARTS), "design/changelog/", "_logs/")  # root-relative
MOVE_SKIP_FILES = ("scripts/data/changelog.json",)  # the demo also skipped its own source file; gameright lives outside the tree
RELPATH = re.compile(r"""\b(?:preload|load|ResourceLoader\.load)\(\s*["'](?!res://|uid://|user://)([^"':%{}]+\.\w+)["']""")
_BARE_LB = r"(?<![A-Za-z0-9_/.\-])"
_BARE_LA = r"(?![A-Za-z0-9_])"


def _list_cluster(from_dir: Path, stem: str) -> list[Path]:
    """Facade `<from_dir>/<stem>.gd` + helpers in `<from_dir>/<stem>/*.gd`, plus legacy loose `<stem>_*.gd`."""
    files = []
    for p in sorted(from_dir.glob("*.gd")):
        if p.name == f"{stem}.gd" or p.name.startswith(f"{stem}_"):
            files.append(p)
    sub = from_dir / stem
    if sub.is_dir():
        files += sorted(sub.glob("*.gd"))
    return files


def _build_moves(files: list[Path], to_dir: Path, stem: str = "") -> list[tuple[Path, Path]]:
    """`stem` set (--stem mode): helpers that live in `<stem>/` keep that folder under to_dir."""
    moves = []
    for src in files:
        dst = to_dir / (stem if stem and src.parent.name == stem and src.stem != stem else "") / src.name
        moves.append((src, dst))
        uid = Path(str(src) + ".uid")
        if uid.exists():
            moves.append((uid, Path(str(dst) + ".uid")))
    return moves


def _rename_basenames(moves: list[tuple[Path, Path]]) -> list[tuple[str, str]]:
    """(old basename, new basename) for moves whose file name changed."""
    out = []
    for src, dst in moves:
        if src.suffix == ".gd" and src.name != dst.name:
            out.append((src.name, dst.name))
    return out


def _rewrite_text(text: str, pairs: list[tuple[str, str]], names: list[tuple[str, str]]) -> str:
    if pairs:
        table = dict(pairs)
        rx = re.compile("|".join(re.escape(o) for o, _ in sorted(pairs, key=lambda t: len(t[0]), reverse=True)))
        text = rx.sub(lambda m: table[m.group(0)], text)
    if names:
        table = dict(names)
        rx = re.compile(
            _BARE_LB + "(" + "|".join(re.escape(o) for o, _ in sorted(names, key=lambda t: len(t[0]), reverse=True)) + ")" + _BARE_LA
        )
        text = rx.sub(lambda m: table[m.group(1)], text)
    return text


def _rewrite_map(root: Path, moves: list[tuple[Path, Path]]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for src, dst in moves:
        if src.suffix != ".gd":
            continue
        pairs.append(("res://" + _rel(root, src), "res://" + _rel(root, dst)))
        pairs.append((_rel(root, src), _rel(root, dst)))  # docs / code-map bare paths
    pairs.sort(key=lambda t: len(t[0]), reverse=True)
    return pairs


def _iter_text_files(root: Path) -> list[Path]:
    out: list[Path] = []
    seen: set[Path] = set()
    for name in SCAN_FILES:
        p = root / name
        if p.exists():
            out.append(p)
            seen.add(p.resolve())
    for root_name in SCAN_ROOTS:
        base = root / root_name
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in SCAN_SUFFIXES:
                continue
            s = str(p).replace("\\", "/")
            if _rel(root, p).startswith(MOVE_SKIP_PREFIXES) or _rel(root, p) in MOVE_SKIP_FILES or "/__pycache__/" in s:
                continue
            rp = p.resolve()
            if rp in seen:
                continue
            seen.add(rp)
            out.append(p)
    for p in [*root.glob("*.tscn"), *root.glob("*.md")]:
        rp = p.resolve()
        if rp not in seen:
            out.append(p)
            seen.add(rp)
    return out


def _virtual_view(
    root: Path,
    moves: list[tuple[Path, Path]],
    pairs: list[tuple[str, str]],
    names: list[tuple[str, str]],
    wrapper: bool,
) -> tuple[dict[Path, str], dict[Path, str]]:
    """The post-move tree, in memory: {post-move path: rewritten text} and originals.

    Every scanned file appears at its post-move path with its rewritten
    text, so the residual scan can run *before* anything moves — the
    demo scanned the real tree after moving and could only report.
    """
    move_map = {src.resolve(): dst.resolve() for src, dst in moves}
    view: dict[Path, str] = {}
    originals: dict[Path, str] = {}
    for path in _iter_text_files(root):
        try:
            text = path.read_bytes().decode("utf-8")
        except Exception:
            continue
        dest = move_map.get(path.resolve(), path.resolve())
        view[dest] = _rewrite_text(text, pairs, names)
        originals[dest] = text
    if wrapper:
        for src, dst in moves:
            if src.suffix == ".gd":
                view[src.resolve()] = f'extends "res://{_rel(root, dst)}"\n'
    return view, originals


def _find_residuals(
    root: Path,
    view: dict[Path, str],
    pairs: list[tuple[str, str]],
    moves: list[tuple[Path, Path]],
    wrapper_sources: set[Path],
) -> list[str]:
    """Old paths left anywhere (res:// or bare), and relative preload/load paths that no longer resolve."""
    residuals = []
    rx = [(o, re.compile(r"(?<![A-Za-z0-9_/.\-])" + re.escape(o) + r"(?![A-Za-z0-9_])")) for o, _ in pairs]
    moved_sources = {src.resolve() for src, _ in moves}
    for path in sorted(view, key=lambda p: _rel(root, p)):
        text = view[path]
        for old, r in rx:
            hit = old in text if old.startswith("res://") else bool(r.search(text.replace("res://" + old, "")))
            if hit:
                residuals.append(f"{_rel(root, path)} still has {old}")
        if path.suffix == ".gd":
            for m in RELPATH.finditer(text):
                target = (path.parent / m.group(1)).resolve()
                if target not in view and not (target.exists() and target not in moved_sources):
                    residuals.append(
                        f"{_rel(root, path)} relative {m.group(0)!s}) no longer resolves; use a res:// path"
                    )
    if wrapper_sources:
        keep = {_rel(root, s) for s in wrapper_sources}
        residuals = [
            r for r in residuals if not any(r.startswith(f"{k} still has ") for k in keep)
        ]
    return residuals


def _record_move_run(root: Path, report: list[str], status: str, note: str) -> str:
    """Write the run report in the tree's _logs layout (read by `gameright look summary move-cluster`)."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    job_dir = root / "_logs" / "move-cluster"
    job_dir.mkdir(parents=True, exist_ok=True)
    name = f"{stamp}-move-cluster.txt"
    body = "\n".join(report) + f"\nRESULT {status} {note}\n"
    (job_dir / name).write_text(body, encoding="utf-8")
    index = job_dir / "index.txt"
    old = index.read_text(encoding="utf-8") if index.is_file() else "# stamp\tstatus\tfile\tnote\n"
    row = f"{stamp}\t{status}\t{name}\t{note}\n"
    if old.startswith("#") and "\n" in old:  # newest first, under the header line
        head, _, rest = old.partition("\n")
        index.write_text(head + "\n" + row + rest, encoding="utf-8")
    else:
        index.write_text(row + old, encoding="utf-8")
    return f"_logs/move-cluster/{name}"


def build_move(root: Path, opts: dict) -> Found:
    """opts: stem, from_dir, to_dir, files, plan, map, list_cluster, wrapper, no_git, dry_run."""
    if not root.is_dir():
        return _missing_root(root, "a tree to move scripts in")
    root = root.resolve()
    dry_run = bool(opts.get("dry_run"))

    def resolve_arg(arg: str) -> Path:
        p = Path(arg)
        return (p if p.is_absolute() else root / p).resolve()

    if opts.get("list_cluster"):
        fac = resolve_arg(str(opts["list_cluster"]))
        lines = [_rel(root, f) for f in _list_cluster(fac.parent, fac.stem)]
        return Found(lines=lines, status="INFO", fields={"mode": "list-cluster", "files": len(lines)})

    names: list[tuple[str, str]] = []
    moves: list[tuple[Path, Path]] = []
    try:
        if opts.get("map"):
            map_path = Path(str(opts["map"]))
            if not map_path.is_file() and not map_path.is_absolute():
                map_path = root / str(opts["map"])
            try:
                raw = json.loads(map_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise Refused(f"cannot read map {opts['map']}: {exc}")
            if not isinstance(raw, dict):
                raise Refused("map must be a JSON object of {old_file: new_file}")
            for old, new in raw.items():
                src = resolve_arg(str(old))
                dst = resolve_arg(str(new))
                if not src.is_file():
                    raise Refused(f"missing file: {old}")
                moves.append((src, dst))
                uid = Path(str(src) + ".uid")
                if uid.exists():
                    moves.append((uid, Path(str(dst) + ".uid")))
            names = _rename_basenames(moves)
        elif opts.get("plan"):
            plan_path = Path(str(opts["plan"]))
            if not plan_path.is_file() and not plan_path.is_absolute():
                plan_path = root / str(opts["plan"])
            try:
                plan = json.loads(plan_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise Refused(f"cannot read plan {opts['plan']}: {exc}")
            if not isinstance(plan, dict) or not all(
                isinstance(k, str) and isinstance(v, list) and all(isinstance(n, str) for n in v)
                for k, v in plan.items()
            ):
                raise Refused("plan must be a JSON object of {to_dir: [file, ...]}")
            for dest, paths in plan.items():
                dest_dir = resolve_arg(str(dest))
                grp = []
                for f in paths:
                    fp = resolve_arg(str(f))
                    if not fp.is_file():
                        raise Refused(f"missing file: {f}")
                    grp.append(fp)
                moves += _build_moves(grp, dest_dir)
        else:
            if not opts.get("to_dir"):
                return _fail(["need --to-dir or --plan or --map; nothing moved."])
            to_dir = resolve_arg(str(opts["to_dir"]))
            file_args: list[str] = opts.get("files") or []
            if file_args:
                files = []
                for f in file_args:
                    p = resolve_arg(f)
                    if not p.exists() and opts.get("from_dir"):
                        # The demo's cluster workflow names files bare,
                        # relative to the cluster dir (--from-dir).
                        alt = resolve_arg(str(opts["from_dir"])) / f
                        if alt.exists():
                            p = alt
                    if not p.exists():
                        raise Refused(f"missing file: {f}")
                    files.append(p)
                moves = _build_moves(files, to_dir)
            else:
                if not opts.get("stem") or not opts.get("from_dir"):
                    return _fail(["need --stem/--from-dir or --files; nothing moved."])
                from_dir = resolve_arg(str(opts["from_dir"]))
                files = _list_cluster(from_dir, str(opts["stem"]))
                if not files:
                    raise Refused(
                        f"no cluster files for stem={opts['stem']} in {_rel(root, from_dir)}; "
                        "check --stem/--from-dir (--list-cluster FACADE shows a facade and its helpers)"
                    )
                moves = _build_moves([f.resolve() for f in files], to_dir, str(opts["stem"]))
    except Refused as exc:
        return _fail([f"refused, nothing moved: {exc}"])

    files = [s for s, _ in moves if s.suffix == ".gd"]
    # Preflight: every refusal the demo discovered mid-move, checked up front.
    seen_dst: set[Path] = set()
    for src, dst in moves:
        if not _under_root(root, src) or not _under_root(root, dst):
            return _fail([f"refused, nothing moved: {_rel(root, src)} -> {_rel(root, dst)} leaves the tree."])
        if src == dst:
            return _fail([f"refused, nothing moved: {_rel(root, src)} would move onto itself."])
        if dst.resolve() in seen_dst:
            return _fail([f"refused, nothing moved: two files would land on {_rel(root, dst)}."])
        seen_dst.add(dst.resolve())
        if dst.exists():
            return _fail([f"refused, nothing moved: destination exists: {_rel(root, dst)}"])
    if not opts.get("no_git") and not dry_run:
        probe = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            return _fail(
                ["refused, nothing moved: this tree is not a git work tree, so git mv cannot run.",
                 "Pass --no-git to move with plain renames instead."]
            )
    pairs = _rewrite_map(root, moves)
    wrapper_sources = {src for src, _ in moves if src.suffix == ".gd"} if opts.get("wrapper") else set()
    view, originals = _virtual_view(root, moves, pairs, names, bool(opts.get("wrapper")))
    residuals = _find_residuals(root, view, pairs, moves, wrapper_sources)
    changed = sorted(
        _rel(root, p)
        for p in view
        if p in originals and view[p] != originals[p] and p not in wrapper_sources
    )

    report = [
        f"move cluster {datetime.now().astimezone().isoformat()}",
        "root=.",
        f"dry_run={dry_run} wrapper={bool(opts.get('wrapper'))}",
        f"files={len(files)} moves={len(moves)} rewrite_pairs={len(pairs)}",
        "",
        "## moves",
        *[f"{_rel(root, s)} -> {_rel(root, d)}" for s, d in moves],
        "",
        f"## rewrites files={len(changed)}",
        *changed,
    ]
    if opts.get("wrapper"):
        report += ["", f"## wrappers files={len(wrapper_sources)}", *sorted(_rel(root, s) for s in wrapper_sources)]
    report += ["", f"## residuals count={len(residuals)}", *residuals[:50]]

    if residuals:
        return _fail(
            report + ["refused, nothing moved: references would be left dangling (see residuals)."],
            moved=0,
            rewrite_files=len(changed),
            residuals=len(residuals),
            dry_run=dry_run,
        )
    if dry_run:
        return _pass(report, moved=0, rewrite_files=len(changed), residuals=0, dry_run=True)

    # Apply: moves first, then the rewrites at their post-move paths, then
    # wrappers. Any failure rolls the whole op back.
    done_moves: list[tuple[Path, Path]] = []
    written: dict[Path, bytes | None] = {}
    try:
        for src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if opts.get("no_git"):
                src.rename(dst)
            else:
                subprocess.run(["git", "mv", "--", str(src), str(dst)], cwd=root, check=True, capture_output=True)
            done_moves.append((src, dst))
        for post, text in view.items():
            if post in originals and text != originals[post] and post not in wrapper_sources:
                written[post] = post.read_bytes() if post.is_file() else None
                post.write_bytes(text.encode("utf-8"))
        for src in sorted(wrapper_sources, key=lambda p: _rel(root, p)):
            dst = dict(moves)[src]
            written[src] = None
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_text(f'extends "res://{_rel(root, dst)}"\n', encoding="utf-8", newline="\n")
    except (OSError, subprocess.CalledProcessError) as exc:
        _restore(written)
        for src, dst in reversed(done_moves):
            try:
                dst.rename(src)
            except OSError:
                pass
        return _fail(report + [f"move failed midway ({exc}); rolled back — the tree is as it was."])
    note = f"moved={len(moves)} rewrite_files={len(changed)} residuals=0"
    log_rel = _record_move_run(root, report, "PASS", note)
    return _pass(
        report + [f"report: {log_rel}"],
        moved=len(moves),
        rewrite_files=len(changed),
        residuals=0,
        dry_run=False,
    )


# ---------------------------------------------------------------------------
# blanks — collapse consecutive blank lines to one
# ---------------------------------------------------------------------------

BLANK_SKIP = {".git", "_logs", "archives", ".archive_worktrees", "__pycache__"}
BLANK_SKIP_REL = ("design/changelog/", "scripts/data/changelog.json")
TRIPLE = re.compile(r'"""|\'\'\'')


def _force_lf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def collapse_blanks(text: str, suffix: str) -> str:
    """Collapse blank runs outside protected regions: py/gd triple-quoted
    strings and markdown ``` fences are content and kept."""
    lines = _force_lf(text).split("\n")
    out: list[str] = []
    blank, inside = 0, ""
    for line in lines:
        if inside:
            out.append(line)
            if (inside == "```" and line.lstrip().startswith("```")) or (inside != "```" and line.count(inside) % 2 == 1):
                inside = ""
            continue
        if line.strip() == "":
            blank += 1
            if blank == 1 and out:
                out.append("")
            continue
        blank = 0
        out.append(line)
        if suffix == ".md" and line.lstrip().startswith("```"):
            inside = "```"
        elif suffix in (".py", ".gd"):
            q = TRIPLE.findall(line)
            if len(q) % 2 == 1:
                inside = q[-1]
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + ("\n" if out else "")


def _blank_files(root: Path, paths: list[str], exts: set[str]) -> list[Path]:
    hits: list[Path] = []
    for item in paths or ["."]:
        target = Path(item)
        if not target.is_absolute():
            target = (root / target).resolve()
        if target.is_file():
            if target.suffix.lstrip(".").lower() in exts:
                hits.append(target)
            continue
        if target.is_dir():
            for p in sorted(target.rglob("*")):
                if not p.is_file():
                    continue
                if any(part in BLANK_SKIP for part in p.parts):
                    continue
                try:
                    rel = p.relative_to(root).as_posix()
                except ValueError:
                    continue
                if rel.startswith(BLANK_SKIP_REL):
                    continue
                if p.suffix.lstrip(".").lower() in exts:
                    hits.append(p)
    return hits


def build_blanks(root: Path, opts: dict) -> Found:
    """opts: path (list[str]), ext (str), dry_run."""
    if not root.is_dir():
        return _missing_root(root, "files to normalize")
    root = root.resolve()
    named = [str(p) for p in opts.get("path") or []]
    for item in named:
        target = Path(item)
        if not target.is_absolute():
            target = (root / target).resolve()
        if not target.exists():
            return _fail(
                [f"named path is not in the tree: {item}. Nothing was changed."],
                changed=0,
                scanned=0,
                dry_run=bool(opts.get("dry_run")),
            )
        if not _under_root(root, target):
            # An explicitly named path that exists but sits outside
            # the tree is never scanned (the scan below skips it) —
            # letting it fall through reported PASS scanned=0, a
            # green verdict for a file the user named and the
            # command silently did nothing to. Refuse it the way
            # the missing-path case above is refused.
            return _fail(
                [f"named path is not in the tree: {item}. Nothing was changed."],
                changed=0,
                scanned=0,
                dry_run=bool(opts.get("dry_run")),
            )
    exts = {e.strip().lstrip(".").lower() for e in str(opts.get("ext") or "md,py,gd").split(",") if e.strip()}
    files = _blank_files(root, named, exts)
    changed: list[str] = []
    lines = ["normalize-blanks", f"scanned={len(files)}"]
    for path in files:
        if not _under_root(root, path):
            continue
        try:
            tf = docio.read_text(path)
        except (OSError, UnicodeDecodeError):
            continue
        cleaned = collapse_blanks(tf.text, path.suffix.lower())
        if cleaned == tf.text:
            continue
        if not opts.get("dry_run"):
            try:
                docio.write_text(path, cleaned, eol=tf.eol, bom=tf.bom)
            except docio.WriteError as exc:
                return _fail(
                    lines + [str(exc)],
                    changed=len(changed),
                    scanned=len(files),
                    dry_run=bool(opts.get("dry_run")),
                )
        changed.append(_rel(root, path))
    lines += changed
    lines.append(f"changed={len(changed)}")
    return _pass(
        lines,
        changed=len(changed),
        scanned=len(files),
        dry_run=bool(opts.get("dry_run")),
    )


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------


def split(ctx) -> tuple[str, dict]:
    args = ctx.args
    file_arg = str(getattr(args, "file", "") or "")
    cand = Path(file_arg)
    anchor = cand if cand.is_absolute() else Path.cwd() / cand
    down = git_stand_down(
        _tree_root(ctx, anchor), "The lint split",
        "the split's read of the tracked set — there is no "
        "git history to read it from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = build_split(
        _tree_root(ctx, anchor),
        file_arg,
        {
            "plan": getattr(args, "plan", None),
            "list": bool(getattr(args, "list", False)),
            "in_folder": bool(getattr(args, "in_folder", False)),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def requal(ctx) -> tuple[str, dict]:
    args = ctx.args
    file_arg = str(getattr(args, "file", "") or "")
    cand = Path(file_arg)
    anchor = cand if cand.is_absolute() else Path.cwd() / cand
    down = git_stand_down(
        _tree_root(ctx, anchor), "The lint requal",
        "the requal's read of the tracked set — there is no "
        "git history to read it from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = build_requal(
        _tree_root(ctx, anchor),
        file_arg,
        {
            "sym": getattr(args, "sym", None) or [],
            "check": bool(getattr(args, "check", False)),
            "all": bool(getattr(args, "all", False)),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def move(ctx) -> tuple[str, dict]:
    args = ctx.args
    if not bool(getattr(args, "no_git", False)):
        # The git form of the move (issue #944): it reads
        # and writes the tracked set through git, and under
        # the none posture it stands down by name. The
        # --no-git form is the operator's own non-git path
        # and proceeds in every state.
        down = git_stand_down(
            _tree_root(ctx), "The lint move",
            "the move's read of the tracked set — there is "
            "no git history to move files in; --no-git "
            "names the move's filesystem form",
        )
        if down is not None:
            ctx.out.extend(down.lines)
            return down.status, dict(down.fields)
    found = build_move(
        _tree_root(ctx),
        {
            "stem": getattr(args, "stem", None),
            "from_dir": getattr(args, "from_dir", None),
            "to_dir": getattr(args, "to_dir", None),
            "files": getattr(args, "files", None) or [],
            "plan": getattr(args, "plan", None),
            "map": getattr(args, "map", None),
            "list_cluster": getattr(args, "list_cluster", None),
            "wrapper": bool(getattr(args, "wrapper", False)),
            "no_git": bool(getattr(args, "no_git", False)),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def blanks(ctx) -> tuple[str, dict]:
    args = ctx.args
    found = build_blanks(
        _tree_root(ctx),
        {
            "path": getattr(args, "path", None) or [],
            "ext": getattr(args, "ext", None),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
