from __future__ import annotations
import json
import shlex
from pathlib import Path
from .. import sliceindex as si
from ..found import Found, _fail, _pass, _root
from .plan import delta_path, gather_dir
from .load import load, run_ops


def report(root: Path, text: str, halt: str) -> str:
    rows = [json.loads(ln) for ln in (delta_path(root).read_text(encoding="utf-8").splitlines() if delta_path(root).is_file() else []) if ln.strip()]
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["op"]] = counts.get(r["op"], 0) + 1
    loaded = load(root)
    idx = loaded[1] if loaded else si.Index()
    core = [i.id for i in idx.items if i.core]
    cand = [i.id for i in idx.items if not i.core]
    body = ["# Gather report", "", f"delta: {', '.join(f'{k}={v}' for k, v in sorted(counts.items())) or 'no changes to the seed'}",
            f"index: core={len(core)} ({' '.join(core)}) candidates={len(cand)} ({' '.join(cand)})", "", text.strip() or "(no judgment written)"]
    if halt:
        body += ["", f"HALT: {halt}"]
        (gather_dir(root) / "halt").write_text(halt.strip() + "\n", encoding="utf-8")
    (gather_dir(root) / "report.md").write_text("\n".join(body) + "\n", encoding="utf-8")
    return "\n".join(body)


def build_adjust(root: Path, op: str, op_args: list[str], opts: dict,
                 batch_ops: list[str] | None = None, stdin_text: str = "") -> Found:
    """Run one adjust invocation (op + its arguments and flags)
    over the standing card and answer its result."""
    if op == "report":
        body = report(root, str(opts.get("text") or ""), str(opts.get("halt") or ""))
        return _fail(body.splitlines(), op="report", halted=True) if opts.get("halt") else \
            _pass(body.splitlines(), op="report", halted=False)
    if op == "approach":
        ops = [["approach", "--text", str(opts.get("text") or "")]]
        if opts.get("weighing"):
            ops[0] += ["--weighing", str(opts["weighing"])]
        if opts.get("reason"):
            ops[0] += ["--reason", str(opts["reason"])]
    elif op == "batch":
        src = stdin_text if op_args[:1] == ["-"] else \
            (root / op_args[0]).read_text(encoding="utf-8-sig", errors="replace") if op_args else ""
        ops = [shlex.split(ln) for ln in [*src.splitlines(), *(batch_ops or [])]
               if ln.strip() and not ln.lstrip().startswith("#")]
    else:
        words = [op, *op_args, *(["--cand"] if opts.get("cand") else [])]
        for flag in ("when", "why", "lines", "reason"):
            if opts.get(flag):
                words += [f"--{flag}", str(opts[flag])]
        ops = [words]
    done, errs = run_ops(root, ops, bool(opts.get("dry_run")))
    shown = done if len(done) <= 20 else done[:12] + [f"... {len(done) - 12} more applied"]
    lines = shown + [f"error: {e}" for e in errs]  # errors are never folded
    fields = {"op": op, "applied": len(done), "errors": len(errs)}
    if opts.get("dry_run"):
        fields["dry_run"] = True
    return _fail(lines, **fields) if errs else _pass(lines, **fields)


def adjust(ctx) -> tuple[str, dict]:
    """Handler for ``gameright slice adjust``."""
    args = ctx.args
    words = [str(a) for a in (getattr(args, "op", None) or [])]
    op_name, op_args = (words[0], words[1:]) if words else ("", [])
    stdin_text = ""
    if op_name == "batch" and op_args[:1] == ["-"]:
        import sys

        stdin_text = sys.stdin.read()
    opts = {name: getattr(args, name, None) for name in
            ("cand", "when", "why", "lines", "reason", "text", "weighing", "halt", "dry_run")}
    batch_ops = [str(o) for o in (getattr(args, "batch_op", None) or [])]
    found = build_adjust(_root(ctx), op_name, op_args, opts, batch_ops, stdin_text)
    ctx.out.extend(found.lines)
    return found.status, found.fields
