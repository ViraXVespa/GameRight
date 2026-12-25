from __future__ import annotations
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from .. import platformfact
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from ..statuspacket import _iso
from .declaration import TAIL_LINES, parse_declaration
from .workflows import _coverage_lines, read_ci_checks
from .issues import _issue_coverage_lines, read_issue_coverage


DOCTRINE = (
    "This gate runs the preventable checks the "
    "declaration names. Test suites are not landing "
    "checks: a failing test is signal, not a "
    "discipline miss, and this verdict says nothing "
    "about tests."
)


PROVENANCE = (
    "the declaration read fresh from {path} at {at}; "
    "entries ran in declaration order in {root}; the "
    "gate wrote nothing"
)


def _run_entry(entry: dict, root: Path) -> dict:
    """One entry's outcome: {name, run, fix, outcome,
    detail, seconds, tail, output_lines} — outcome one
    of passed / missed / unrunnable. The command runs
    without a shell in the tree root, stdin closed;
    any failure to run is the unrunnable class with
    the problem named, never an exception past here."""
    outcome = {
        "name": entry["name"],
        "run": entry["run"],
        "fix": entry["fix"],
        "outcome": "unrunnable",
        "detail": "",
        "seconds": 0.0,
        "tail": [],
        "output_lines": 0,
    }
    try:
        tokens = [
            os.path.expanduser(token)
            for token in platformfact.split_command(entry["run"])
        ]
    except ValueError as exc:
        outcome["detail"] = (
            f"the declared command does not split into an "
            f"argv ({exc})"
        )
        return outcome
    if not tokens:
        outcome["detail"] = "the declared command is empty"
        return outcome
    started = time.monotonic()
    try:
        result = subprocess.run(
            tokens,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=entry["timeout"],
            cwd=str(root),
        )
    except subprocess.TimeoutExpired:
        outcome["seconds"] = time.monotonic() - started
        outcome["detail"] = (
            f"it timed out after {entry['timeout']}s and "
            "was killed — the check did not answer"
        )
        return outcome
    except OSError as exc:
        outcome["seconds"] = time.monotonic() - started
        outcome["detail"] = f"the command could not be run ({exc})"
        return outcome
    outcome["seconds"] = time.monotonic() - started
    text = result.stdout.decode("utf-8", "replace") if result.stdout else ""
    lines = text.splitlines()
    outcome["output_lines"] = len(lines)
    outcome["tail"] = lines[-TAIL_LINES:]
    outcome["outcome"] = "passed" if result.returncode == 0 else "missed"
    outcome["detail"] = f"exit {result.returncode}"
    return outcome


def _entry_lines(outcome: dict) -> list[str]:
    """One entry's lines on the verdict: the outcome,
    its declared command, and — for a miss — the fix
    verbatim, then the bounded output tail."""
    name = outcome["name"]
    seconds = f"{outcome['seconds']:.1f}s"
    if outcome["outcome"] == "passed":
        return [
            f"ok {name} — {outcome['detail']} in {seconds} "
            f"({outcome['run']})"
        ]
    if outcome["outcome"] == "unrunnable":
        return [
            f"UNRUNNABLE {name} — {outcome['detail']} "
            f"({outcome['run']}); this entry did not run, "
            "and nothing was skipped silently"
        ]
    lines = [
        f"MISS {name} — {outcome['detail']} in {seconds} "
        f"({outcome['run']})",
        f"Fix: {outcome['fix']}",
    ]
    if outcome["output_lines"]:
        lines.append(
            f"output (last {len(outcome['tail'])} of "
            f"{outcome['output_lines']} line(s)):"
        )
        lines.extend(f"  {line}" for line in outcome["tail"])
    else:
        lines.append("output: the check printed nothing")
    return lines


