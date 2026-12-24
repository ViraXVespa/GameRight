"""prove case execution — one case, run and judged
(issue #545, slices S2–S3).

The per-case half of the runner (``caserunner`` holds the
selection, the ledger write and the surfaces): a case's
``run`` executes — a project command line without a shell,
in the tree root, stdin closed (the landing-check
discipline), or a registered prove check invoked by name
with the umbrella's own arguments — and the case's judge
kind reads the evidence: exit (the exit code, or a check's
status), result (the run's own RESULT line; a check's
status), expect (named lines present or absent in the
output). A run that cannot start is UNRUNNABLE, its own
verdict class — never a pass, never a silent skip — and a
check that answers INFO has declined to judge, which the
exit and result judges class the same way. A shot-judged
case (slice S3) runs its named flow through the Godot shot
toolset's case-runner adapter, reached lazily like the
Godot checks: the adapter renders the flow run's verdict
in the same classes, and the toolset's absence is an
UNRUNNABLE naming it, never a pass in silence.
"""
from __future__ import annotations

import importlib
import os
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core import platformfact
from gameright.core.found import Found
from gameright.core.registry import Registry

from .cases import Case
from .catalogs import catalogs_check
from .contracts import contracts_check
from .mcpparity import mcp_parity_check
from .docssize import docs_size
from .filecap import file_cap
from .loadgraph import load_graph
from .selftests import _declared, selftests_run


@dataclass
class CaseOutcome:
    """One case's outcome in a run: its verdict, the
    judge's evidence in one line, and the run's output
    lines (kept whole; the renderers bound the print).
    ``mark`` is the run discipline's mark where it made
    one (issue #747 — flaky or red-on-main, the ledger's
    CASE_MARKS); execution itself never marks: the
    runner applies the discipline over the outcomes
    execution returns, so an outcome built here stands
    unmarked."""

    case: Case
    verdict: str
    detail: str
    fingerprint: str
    seconds: float = 0.0
    output: list[str] = field(default_factory=list)
    mark: str = ""


def _godot_tool(module_name: str, func_name: str):
    """One Godot-side check, lazily — the umbrella's rule:
    the Godot toolset is an optional install, never a hard
    dependency of this package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _godot_missing(name: str) -> Found:
    return Found(
        lines=[
            f"{name} needs the Godot toolset (gameright-godot), "
            "which is not installed for this Python — the check "
            "did not run."
        ],
        status="INFO",
        fields={"gameright_godot": "missing"},
    )


def _run_shot(root: Path, case: Case, timeout: int) -> tuple[str, str, list[str]]:
    """(verdict, detail, output): a shot case through the
    godot-shot case-runner adapter. The shot toolset is an
    optional install, reached lazily like the Godot checks;
    its absence is UNRUNNABLE in plain words — the case was
    not run, and says so."""
    try:
        module = importlib.import_module("gameright.godot_shot.caserun")
    except ImportError:
        return (
            "UNRUNNABLE",
            "shot cases need the Godot shot toolset "
            "(gameright-godot-shot), which is not installed "
            "for this Python — the case was not run",
            [],
        )
    result = module.run_shot_case(root, case.flow, timeout)
    return result.verdict, result.detail, list(result.lines)


def _run_check(
    root: Path,
    case: Case,
    *,
    registry: Registry,
    rules: dict | None,
    timeout: int,
    range_spec: str | None,
) -> Found:
    """A registered prove check invoked by name, with the
    umbrella's own arguments: the ruleset's docs-size tuning
    where the tree declares one, the run's timeout for the
    checks that take one, the range as gd-load's base. The
    case's declaration is the operator's say-so for gd-load,
    so the umbrella's --gates switch does not gate it here."""
    name = case.run
    if name == "script-cap":
        tool = _godot_tool("gameright.godot.prove", "script_cap")
        return _godot_missing(name) if tool is None else tool(root)
    if name == "gd-load":
        tool = _godot_tool("gameright.godot.gates", "gd_load")
        if tool is None:
            return _godot_missing(name)
        return tool(root, base=range_spec, timeout=timeout)
    if name == "file-cap":
        return file_cap(root)
    if name == "load-graph":
        return load_graph(root)
    if name == "docs-size":
        if rules is not None:
            entry = rules["docs-size"]
            return docs_size(
                root,
                limit=entry["limit"],
                tiers=entry["tiers"],
                components=entry["components"],
            )
        return docs_size(root)
    if name == "contracts":
        return contracts_check(registry)
    if name == "catalogs":
        return catalogs_check(root, registry)
    if name == "mcp-parity":
        return mcp_parity_check(registry)
    return selftests_run(root, timeout=timeout)


