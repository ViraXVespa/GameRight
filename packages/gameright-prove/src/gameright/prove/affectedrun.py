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

The run plan (issue #1563): the PR selection is also stated
at suite grain — the suites the selection's files stand in,
the always-run suites named apart, and the suites the
change touches by the pure import reach — with the
precision figure (selected suites that touch the change,
and the touched suites the plan covers) in the same bounded
lines, so a run's aim is measured on its face, never
asserted. The main-side counterpart reads the same plan
backwards: given the suites a full run on main failed, the
miss read names the ones the merged range's selection never
ran — a selection defect against the keying, filed against
the map, not against the change that landed.

The output form (issue #1554): the command's RESULT fields
carry only counts, states and per-suite exits — the selected
set prints as a count, never as the whole list, and the
changed set likewise — so the RESULT line's size is
independent of the selection's size (bounded by the declared
test roots and guards, not by what was selected). The full
selection, each module with its derivation, stands in the
body lines, which are the list's home. And a run's failure
account leads the body: a bounded summary naming each
failing suite with its first failure's lines stands directly
under the header line, before the selection listing, so the
contract's stdout budget — which serves the body's head and
omits the rest to the output store — can cut narration but
never the failure account. No verdict rests on the stored
body: what failed stands in the printed head itself.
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


# One summary line's bound: a failing test's exception line
# can carry a whole assertion diff; the summary clips it, and
# the full line stands in the body's detailed account below.
_SUMMARY_LINE_MAX = 240


def _clip_line(text: str) -> str:
    """A failure-summary line, clipped to the summary bound."""
    text = text.strip()
    if len(text) <= _SUMMARY_LINE_MAX:
        return text
    return text[: _SUMMARY_LINE_MAX - 1] + "…"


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


def _plan_figures(
    decl: Declaration, selection: Selection
) -> tuple[list[str], list[str], list[str], list[str]]:
    """(run-plan suites, affected suites, always suites,
    touched suites) for a PR selection, at suite grain
    (issue #1563). The run plan is every suite the selection
    runs; the affected suites are the ones the change itself
    selected, the always-run suites named apart so the
    precision figure judges the selection's aim and not the
    standing tax; the touched suites are the pure import
    reach's, the yardstick both figures read."""
    run_suites = sorted({_suite_of(decl, t) for t in selection.selected})
    always = sorted(s for s in decl.always_suites if s in decl.test_roots)
    affected_suites = [s for s in run_suites if s not in always]
    touched_suites = sorted({_suite_of(decl, t) for t in selection.touched})
    return run_suites, affected_suites, always, touched_suites


def _resolve_out(root: Path, out: str) -> Path:
    path = Path(out)
    return path if path.is_absolute() else root / path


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
    suites_out: str | None = None,
    misses: bool = False,
    failed_suites: str | None = None,
    misses_out: str | None = None,
    timeout: int = 600,
) -> Found:
    decl, problem = load_declaration(root)
    if problem:
        return Found(lines=[problem], status="FAIL", fields={"error": "affected-declaration"})
    if emit_ci is not None:
        platform = platformfact.recorded_platform(root)
        try:
            platformfact.runner_form(platform)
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
    if misses:
        # The main-side miss read (issue #1563): the change
        # set is the range since the last full run (the
        # caller's --base), its PR selection is what the
        # merged changes were judged by, and a suite the full
        # run failed that stands outside that selection is a
        # selection miss — the keying's defect, named against
        # the map. The read is a report: the full run's own
        # verdict already carries the failure.
        selection = select_affected(root, decl, files, pr=True)
        run_suites, _affected_suites, _always, _touched = _plan_figures(decl, selection)
        failed = sorted(
            {s.strip() for s in (failed_suites or "").split(",") if s.strip()}
        )
        miss_list = [s for s in failed if s not in run_suites]
        lines = [
            f"affected: miss read over {len(files)} changed file(s): the merged "
            f"range's selection ran {len(run_suites)} suite(s); "
            f"{len(failed)} suite(s) failed on main."
        ]
        for suite in miss_list:
            lines.append(
                f"  selection miss: {suite} — failed on main, and the range's "
                "selection never ran it: a selection defect against the "
                "keying (design/affected.yaml, design/routes.yaml), not "
                "against the change that landed."
            )
        if not miss_list:
            lines.append(
                "  no selection misses: every failing suite stood inside "
                "the selection that judged its change."
            )
        if misses_out is not None:
            target = _resolve_out(root, misses_out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "".join(f"{s}\n" for s in miss_list), encoding="utf-8"
            )
        return Found(
            lines=lines,
            status="PASS",
            fields={
                "misses": miss_list,
                "failed_suites": failed,
                "run_suites": run_suites,
                "changed": files,
            },
        )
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
            fields={"guard": guard, "needed": needed, "changed": len(files)},
        )
    if guards:
        needed = needed_guards(decl, files)
        return Found(
            lines=needed,
            status="PASS",
            fields={"guards": needed, "changed": len(files)},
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
            fields={"selected": 0, "changed": len(files)},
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
    # The RESULT fields carry the selection as a count, never
    # the list (issue #1554): the list itself, each module with
    # its derivation, stands in the body lines above.
    fields = {
        "selected": len(modules),
        "full_suite": selection.full_suite,
        "changed": len(files),
    }
    if pr and not all_tests:
        # The run plan and its precision (issue #1563),
        # stated at suite grain in bounded lines: counts and
        # the suites' own names (a tree's suites are few),
        # never the selected files' list — that list is the
        # lines above, and the figure is what a reader judges
        # the plan by.
        run_suites, affected_suites, always, touched_suites = _plan_figures(
            decl, selection
        )
        on_target = [s for s in affected_suites if s in touched_suites]
        covered = [s for s in touched_suites if s in run_suites]
        lines.append(
            f"affected: run plan — {len(run_suites)} of {len(decl.test_roots)} "
            f"suite(s) run ({len(affected_suites)} selected by the change, "
            f"{len(always)} always-run)."
        )
        for suite in run_suites:
            keying = (
                "always-run" if suite in always else "selected by the change"
            )
            lines.append(f"  suite: {suite} — {keying}")
        if affected_suites:
            lines.append(
                f"affected: precision — {len(on_target)} of "
                f"{len(affected_suites)} selected suite(s) touch the change; "
                f"coverage — {len(covered)} of {len(touched_suites)} touched "
                "suite(s) run."
            )
        else:
            lines.append(
                "affected: precision — the change itself selected no suite; "
                f"coverage — {len(covered)} of {len(touched_suites)} touched "
                "suite(s) run."
            )
        fields["suites"] = run_suites
        fields["suites_affected"] = affected_suites
        fields["suites_always"] = always
        fields["suites_touched"] = touched_suites
        fields["precision"] = (
            [len(on_target), len(affected_suites)] if affected_suites else None
        )
        fields["coverage"] = (
            [len(covered), len(touched_suites)] if touched_suites else None
        )
        if suites_out is not None:
            target = _resolve_out(root, suites_out)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "".join(f"{s}\n" for s in run_suites), encoding="utf-8"
            )
    if run:
        if not modules:
            # An empty selection is not a measurement (issue
            # #1011): no test ran, so no test outcome stands
            # behind this verdict. Its state is stated —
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
        summary: list[str] = []
        failing = 0
        for suite, names, code, output in results:
            run_groups.append({"suite": suite, "modules": len(names), "exit": code})
            lines.append(
                f"affected: ran {suite} ({len(names)} module(s)) — unittest exit {code}."
            )
            if code == 0:
                continue
            worst = worst or code
            failing += 1
            entries = parse_failure_blocks(output)
            if entries:
                # The bounded account that will lead the body:
                # this suite's first failure, named with its
                # exception line, and the count of the rest.
                kind, test, exception = entries[0]
                summary.append(f"  {suite}: {kind}: {_clip_line(test)}")
                if exception:
                    summary.append(f"    {_clip_line(exception)}")
                if len(entries) > 1:
                    summary.append(
                        f"  {suite}: … and {len(entries) - 1} more failing "
                        f"test(s) in this suite — the full account stands below."
                    )
                # The run's output ends by naming what failed —
                # each failing test and its assertion — not by
                # burying it in the child's output (issue #854).
                for kind, test, exception in entries:
                    lines.append(
                        f"  {kind}: {test} — {exception}" if exception else f"  {kind}: {test}"
                    )
            else:
                tail = output.strip().splitlines()
                last = tail[-1] if tail else ""
                summary.append(
                    f"  {suite}: exit {code}, no failure block parsed"
                    + (f" — last output: {_clip_line(last)}" if last else ".")
                )
                lines.extend(f"  {line}" for line in tail[-5:])
        if summary:
            # The failure account leads the body, directly
            # under the header line and before the selection
            # listing (issue #1554): the stdout budget serves
            # the head, so what failed is printed before any
            # omission can apply — the budget may cut the
            # narration below, never this account.
            lines[1:1] = [
                f"affected: {failing} failing suite(s) — the failure "
                f"account (every failing test stands named at the "
                f"run's end, below):",
                *summary,
            ]
        fields["run_exit"] = worst
        fields["run_groups"] = run_groups
        fields["state"] = "measured"
        return Found(
            lines=lines,
            status="PASS" if worst == 0 else "FAIL",
            fields=fields,
        )
    return Found(lines=lines, status="PASS", fields=fields)