def run_landing_check(
    config_path: Path,
    root: Path,
    *,
    now: datetime | None = None,
    issue: int | None = None,
) -> tuple[Found, dict]:
    """(Found, detail) for one gate run over one
    declaration file. A declaration that is not a file,
    or cannot be read as UTF-8 text, is ``unverified``
    with the problem named; a malformed declaration is
    ``defective`` and runs nothing. When ``issue``
    names the build's issue, the verdict also carries
    the issue-coverage read over the tree's roadmap —
    warning class only; the verdict's state is the
    declared set's alone. Nothing is written by the
    gate in any state."""
    moment = now if now is not None else datetime.now(timezone.utc)
    config = str(config_path)
    if not config_path.is_file():
        return _unverified(
            config, "the path is not a file", moment
        )
    try:
        text = config_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return _unverified(
            config, "the file cannot be read as UTF-8 text", moment
        )
    entries, direct, problems = parse_declaration(text)
    if problems:
        lines = [
            "landing check refused — the declaration at "
            f"{config} is malformed, and a malformed "
            "declaration runs nothing:"
        ]
        lines.extend(f"- {problem}" for problem in problems)
        fields = {
            "state": "defective",
            "checks": 0,
            "passed": 0,
            "missed": 0,
            "unrunnable": 0,
            "config": config,
            "error": "malformed-declaration",
        }
        return Found(lines=lines, status="FAIL", fields=fields), {
            "entries": [],
            "direct": [],
            "outcomes": [],
            "problems": problems,
            "coverage": None,
            "issue_coverage": None,
        }
    outcomes = [_run_entry(entry, root) for entry in entries]
    passed = sum(1 for o in outcomes if o["outcome"] == "passed")
    missed = sum(1 for o in outcomes if o["outcome"] == "missed")
    unrunnable = sum(1 for o in outcomes if o["outcome"] == "unrunnable")
    if unrunnable:
        state = "defective"
    elif missed:
        state = "missed"
    else:
        state = "clear"
    word = {
        "clear": "PASS",
        "missed": "MISS",
        "defective": "DEFECTIVE",
    }[state]
    lines = [
        f"landing check: {word} — {passed} of "
        f"{len(outcomes)} declared check(s) passed, "
        f"{missed} missed, {unrunnable} unrunnable "
        f"(declaration {config}, tree {root})",
        DOCTRINE,
    ]
    for outcome in outcomes:
        lines.extend(_entry_lines(outcome))
    coverage = read_ci_checks(root)
    named = {entry["name"] for entry in entries} | {
        step["name"] for step in direct
    }
    uncovered = [
        name for name in coverage["checks"] if name not in named
    ]
    lines.extend(_coverage_lines(coverage, uncovered))
    issue_coverage = None
    if issue is not None:
        issue_coverage = read_issue_coverage(root, issue)
        lines.extend(_issue_coverage_lines(issue, issue_coverage))
    lines.append(
        "provenance: "
        + PROVENANCE.format(path=config, at=_iso(moment), root=root)
        + "."
    )
    fields = {
        "state": state,
        "checks": len(outcomes),
        "passed": passed,
        "missed": missed,
        "unrunnable": unrunnable,
        "config": config,
        "ci_checks": len(coverage["checks"]),
        "uncovered": len(uncovered),
        "coverage": coverage["state"],
    }
    if issue_coverage is not None:
        fields["issue"] = issue
        fields["issue_coverage"] = issue_coverage["state"]
    status = "PASS" if state == "clear" else "FAIL"
    return Found(lines=lines, status=status, fields=fields), {
        "entries": entries,
        "direct": direct,
        "outcomes": outcomes,
        "problems": [],
        "coverage": {**coverage, "uncovered": uncovered},
        "issue_coverage": issue_coverage,
    }


def _unverified(
    config: str, problem: str, moment: datetime
) -> tuple[Found, dict]:
    lines = [
        f"landing check refused — the declaration at "
        f"{config} could not be read ({problem}), so no "
        "check ran and no verdict stands on this run."
    ]
    fields = {
        "state": "unverified",
        "checks": 0,
        "passed": 0,
        "missed": 0,
        "unrunnable": 0,
        "config": config,
        "error": "declaration-unreadable",
    }
    return Found(lines=lines, status="FAIL", fields=fields), {
        "entries": [],
        "direct": [],
        "outcomes": [],
        "problems": [problem],
        "coverage": None,
        "issue_coverage": None,
    }
