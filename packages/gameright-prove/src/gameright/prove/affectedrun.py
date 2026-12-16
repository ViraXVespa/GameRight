"""affectedrun — the run side of affected-test selection.

Split out of ``affected`` (issue #844): the change-set read from
git, and the command's Found builder that ties the declaration,
the selection and the modes together. The generated CI surface
lives in ``affectedci`` (split out, issue #901).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from gameright.core.found import Found

from .affected import (
    AFFECTED_FILE,
    Selection,
    all_test_files,
    guard_needed,
    load_declaration,
    needed_guards,
    e2e_needed,
    select_affected,
)
from .affectedci import render_ci_workflow
from .affectedmap import test_module


def changed_files(root: Path, base: str | None = None) -> tuple[list[str], str]:
    """(changed files, problem): the branch diff against base
    (default the merge-base with origin/main), plus uncommitted
    and untracked files, so the same command works before a push."""
    if base is None:
        r = subprocess.run(
            ["git", "merge-base", "origin/main", "HEAD"],
            cwd=root, capture_output=True, text=True,
        )
        if r.returncode != 0:
            return [], "no merge-base with origin/main (fetch it, or pass --base REF)"
        base = r.stdout.strip()
    out: set[str] = set()
    for args in (
        ["diff", "--name-only", f"{base}...HEAD"],
        ["diff", "--name-only"],
        ["diff", "--cached", "--name-only"],
        ["ls-files", "--others", "--exclude-standard"],
    ):
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
        if r.returncode != 0:
            return [], f"git {' '.join(args)} failed: {r.stderr.strip()}"
        out.update(r.stdout.split())
    return sorted(out), ""


def affected(
    root: Path,
    *,
    base: str | None = None,
    files_arg: str | None = None,
    pr: bool = False,
    all_tests: bool = False,
    run: bool = False,
    guard: str | None = None,
    guards: bool = False,
    e2e: bool = False,
    emit_ci: str | None = None,
    timeout: int = 600,
) -> Found:
    decl, problem = load_declaration(root)
    if problem:
        return Found(lines=[problem], status="FAIL", fields={"error": "affected-declaration"})
    if emit_ci is not None:
        target = root / emit_ci
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_ci_workflow(decl), encoding="utf-8")
        return Found(
            lines=[f"affected: wrote the generated CI surface to {emit_ci} "
                   f"({len(decl.guards)} guard job(s) declared)."],
            status="PASS",
            fields={"emit_ci": emit_ci, "guards": sorted(decl.guards)},
        )
    if files_arg:
        files = sorted(f.strip() for f in files_arg.split(",") if f.strip())
        problem = ""
    else:
        files, problem = changed_files(root, base)
    if problem:
        return Found(lines=[f"affected: {problem}"], status="FAIL", fields={"error": "changed-files"})
    if guard is not None:
        if guard not in decl.guards:
            known = ", ".join(sorted(decl.guards)) or "none declared"
            return Found(
                lines=[f"affected: unknown guard {guard!r} (declared: {known}). "
                       f"Declare it under guards: in {AFFECTED_FILE}."],
                status="FAIL",
                fields={"error": "unknown-guard"},
            )
        needed = guard_needed(decl, guard, files)
        return Found(
            lines=["true" if needed else "false"],
            status="PASS",
            fields={"guard": guard, "needed": needed, "changed": files},
        )
    if guards:
        needed = needed_guards(decl, files)
        return Found(
            lines=needed,
            status="PASS",
            fields={"guards": needed, "changed": files},
        )
    if e2e:
        needed = e2e_needed(decl, files)
        return Found(
            lines=["true" if needed else "false"],
            status="PASS",
            fields={"e2e_needed": needed, "changed": files},
        )
    every = all_test_files(root, decl)
    if not every:
        return Found(
            lines=[f"affected: no tests stand under this tree's test roots "
                   f"({', '.join(decl.test_roots)}), so there is nothing to select."],
            status="INFO",
            fields={"selected": [], "changed": files},
        )
    if all_tests:
        selection = Selection({t: "--all: the whole suite" for t in every}, True, "--all", files)
    else:
        selection = select_affected(root, decl, files, pr=pr)
    modules = sorted(test_module(t) for t in selection.selected)
    lines = [
        f"affected: {len(files)} changed file(s), {len(modules)} of "
        f"{len(every)} test(s) selected"
        + (" (the whole suite)" if selection.full_suite else "")
        + (" (PR selection: affected + always-run)" if pr and not all_tests else "")
        + "."
    ]
    if selection.full_reason:
        lines.append(f"  derivation: {selection.full_reason}")
    for rel in sorted(selection.selected):
        lines.append(f"  {test_module(rel)} — {selection.selected[rel]}")
    if not modules:
        lines.append("  (no unit tests touch this change; the guards and the always-run set are its verdict)")
    fields = {
        "selected": modules,
        "derivations": {test_module(k): v for k, v in sorted(selection.selected.items())},
        "full_suite": selection.full_suite,
        "changed": files,
    }
    if run:
        if not modules:
            lines.append("affected: nothing to run.")
            return Found(lines=lines, status="PASS", fields=fields)
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", *modules],
            cwd=root, capture_output=True, text=True, timeout=timeout,
        )
        tail = (proc.stderr or proc.stdout).strip().splitlines()
        lines.append(f"affected: ran the selection — unittest exit {proc.returncode}.")
        lines.extend(f"  {line}" for line in tail[-5:])
        fields["run_exit"] = proc.returncode
        return Found(
            lines=lines,
            status="PASS" if proc.returncode == 0 else "FAIL",
            fields=fields,
        )
    return Found(lines=lines, status="PASS", fields=fields)
