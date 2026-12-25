from __future__ import annotations
import importlib
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from gameright.core import platformfact
from gameright.core.found import Found
from gameright.core.registry import Registry
from ..cases import Case
from ..catalogs import catalogs_check
from ..contracts import contracts_check
from ..mcpparity import mcp_parity_check
from ..docssize import docs_size
from ..filecap import file_cap
from ..loadgraph import load_graph
from ..selftests import _declared, selftests_run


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
