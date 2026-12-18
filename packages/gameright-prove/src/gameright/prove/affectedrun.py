"""affectedrun — the run side of affected-test selection.

Split out of ``affected`` (issue #844): the change-set read from
git, and the command's Found builder that ties the declaration,
the selection and the modes together. The generated CI surface
lives in ``affectedci`` (split out, issue #901).

The run executes the selection the way the suites themselves
run (issue #914): grouped by the test root that contains each
selected file, one fresh child process per group, the group's
modules named as that directory's top-level modules with the
directory on the child's path — the discover shape the shipped
suite runner runs each suite under (issue #854). The shape it
replaces — one process importing every selected module by its
repo-relative dotted name from the tree root — could not go
green on a substantive selection: no tests directory stood on
the path, so sibling cross-imports failed wholesale, and one
suite's imports poisoned another's verdicts.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from gameright.core import platformfact
from gameright.core.cisetup import discover_default_branch
from gameright.core.found import Found
from gameright.core.suiterun import parse_failure_blocks

from .affected import (
    AFFECTED_FILE,
    Declaration,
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


def _suite_of(decl: Declaration, rel: str) -> str:
    """The test root (suite directory) containing a selected
    test file: the longest declared root the file stands
    under, or its own directory when no root contains it."""
    best = ""
    for troot in decl.test_roots:
        if rel.startswith(troot + "/") and len(troot) > len(best):
            best = troot
    return best or rel.rpartition("/")[0]


def _local_name(suite: str, rel: str) -> str:
    """A selected file's module name inside its suite: the
    path relative to the suite directory, dotted — the name
    discovery loads it under, with the suite directory as
    top level."""
    inner = rel[len(suite):].lstrip("/") if suite else rel
    return test_module(inner)


def run_selection(
    root: Path, decl: Declaration, selected: list[str], timeout: int
) -> list[tuple[str, list[str], int, str]]:
    """Run the selection in the suites' own shape: one fresh
    ``python -m unittest`` child per test root, from the tree
    root, with the suite directory on the child's path and
    the group's modules named as that directory's top-level
    modules — so a selected test imports exactly as it does
    in its own suite (sibling cross-imports resolve; no
    suite's imports reach another's process). The timeout
    applies per group. Returns (suite, module names, exit,
    output) per group, in suite order; a group that exceeds
    the timeout reports exit 1 with the stop named as its
    output, and never stops the other groups."""
    groups: dict[str, list[str]] = {}
    for rel in selected:
        suite = _suite_of(decl, rel)
        groups.setdefault(suite, []).append(_local_name(suite, rel))
    results: list[tuple[str, list[str], int, str]] = []
    for suite in sorted(groups):
        names = sorted(groups[suite])
        env = dict(os.environ)
        path = env.get("PYTHONPATH")
        env["PYTHONPATH"] = str(root / suite) + (os.pathsep + path if path else "")
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", *names],
                cwd=root,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            results.append((suite, names, proc.returncode, proc.stderr or proc.stdout))
        except subprocess.TimeoutExpired:
            results.append(
                (suite, names, 1, f"the run of {suite} exceeded {timeout}s and was stopped.")
            )
    return results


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
        platform = platformfact.recorded_platform(root)
        try:
            platformfact.runner_denomination(platform)
        except ValueError as exc:
            return Found(
                lines=[str(exc)],
                status="FAIL",
                fields={"error": "affected-ci-platform"},
            )
        target = root / emit_ci
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            render_ci_workflow(decl, platform, discover_default_branch(root)),
            encoding="utf-8",
        )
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
    if decl.nested_trees:
        lines.append(
            "  scope: nested trees stand in this tree ("
            + ", ".join(decl.nested_trees)
            + "); their tests are their own and are not selected."
        )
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
            # An empty selection is not a measurement (issue
            # #1011): no test ran, so no test outcome stands
            # behind this verdict. Its state is denominated —
            # INFO on the RESULT line, state=unmeasured in the
            # fields — distinct from the PASS a measured run
            # earns and from a FAIL, so a reader can tell
            # "nothing was selected" from "everything selected
            # passed".
            lines.append(
                "affected: nothing ran — the selection is empty, so "
                "this verdict is unmeasured: no test outcome stands "
                "behind it."
            )
            fields["state"] = "unmeasured"
            return Found(lines=lines, status="INFO", fields=fields)
        results = run_selection(root, decl, sorted(selection.selected), timeout)
        worst = 0
        run_groups = []
        for suite, names, code, output in results:
            run_groups.append({"suite": suite, "modules": names, "exit": code})
            lines.append(
                f"affected: ran {suite} ({len(names)} module(s)) — unittest exit {code}."
            )
            if code == 0:
                continue
            worst = worst or code
            entries = parse_failure_blocks(output)
            if entries:
                # The run's output ends by naming what failed —
                # each failing test and its assertion — not by
                # burying it in the child's output (issue #854).
                for kind, test, exception in entries:
                    lines.append(
                        f"  {kind}: {test} — {exception}" if exception else f"  {kind}: {test}"
                    )
            else:
                tail = output.strip().splitlines()
                lines.extend(f"  {line}" for line in tail[-5:])
        fields["run_exit"] = worst
        fields["run_groups"] = run_groups
        fields["state"] = "measured"
        return Found(
            lines=lines,
            status="PASS" if worst == 0 else "FAIL",
            fields=fields,
        )
    return Found(lines=lines, status="PASS", fields=fields)
