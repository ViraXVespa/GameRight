from __future__ import annotations
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .. import statuspacket
from ..found import Found, _root, github_stand_down
from .claims import _read_claims
from .section import compute_section, section_lines


def run_active_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The inputs
    are validated exactly as the report validates them — a
    config problem, no checkpoint configured, a checkpoint
    that is not a file or cannot be read, a block absent,
    empty or malformed — and each refuses in plain words
    before any board is read. Nothing is written and no
    watermark moves: the watermark file is not even opened."""
    from ..statusreport import _resolve, parse_active_work

    moment = now if now is not None else datetime.now(timezone.utc)
    config, problems = statuspacket.load_config(root)
    if problems:
        return Found(
            lines=problems + ["The check did not run."],
            status="FAIL",
            fields={"requester": requester, "error": "bad-config"},
        ), None
    watch = statuspacket.resolve_watch(
        config, requester, repos_override, "", ""
    )
    if not watch.repos:
        return Found(
            lines=[
                f"no repos are configured for requester "
                f"{watch.requester!r}: pass --repo owner/name, "
                f"or name a pool in {statuspacket.CONFIG_REL}. "
                "A check over an empty pool would say nothing, "
                "so the check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-repos"},
        ), None
    if not watch.checkpoint:
        return Found(
            lines=[
                "no checkpoint is configured for this watch: "
                "the check reads Active Work from the driver "
                "checkpoint's machine-lifted block, and no path "
                "is named. Declare checkpoint: in "
                "design/status.yaml (the requester's profile, "
                "or the top level). The check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "no-checkpoint"},
        ), None
    checkpoint_path = _resolve(root, watch.checkpoint)
    if not checkpoint_path.is_file():
        return Found(
            lines=[
                f"the configured checkpoint {checkpoint_path} "
                "is not a file. The check did not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "checkpoint-missing"},
        ), None
    try:
        checkpoint_text = checkpoint_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return Found(
            lines=[
                f"the configured checkpoint {checkpoint_path} "
                "cannot be read as UTF-8 text. The check did "
                "not run."
            ],
            status="FAIL",
            fields={"requester": watch.requester, "error": "checkpoint-missing"},
        ), None
    entries, problem = parse_active_work(checkpoint_text)
    if problem:
        return Found(
            lines=[problem.rstrip(".") + ". The check did not run."],
            status="FAIL",
            fields={"requester": watch.requester, "error": "bad-checkpoint"},
        ), None
    boards: list[dict] = []
    for repo in watch.repos:
        section, read_problem, _states = statuspacket._read_repo(repo, None)
        if read_problem:
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "live_claims": None,
                    "problem": read_problem,
                }
            )
            continue
        claims, claims_problem = _read_claims(
            repo, moment, watch.claims_form_for(repo)
        )
        boards.append(
            {
                "repo": repo,
                "open_prs": section["prs"]["open_count"],
                "live_claims": claims,
                "problem": claims_problem,
            }
        )
    section = compute_section(
        [name for name, _work in entries], boards, moment
    )
    lines = [
        f"active work check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {len(entries)} named "
        "stream(s))",
    ]
    for stream in section["streams"]:
        if stream["verdict"] in ("ok", "quiet"):
            detail = (
                f"{stream['open_prs']} open PR(s), "
                f"{stream['live_claims']} live claim(s)"
            )
            named_words = "named" if stream["named"] else "not named"
            live_words = (
                "live work stands"
                if stream["verdict"] == "ok"
                else "no live work"
            )
            lines.append(
                f"{stream['repo']}: {named_words}, {live_words} "
                f"({detail}) — {stream['verdict']}."
            )
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] in ("match", "idle") else "FAIL"
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "named": len(section["named"]),
        "state": section["state"],
        "problems": sum(
            1
            for s in section["streams"]
            if s["verdict"] in (
                "named-not-live", "live-not-named", "named-not-watched",
            )
        ),
    }
    return Found(lines=lines, status=status, fields=fields), section


def active_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status active-check``."""
    down = github_stand_down(
        _root(ctx), "The active check",
        "the read of each repo's open issues and pull requests",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found, _section = run_active_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
