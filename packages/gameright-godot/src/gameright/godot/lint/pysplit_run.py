"""lint pysplit --plan: check the rendered files, write them (or not, on --dry-run), report."""
from __future__ import annotations

import ast
import json
import subprocess
from pathlib import Path

from gameright.core.found import Found

from .pysplit_facade import add_kit_import, build_facade, find_cycles, wrapper_text  # noqa: F401
from .pysplit_outline import _show, depth_uses
from .pysplit_plan import Split, load_plan


def Split_facade(self, *a):
    return build_facade(self, *a)


def Split_cycles(self, files, pkg):
    if self.kind != "source":
        graph = {}
        stems = {p.stem for p in files if p.suffix == ".py"}
        for p, c in files.items():
            if c is None or p.stem not in stems:
                continue
            try:
                tree = ast.parse(c)
            except SyntaxError:
                continue
            graph[p.stem] = [n.module for n in tree.body if isinstance(n, ast.ImportFrom)
                             and n.level == 0 and n.module in stems and n.module != p.stem]
    else:
        stems = {p.stem for p in files if p.parent == pkg}
        graph = {}
        for p, c in files.items():
            if c is None or p.parent != pkg or p.name in ("__init__.py", "__main__.py"):
                continue
            try:
                tree = ast.parse(c)
            except SyntaxError:
                continue
            graph[p.stem] = [n.module for n in tree.body if isinstance(n, ast.ImportFrom)
                             and n.level == 1 and n.module in stems]
    for cyc in find_cycles(graph):
        self.problems.append("import cycle among pieces: " + " -> ".join(cyc))


Split.facade = Split_facade
Split.cycles = Split_cycles


def _git(root: Path, *args) -> bool:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True).returncode == 0


def run_plan(plan_path: Path, root: Path, cap: int, dry: bool, force: bool) -> Found:
    try:
        plan, f = load_plan(plan_path, root)
    except (OSError, ValueError, KeyError) as exc:
        return Found(lines=[f"lint pysplit: cannot read plan {plan_path}: {exc}"], status="FAIL", fields={"error": "bad-plan"})
    if not f.is_file():
        return Found(lines=[f"lint pysplit: {f} is not a file"], status="FAIL", fields={"error": "missing-file"})
    try:
        sp = Split(plan, f, root)
        files = sp.build()
    except SyntaxError as exc:
        return Found(lines=[f"lint pysplit: {f} does not parse: {exc}"], status="FAIL", fields={"error": "syntax"})
    problems, notes = sp.problems, sp.notes
    before = len(f.read_bytes())
    pkg = f.parent / sp.module_name
    if sp.kind == "source" and pkg.exists() and not force:
        problems.append(f"target package {_show(root, pkg)} already exists (use --force)")
    for p in files:
        if p != f and p.exists() and not force and not (sp.kind == "source" and pkg.exists() and force):
            problems.append(f"target {_show(root, p)} already exists (use --force)")
    lines = [f"{'dry-run: ' if dry else ''}{sp.kind} split of {_show(root, f)} ({before} B), cap {cap} B"]
    over = []
    for p in sorted(files):
        c = files[p]
        if c is None:
            lines.append(f"  remove {_show(root, p)}")
            continue
        size = len(c.encode("utf-8"))
        flag = ""
        try:
            ast.parse(c)
        except SyntaxError as exc:
            problems.append(f"{_show(root, p)} does not parse after the split: {exc}")
            flag += "  SYNTAX"
        if size >= cap:
            over.append(_show(root, p))
            flag += "  OVER-CAP"
        moved = p != f or sp.kind == "source"
        try:
            d = depth_uses(ast.parse(c)) if moved and p.name != Path(f).name else []
        except SyntaxError:
            d = []
        if d and sp.deeper:
            notes.append(f"WARNING {_show(root, p)} uses __file__ / .parents[ at {','.join(d)}: the module moved one folder down — adjust the depth")
        lines.append(f"  {_show(root, p):<70} {size:>6} B{flag}")
    if over:
        problems.append("still at or over the cap: " + ", ".join(over))
    lines += ["  " + n for n in notes]
    lines += ["  PROBLEM: " + p for p in problems]
    written = False
    if not problems and not dry:
        if sp.kind == "source":
            pkg.mkdir(exist_ok=True)
            if not sp.wrapper:
                if not _git(root, "mv", str(f), str(pkg / "__init__.py")):
                    f.rename(pkg / "__init__.py")
        for p, c in files.items():
            if c is None:
                if not _git(root, "rm", "-q", str(p)):
                    p.unlink(missing_ok=True)
            else:
                p.write_text(c, encoding="utf-8", newline="")
        written = True
    status = "FAIL" if problems else ("INFO" if dry else "PASS")
    lines.append(f"{'nothing written' if not written else 'written'}: {len([c for c in files.values() if c is not None])} file(s), "
                 f"{len(problems)} problem(s), {len(notes)} note(s)")
    return Found(lines=lines, status=status, fields={"kind": sp.kind, "before": before, "files": len(files),
                                                    "problems": len(problems), "over_cap": len(over), "written": written})
