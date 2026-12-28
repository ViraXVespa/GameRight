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
suite runner runs each suite under (issue #854). A group whose
suite declares shards (issue #2090) runs through the shared
suiteshard partition instead — the board's own deal, in-process. The shape it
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
from gameright.core.platformtests import migrated_tests
from gameright.core.cisetup import discover_default_branch
from gameright.core.found import Found
from gameright.core.suiterun import parse_failure_blocks
from gameright.core.suiteshard import (
    declared_shards,
    load_weights,
    run_shards,
)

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
from .affectedverdict import standing_verdict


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
    held = migrated_tests(root)
    for rel in selected:
        if rel in held:
            continue
        suite = _suite_of(decl, rel)
        groups.setdefault(suite, []).append(_local_name(suite, rel))
    results: list[tuple[str, list[str], int, str]] = []
    for suite in sorted(groups):
        names = sorted(groups[suite])
        # A suite that declares shards (issue #2090) runs its
        # group through the shared partition, concurrently, so
        # a core-keyed local prove pays a shard's wall, not the
        # suite's whole serial mass.
        declared = declared_shards(str(root / suite))
        if declared is not None and len(names) > 1:
            count, weights_path = declared
            exit_code, texts = run_shards(
                suite, names, count, load_weights(weights_path),
                label=suite, timeout=timeout, cwd=str(root),
            )
            results.append((suite, names, exit_code, "".join(texts)))
            continue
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
    from .affectedrunrun import _AffectedRun
    return _AffectedRun(root, base=base, files_arg=files_arg, pr=pr, all_tests=all_tests, run=run, guard=guard, guards=guards, e2e=e2e, emit_ci=emit_ci, suites_out=suites_out, misses=misses, failed_suites=failed_suites, misses_out=misses_out, timeout=timeout).execute()
