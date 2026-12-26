from __future__ import annotations
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _created_at(run: dict) -> datetime | None:
    raw = run.get("createdAt") or ""
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


_RESULT_RE = re.compile(r"^RESULT (PASS|FAIL)\b(.*)$", re.MULTILINE)


_FIELD_RE = re.compile(r"(\w+)=(\[[^\]]*\]|\S+)")


def _run(argv: list[str], timeout: int = 300) -> tuple[int, str, str]:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", f"{argv[0]}: could not run ({exc})"
    return done.returncode, done.stdout, done.stderr


class Signal(Exception):
    """A step failed: stop here, move nothing past it."""

    def __init__(self, step: str, evidence: str):
        super().__init__(step)
        self.step = step
        self.evidence = evidence


def _gh_json(gh: str, argv: list[str], step: str) -> object:
    code, out, err = _run([gh, *argv])
    if code != 0:
        raise Signal(step, (err.strip() or out.strip()
                            or f"gh {' '.join(argv)} failed"))
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise Signal(step, f"gh {' '.join(argv)} returned unparseable output ({exc})")


def _verdict(gameright: str, check_runs: Path, pr_read: Path,
             step: str = "judge") -> dict:
    """One pr-verify read, as fields: pass, settled,
    outstanding, failing, and the raw RESULT line."""
    code, out, err = _run([gameright, "status", "pr-verify",
                           "--check-runs", str(check_runs),
                           "--pr-read", str(pr_read)])
    text = out + err
    match = _RESULT_RE.search(text)
    if not match:
        raise Signal(step, f"pr-verify printed no RESULT line:\n{text.strip()}")
    fields = dict(_FIELD_RE.findall(match.group(2)))
    try:
        outstanding = int(fields.get("outstanding", "0"))
    except ValueError:
        outstanding = 0
    return {
        "pass": match.group(1) == "PASS",
        "state": fields.get("state", ""),
        "outstanding": outstanding,
        "failing": fields.get("failing", "[]"),
        "line": match.group(0).strip(),
        "text": text,
    }


def _fetch_reads(gh: str, repo: str, pr: int, workdir: Path,
                 step: str) -> tuple[dict, Path, Path]:
    """The canonical pair pr-verify judges, freshly read."""
    pr_data = _gh_json(gh, ["api", f"repos/{repo}/pulls/{pr}"], step)
    head = (pr_data.get("head") or {}).get("sha", "")
    runs = _gh_json(gh, ["api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"], step)
    pr_file = workdir / "pr-read.json"
    cr_file = workdir / "check-runs.json"
    pr_file.write_text(json.dumps(pr_data), encoding="utf-8")
    cr_file.write_text(json.dumps(runs), encoding="utf-8")
    return pr_data, pr_file, cr_file
