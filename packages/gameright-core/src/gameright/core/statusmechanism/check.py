from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusactive, statuspacket
from ..found import Found, _root
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso
from .section import _context_words, section_lines
from .substrates import _read_boards, read_substrates, resolve_references
from .judge import compute_section
from .grammar import parse_next_steps


PROVENANCE_STANDALONE = (
    "boards read through `gh` at {at}: open PR and issue "
    "numbers from `gh pr list` / `gh issue list` per "
    "watched repo, a number open on no watched board probed "
    "with `gh pr view` / `gh issue view` in config order "
    "(the first board carrying the number decides); live "
    "claims from one `gh issue list --json number,comments` "
    "read per repo, in the contributor protocol §3 grammar; "
    "substrates read by running the commands "
    "design/status.yaml declares under mechanisms:, each "
    "named beside its verdict"
)


def run_mechanism_check(
    root: Path,
    *,
    requester: str = statuspacket.DEFAULT_REQUESTER,
    repos_override: list[str] | None = None,
    now: datetime | None = None,
) -> tuple[Found, dict | None]:
    """(Found, section) for one standalone check. The inputs
    are validated exactly as the report validates them — a
    config problem, no checkpoint configured, a checkpoint
    that is not a file or cannot be read — and each refuses
    in plain words before any board or substrate is read.
    Nothing is written and no watermark moves: the watermark
    file is not even opened."""
    from ..statusreport import _resolve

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
                "the check reads next steps from the driver "
                "checkpoint, and no path is named. Declare "
                "checkpoint: in design/status.yaml (the "
                "requester's profile, or the top level). The "
                "check did not run."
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
    steps = parse_next_steps(checkpoint_text)
    boards = _read_boards(watch.repos, moment)
    substrates = read_substrates(watch.mechanisms, root)
    resolutions = resolve_references(steps, boards)
    section = compute_section(
        steps,
        boards,
        resolutions,
        substrates,
        PROVENANCE_STANDALONE.format(at=_iso(moment)),
    )
    lines = [
        f"mechanism check for requester {watch.requester!r} "
        f"({len(watch.repos)} repo(s), {len(steps)} next "
        "step(s))",
    ]
    for step in section["steps"]:
        if step["verdict"] in ("ok", "human-gated"):
            live = sum(
                1
                for ref in step["references"]
                if ref["verdict"] == "live"
            )
            lines.append(
                f"{_context_words(step)}: {step['verdict']} — "
                f"{len(step['references'])} mechanism "
                f"reference(s), {live} verified live."
            )
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "requester": watch.requester,
        "repos": len(watch.repos),
        "steps": len(section["steps"]),
        "state": section["state"],
        "problems": sum(
            1
            for s in section["steps"]
            if s["verdict"] in ("dead", "bare")
        ),
        "unverified": sum(
            1 for s in section["steps"] if s["verdict"] == "unverified"
        ),
    }
    return Found(lines=lines, status=status, fields=fields), section


def mechanism_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status mechanism-check``."""
    found, _section = run_mechanism_check(
        _root(ctx),
        requester=str(
            getattr(ctx.args, "requester", "")
            or statuspacket.DEFAULT_REQUESTER
        ),
        repos_override=getattr(ctx.args, "repo", None) or None,
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
