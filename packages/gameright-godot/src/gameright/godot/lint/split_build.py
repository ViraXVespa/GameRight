from __future__ import annotations
import json
from pathlib import Path
from .. import gates
from gameright.doc import docio
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down
from .common import Refused, _restore, _write_all
from .requal import _gd_file, _qualify_text, bad_callers
from .requal_scan import _line_at, _line_starts, auto_syms, find, kinds
from .split import _line_missing, _split_list_lines, _split_normalize, parse_items
from .planner import _split_build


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
