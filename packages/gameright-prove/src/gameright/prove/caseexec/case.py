from __future__ import annotations
import time
from pathlib import Path
from gameright.core.found import Found
from gameright.core.registry import Registry
from ..cases import Case
from .run import CaseOutcome, _judge_result_text, _run_check, _run_command, _run_shot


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