def _run_command(
    root: Path, command_line: str, timeout: int
) -> tuple[int | None, str, str]:
    """(exit code, output, problem): a project command line
    run without a shell. problem is set when the command
    could not run at all; the caller classes that
    UNRUNNABLE, never a verdict."""
    try:
        tokens = [os.path.expanduser(t) for t in platformfact.split_command(command_line)]
    except ValueError as exc:
        return None, "", f"the declared command does not split into an argv ({exc})"
    if not tokens:
        return None, "", "the declared command is empty"
    try:
        proc = subprocess.run(
            tokens, cwd=root, capture_output=True, text=True,
            timeout=timeout, stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return None, "", (
            f"it timed out after {timeout}s and was killed — "
            "the run did not answer"
        )
    except OSError as exc:
        return None, "", f"the command could not be run ({exc})"
    output = proc.stdout
    if proc.stderr:
        output += "\n" + proc.stderr
    return proc.returncode, output, ""


def _judge_result_text(text: str, rc: int | None) -> tuple[str, str]:
    """The result judge over a command's output: the run
    speaks the RESULT grammar and its last RESULT line is
    the verdict (the selftests discipline — a declared PASS
    at a non-zero exit is a disagreement, not a pass; no
    RESULT line is unclassifiable, and fails in words; a
    declared SKIP stands as the run's own skip)."""
    verdict, line = _declared(text)
    if not verdict:
        return "FAIL", (
            "the run spoke no RESULT verdict — a result judge "
            "reads the run's own RESULT PASS / FAIL / SKIP line"
        )
    if verdict == "?":
        return "FAIL", f"cannot classify its output: {line!r} names no known verdict"
    if verdict == "PASS":
        if rc not in (0, None):
            return "FAIL", f"declared RESULT PASS but exited {rc} — verdict and exit code disagree"
        return "PASS", line
    if verdict == "FAIL":
        return "FAIL", line
    return "SKIPPED", line


def _judge(
    case: Case, rc: int | None, output: str, found: Found | None
) -> tuple[str, str]:
    """(verdict, detail): the case's judge kind over one
    run's evidence. ``found`` is set for a check run (its
    status is its verdict for the exit and result judges;
    the expect judge reads its lines as output)."""
    if case.judge == "expect":
        for needle in case.expect_present:
            if needle not in output:
                return "FAIL", f"expected line not in the output: {needle!r}"
        for needle in case.expect_absent:
            if needle in output:
                return "FAIL", f"forbidden line in the output: {needle!r}"
        return "PASS", "every expected line present, no forbidden line found"
    if found is not None:
        first = found.lines[0] if found.lines else ""
        if found.status == "PASS":
            return "PASS", first
        if found.status == "FAIL":
            return "FAIL", first
        return "UNRUNNABLE", (
            f"the check {case.run} answered INFO — it did not "
            f"judge: {first}"
        )
    assert rc is not None
    if case.judge == "exit":
        return ("PASS", f"exit {rc}") if rc == 0 else ("FAIL", f"exit {rc}")
    return _judge_result_text(output, rc)


def execute_case(
    root: Path,
    case: Case,
    fingerprint: str,
    *,
    registry: Registry,
    rules: dict | None,
    timeout: int,
    range_spec: str | None,
) -> CaseOutcome:
    """One live case, executed and judged. The caller has
    taken the fingerprint; a case whose fingerprint cannot
    be taken never reaches here (the runner classes it
    UNRUNNABLE with the reason)."""
    started = time.monotonic()

    def done(verdict: str, detail: str, output: list[str] | None = None) -> CaseOutcome:
        return CaseOutcome(
            case, verdict, detail, fingerprint,
            time.monotonic() - started, output or [],
        )

    if case.judge == "shot":
        verdict, detail, output = _run_shot(root, case, timeout)
        return done(verdict, detail, output)
    if case.run_kind == "check":
        found = _run_check(
            root, case, registry=registry, rules=rules,
            timeout=timeout, range_spec=range_spec,
        )
        verdict, detail = _judge(case, None, "\n".join(found.lines), found)
        return done(verdict, detail, list(found.lines))
    rc, output, problem = _run_command(root, case.run, timeout)
    if problem:
        return done("UNRUNNABLE", problem)
    verdict, detail = _judge(case, rc, output, None)
    return done(verdict, detail, output.splitlines())
