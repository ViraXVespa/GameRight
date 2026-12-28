"""The platform sweep over one tree."""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from gameright.core import platformfact
from gameright.core.found import Found, _clip, _gh_json, _git
from gameright.core.platformtests import PLATFORM_CASES_FILE
from .declare import PlatformCase, load_platform_cases
from .execute import Outcome, execute


def issue_state(ref: str) -> str | None:
    """'open' or 'closed' for owner/repo#N, None when unreadable."""
    repo, number = ref.split("#")
    data = _gh_json("api", f"repos/{repo}/issues/{number}")
    state = data.get("state") if isinstance(data, dict) else None
    return state if state in ("open", "closed") else None


def settle_known(outcome: Outcome, refs: tuple[str, ...], state=issue_state) -> Outcome:
    """A failure under an open known issue is KNOWN; once every
    named issue is closed the case must pass."""
    if not refs:
        return outcome
    outcome.known = list(refs)
    states = {ref: state(ref) for ref in refs}
    unread = [ref for ref, s in states.items() if s is None]
    if outcome.verdict == "PASS":
        still = [ref for ref, s in states.items() if s == "open"]
        if still:
            outcome.detail += f"; passes while {', '.join(still)} is still open"
        return outcome
    if outcome.verdict != "FAIL":
        return outcome
    if unread:
        outcome.verdict = "UNRUNNABLE"
        outcome.detail += f"; could not read known issue {', '.join(unread)}"
        return outcome
    opened = [ref for ref, s in states.items() if s == "open"]
    if opened:
        outcome.verdict = "KNOWN"
        outcome.detail += f"; known under {', '.join(opened)}"
    else:
        outcome.detail += f"; {', '.join(refs)} is closed, so this case must pass"
    return outcome


def _listing(cases: list[PlatformCase], scope: dict[str, str], platform: str) -> Found:
    lines = [f"platform cases in {PLATFORM_CASES_FILE} ({platform}): {scope[platform]}"]
    for case in cases:
        what = f"{len(case.tests)} test module(s)" if case.tests else case.case.run
        lines.append(_clip(f"  {case.id} [{', '.join(case.platforms)}] {what} — {case.case.why}"))
    held = sum(Path(t).name.startswith("test") for c in cases for t in c.tests)
    return Found(lines, "INFO", {"cases": len(cases), "held_tests": held, "platform": platform})


def run_platform(root: Path, *, only: str = "", python: str = "", timeout: int = 900,
                 jobs: int = 1, out: str = "", listing: bool = False) -> Found:
    cases, scope, problem = load_platform_cases(root)
    if problem:
        return Found([problem], "FAIL", {"error": "platform-cases"})
    if cases is None:
        return Found([f"{root} declares no {PLATFORM_CASES_FILE}; nothing was run."],
                     "INFO", {"cases": 0})
    platform = platformfact.detect_platform()
    if platform not in scope:
        return Found([f"the platform sweep covers {', '.join(scope)}; this machine is {platform}."],
                     "FAIL", {"error": "platform"})
    if listing:
        return _listing(cases, scope, platform)
    if only:
        cases = [c for c in cases if c.id == only]
        if not cases:
            return Found([f"no platform case named {only!r}."], "FAIL", {"error": "case"})
    here = [c for c in cases if platform in c.platforms]
    elsewhere = [c.id for c in cases if platform not in c.platforms]
    python = python or sys.executable

    def one(case: PlatformCase) -> Outcome:
        return settle_known(execute(root, case, python, timeout), case.known.get(platform, ()))

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        outcomes = list(pool.map(one, here))
    counts = {v: sum(o.verdict == v for o in outcomes)
              for v in ("PASS", "FAIL", "KNOWN", "UNRUNNABLE", "SKIPPED")}
    lines = [f"platform sweep on {platform}: {scope[platform]}"]
    for o in outcomes:
        lines.append(_clip(f"{o.verdict:<10} {o.id} ({o.seconds}s) {o.detail}"))
        if o.verdict in ("FAIL", "UNRUNNABLE"):
            shown = o.failures[:3] if o.failures else [l for l in o.output if l.strip()][-4:]
            lines.extend("    " + _clip(line) for line in shown)
    if elsewhere:
        lines.append(_clip(f"not for {platform}: {', '.join(elsewhere)}"))
    if out:
        code, head, _ = _git(root, "rev-parse", "HEAD")
        report = {"platform": platform, "head": head.strip() if code == 0 else "",
                  "scope": scope[platform], "counts": counts, "not_for_platform": elsewhere,
                  "cases": [asdict(o) for o in outcomes]}
        Path(out).expanduser().write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        lines.append(f"report: {out}")
    status = "FAIL" if counts["FAIL"] or counts["UNRUNNABLE"] else "PASS"
    if not outcomes:
        status = "INFO"
    fields = {"platform": platform, **{k.lower(): v for k, v in counts.items()}}
    return Found(lines, status, fields)
