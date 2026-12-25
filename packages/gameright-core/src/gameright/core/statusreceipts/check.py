from __future__ import annotations
import sys
from datetime import datetime, timezone
from pathlib import Path
from ..found import Found
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts
from .board import _probe, _read_board, repo_verdict
from .section import compute_section, section_lines
from .batch import parse_batch


def run_receipts_check(
    repos: list[str],
    batch_text: str,
    batch_source: str,
    since: datetime,
    until: datetime,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. An
    empty repo pool refuses in plain words before any
    board is read — a check over no board would say
    nothing. Nothing is written; the run fails on any
    state but complete, so a receipts cron can hold its
    send on the exit."""
    moment = now if now is not None else datetime.now(timezone.utc)
    if not repos:
        return Found(
            lines=[
                "no board is named: pass --repo owner/name "
                "for the board whose merges the batch must "
                "cover (repeatable). A check over no board "
                "would say nothing, so the check did not run."
            ],
            status="FAIL",
            fields={"error": "no-repos"},
        ), None
    batch = parse_batch(batch_text)
    verdicts: list[dict] = []
    for repo in repos:
        board, problem = _read_board(repo)
        verdicts.append(
            repo_verdict(repo, board, problem, batch, since, until, _probe)
        )
    section = compute_section(
        verdicts, batch, batch_source, since, until, moment
    )
    counts = section["counts"]
    lines = [
        f"receipts check over {len(repos)} board(s), "
        f"window {section['window']['since']} .. "
        f"{section['window']['until']} "
        f"({counts['covered']} merge(s) covered, "
        f"{counts['missing']} missing, "
        f"{counts['ambiguous']} ambiguous, "
        f"{counts['unconfirmed']} unconfirmed)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "complete" else "FAIL"
    fields = {
        "repos": len(repos),
        "state": section["state"],
        "covered": counts["covered"],
        "missing": counts["missing"],
        "ambiguous": counts["ambiguous"],
        "unconfirmed": counts["unconfirmed"],
        "outside": counts["outside"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def receipts_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status receipts-check``."""
    args = ctx.args
    repos = [str(repo) for repo in (getattr(args, "repo", None) or [])]
    batch_arg = str(getattr(args, "batch", "") or "")
    since_raw = str(getattr(args, "since", "") or "")
    until_raw = str(getattr(args, "until", "") or "")
    if not repos:
        return _refusal(
            ctx,
            [
                "name the board: --repo owner/name, the "
                "repo whose merges the batch must cover "
                "(repeatable). The check derives the "
                "window's merges from the board itself; "
                "with no board named there is nothing to "
                "derive from, so the check did not run."
            ],
            "no-repos",
        )
    if not batch_arg:
        return _refusal(
            ctx,
            [
                "name the batch: --batch PATH, the "
                "receipts batch file to check, or --batch "
                "- to read it from stdin. The check did "
                "not run."
            ],
            "no-batch",
        )
    since = _parse_ts(since_raw) if since_raw else None
    if since is None:
        return _refusal(
            ctx,
            [
                "name the window's opening instant: "
                "--since 2026-12-13T15:00:42-06:00 (an ISO "
                "instant; a desk's receipts cron passes "
                "its last successful send). A completeness "
                "claim without its window is the hand-wave "
                "this gate replaces, so the check did not "
                "run."
            ],
            "no-window",
        )
    moment = datetime.now(timezone.utc)
    until = _parse_ts(until_raw) if until_raw else moment
    if until is None:
        return _refusal(
            ctx,
            [
                f"--until ({until_raw!r}) is not an ISO "
                "instant the check can read; name the "
                "window's closing instant or omit it for "
                "the run's instant. The check did not run."
            ],
            "bad-window",
        )
    if until < since:
        return _refusal(
            ctx,
            [
                f"the window closes ({_iso(until)}) before "
                f"it opens ({_iso(since)}): name a window "
                "that runs forward. The check did not run."
            ],
            "bad-window",
        )
    if batch_arg == "-":
        batch_text = sys.stdin.read()
        batch_source = "stdin"
    else:
        batch_path = Path(batch_arg).expanduser()
        try:
            batch_text = batch_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return _refusal(
                ctx,
                [
                    f"the batch at {batch_arg} cannot be "
                    "read as UTF-8 text, so there is no "
                    "batch to check; the check did not run."
                ],
                "batch-unreadable",
            )
        batch_source = str(batch_path)
    found, _section = run_receipts_check(
        repos, batch_text, batch_source, since, until, now=moment
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
