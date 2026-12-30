from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusactive, statuspacket
from ..found import Found, _root
from .section import _domain_read, compute_section
from .lines import _ledger_lines, section_lines
from .bodyform import flagged_body
from .board import _read_board


def run_claims_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The inputs
    are validated exactly as the report validates them — a
    config problem, an empty repo pool — and each refuses in
    plain words before any board is read. Nothing is written
    and no watermark moves: the watermark file is not even
    opened. The run fails on a collision or on a board it
    could not read; a lapse alone never fails it."""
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
    boards: list[dict] = []
    domain_claims: list[dict] | None = None
    domain_span: dict | None = None
    domain_problem = ""
    domain_tried = False
    for repo in watch.repos:
        if watch.claims_mode_for(repo) == "off":
            boards.append(
                {"repo": repo, "issues": [], "problem": "", "mode": "off"}
            )
            continue
        form = watch.claims_form_for(repo)
        if form == "assignment":
            if not domain_tried:
                domain_tried = True
                domain_claims, domain_span, domain_problem = (
                    _domain_read(watch.claims_domain)
                )
            if domain_claims is None:
                boards.append(
                    {
                        "repo": repo,
                        "issues": None,
                        "problem": domain_problem,
                        "form": "assignment",
                    }
                )
                continue
            own = [
                claim
                for claim in domain_claims
                if claim["repo"] in (repo, repo.rsplit("/", 1)[-1])
            ]
            entries, problem = _read_board(
                repo, moment, "assignment", own
            )
            boards.append(
                {
                    "repo": repo,
                    "issues": entries,
                    "problem": problem,
                    "form": "assignment",
                    "domain_span": domain_span,
                }
            )
            continue
        entries, problem = _read_board(repo, moment)
        boards.append(
            {"repo": repo, "issues": entries, "problem": problem}
        )
    section = compute_section(boards, moment)
    counts = section["counts"]
    off = sum(
        1 for entry in section["repos"] if entry["verdict"] == "off"
    )
    lines = [
        f"claims check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s)"
        + (f", {off} of them off" if off else "")
        + f", {counts['claims']} "
        "claim(s) on the watched boards)",
    ]
    lines.extend(_ledger_lines(section))
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = (
        "PASS" if section["state"] in ("clean", "flagged") else "FAIL"
    )
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "claims": counts["claims"],
        "collisions": counts["collisions"],
        "lapsed": counts["lapsed"],
        "released": counts["released"],
        "malformed": counts["malformed"],
        "unrecorded": counts["unrecorded"],
        "state": section["state"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def claims_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status claims-check``."""
    found, section = run_claims_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    # The served body is the flagged form (GR #2724); --all
    # serves the run's whole ledger, as it always has.
    if not bool(getattr(ctx.args, "all", False)):
        found = flagged_body(found, section)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
