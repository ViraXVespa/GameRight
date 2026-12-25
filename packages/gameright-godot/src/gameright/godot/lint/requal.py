from __future__ import annotations
import re
import subprocess
from pathlib import Path
from gameright.doc import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down
from .requal_scan import _line_at, _line_starts, _read_from, auto_syms, defs, find, kinds
from .common import _tree_root, _under_root, _write_all, live_gd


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
