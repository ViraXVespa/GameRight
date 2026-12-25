from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso
from .judge import compute_section
from .substrates import read_substrates, resolve_references


PROVENANCE_PACKET = (
    "boards from the packet's own repo read at {at}: open "
    "PR and issue numbers per watched repo, a number open on "
    "no watched board probed with `gh pr view` / `gh issue "
    "view` in config order (the first board carrying the "
    "number decides); live claims from the Active Work "
    "cross-check's read; substrates read by running the "
    "commands design/status.yaml declares under "
    "mechanisms:, each named beside its verdict"
)


def section_for_packet(
    steps: list[dict],
    sections: list[dict],
    states_by_repo: dict[str, dict],
    active_section: dict | None,
    commands: dict[str, str],
    root: Path,
    moment: datetime,
) -> dict:
    """The mechanism gate's section for one packet build:
    the boards come from the packet's own per-repo sections
    (the open PR numbers it read, and the issue states read
    beside them) and the cross-check's live-claim counts
    when that section stands in the same packet; the
    substrates are read here, by the commands the watch
    declares. A repo whose packet read failed carries its
    problem into the gate — the gate judges it unknown,
    never zero."""
    claims_by_repo: dict[str, int | None] = {}
    if active_section:
        for stream in active_section["streams"]:
            claims_by_repo[stream["repo"]] = stream["live_claims"]
    boards: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if section.get("read") != "ok":
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "open_issues": None,
                    "live_claims": None,
                    "problem": section.get("problem", ""),
                }
            )
            continue
        states = states_by_repo.get(repo, {})
        boards.append(
            {
                "repo": repo,
                "open_prs": {
                    int(rec["number"])
                    for rec in section["prs"]["open"]
                },
                "open_issues": {
                    int(number)
                    for number, state in states.items()
                    if str(state) == "OPEN"
                },
                "live_claims": claims_by_repo.get(repo),
                "problem": "",
            }
        )
    substrates = read_substrates(commands, root)
    resolutions = resolve_references(steps, boards)
    return compute_section(
        steps,
        boards,
        resolutions,
        substrates,
        PROVENANCE_PACKET.format(at=_iso(moment)),
    )


def _context_words(step: dict) -> str:
    return step["context"] or "the checkpoint"


def _excerpt(text: str, limit: int = 140) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def section_lines(section: dict) -> list[str]:
    """The gate's plain-words lines: the agreement stated
    when every step stands, the human-gated steps named as
    standing on the owner's word (never as verified), one
    line per unverified reference and per defect, and the
    no-steps state stated as itself. A named mechanism the
    check could not verify is printed, never carried
    silently — that silence is the failure the gate exists
    against."""
    state = section["state"]
    if state == "no-steps":
        return [
            "Next-step check: the checkpoint names no next "
            "steps in the shape the check reads (a line "
            "opening 'Next step ... :'), so there is nothing "
            "for the check to stand behind — either the steps "
            "stand in another shape, or none stand."
        ]
    lines: list[str] = []
    for step in section["steps"]:
        context = _context_words(step)
        if step["verdict"] == "bare":
            lines.append(
                f"Next-step check: {context} names a next "
                f"step with no mechanism in it — '"
                f"{_excerpt(step['text'])}' — and a "
                "mechanism-less next step is a defect (R6), "
                "not a state to note."
            )
        elif step["verdict"] == "dead":
            notes = "; ".join(
                ref["note"] for ref in step["references"]
            )
            lines.append(
                f"Next-step check: {context}'s next step "
                f"names no standing mechanism — {notes} — so "
                "the step stands on nothing live."
            )
        for ref in step["references"]:
            if ref["verdict"] == "unverified":
                lines.append(
                    f"Next-step check: {context} names "
                    f"{ref['name']}, but {ref['note']} — "
                    "named, not verified."
                )
        if step["verdict"] == "human-gated":
            lines.append(
                f"Next-step check: {context}'s next step "
                "stands on the owner as its named mechanism "
                "— the check records it; it cannot verify a "
                "person."
            )
    if state == "sound":
        lines.append(
            "Next-step check: every next step in the "
            "checkpoint names a mechanism, and every "
            "mechanism the check can reach stands live."
        )
    elif state == "defective":
        lines.append(
            "Next-step check: the checkpoint carries a next "
            "step that does not stand on a live mechanism — "
            "the lines above name where."
        )
    else:
        lines.append(
            "Next-step check: no next step is "
            "mechanism-less, but the lines above name "
            "mechanisms the check could not verify — a named "
            "mechanism it cannot stand behind is not a "
            "verified one."
        )
    return lines
