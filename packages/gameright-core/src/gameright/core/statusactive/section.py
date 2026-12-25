from __future__ import annotations
from datetime import datetime, timedelta, timezone
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts
from .claims import _read_claims


PROVENANCE = (
    "boards read through `gh` at {at}: open PRs from the "
    "packet's repo read; claims from `gh issue list --state "
    "open --json number,comments`, parsed in the contributor "
    "protocol §3 grammar (a comment opening /claim, with "
    "Agent:/Row:/Date: lines), a claim live while its last "
    "comment activity stands within 2 hours (protocol §3 "
    "expiry, the progress-note half; a claim kept alive only "
    "by a PR reads as lapsed here — PR linkage is the claims "
    "ledger's computation, not this check's)"
)


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def compute_section(
    named: list[str],
    boards: list[dict],
    moment: datetime,
) -> dict:
    """The packet's ``active_work`` section, from the block's
    named streams and one board record per watched repo:
    ``{"repo", "open_prs", "live_claims", "problem"}``, a
    None count/list marking the half that could not be read.

    Per stream the verdict is one of ``ok`` (named, live),
    ``named-not-live``, ``live-not-named``, ``quiet`` (neither
    named nor live), ``named-unverified`` / ``unverified``
    (the board could not be read, so the check cannot say),
    and ``named-not-watched`` for a block entry no watched
    repo carries. The section's state is ``mismatch`` when any
    direction fails on read data, ``partial`` when nothing
    failed but some board went unread, ``idle`` when nothing
    is named and nothing is live anywhere, and ``match``
    otherwise."""
    named_set = list(dict.fromkeys(named))
    streams: list[dict] = []
    watched_names: set[str] = set()
    for board in boards:
        repo = board["repo"]
        name = _display(repo)
        watched_names.add(name)
        open_prs = board.get("open_prs")
        claims = board.get("live_claims")
        problem = board.get("problem") or ""
        is_named = name in named_set
        live = bool(
            (open_prs or 0) > 0 or (claims and len(claims) > 0)
        )
        known = open_prs is not None and claims is not None
        if live:
            verdict = "ok" if is_named else "live-not-named"
        elif not known:
            verdict = "named-unverified" if is_named else "unverified"
        else:
            verdict = "named-not-live" if is_named else "quiet"
        stream: dict = {
            "repo": repo,
            "name": name,
            "named": is_named,
            "open_prs": open_prs,
            "live_claims": len(claims) if claims is not None else None,
            "claims": claims or [],
            "verdict": verdict,
        }
        if problem:
            stream["problem"] = problem
        streams.append(stream)
    for name in named_set:
        if name not in watched_names:
            streams.append(
                {
                    "repo": "",
                    "name": name,
                    "named": True,
                    "open_prs": None,
                    "live_claims": None,
                    "claims": [],
                    "verdict": "named-not-watched",
                }
            )
    problems = [
        s for s in streams
        if s["verdict"] in (
            "named-not-live", "live-not-named", "named-not-watched",
        )
    ]
    unknowns = [
        s for s in streams
        if s["verdict"] in ("named-unverified", "unverified")
    ]
    any_live = any(
        s["verdict"] in ("ok", "live-not-named") for s in streams
    )
    if problems:
        state = "mismatch"
    elif unknowns:
        state = "partial"
    elif not named_set and not any_live:
        state = "idle"
    else:
        state = "match"
    return {
        "state": state,
        "named": named_set,
        "streams": streams,
        "provenance": PROVENANCE.format(at=_iso(moment)),
    }


def section_for_packet(
    entries: list[tuple[str, str]],
    sections: list[dict],
    moment: datetime,
    claims_forms: dict[str, str] | None = None,
) -> dict:
    """The cross-check section for one packet build: the
    boards come from the packet's own per-repo sections (the
    open PR counts it already read) plus one claims read per
    repo, run here. A repo whose packet read failed carries
    its problem into the check — the check judges it unknown,
    never zero. A repo's declared claims form chooses the
    claims read (issue #1460)."""
    forms = claims_forms or {}
    boards: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if section.get("read") != "ok":
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "live_claims": None,
                    "problem": section.get("problem", ""),
                }
            )
            continue
        claims, problem = _read_claims(
            repo, moment, forms.get(repo, "comment")
        )
        boards.append(
            {
                "repo": repo,
                "open_prs": section["prs"]["open_count"],
                "live_claims": claims,
                "problem": problem,
            }
        )
    return compute_section([name for name, _work in entries], boards, moment)


def section_lines(section: dict) -> list[str]:
    """The check's plain-words lines for the rendered
    report's Active Work area: the agreement stated when the
    block and the boards agree (the idle state stated as
    itself), and one line per stream the directions fail or
    the read could not judge — a mismatch is printed on the
    surface the report exists for, never carried silently."""
    state = section["state"]
    if state == "match":
        return [
            "Active Work check: the block and the boards agree "
            "— every named stream has live work, and every "
            "stream with live work is named."
        ]
    if state == "idle":
        return [
            "Active Work check: no stream is named and no live "
            "work stands on any watched board — the house reads "
            "idle, as recorded."
        ]
    lines: list[str] = []
    for stream in section["streams"]:
        verdict = stream["verdict"]
        name = stream["name"]
        if verdict == "named-not-live":
            lines.append(
                f"Active Work check: {name} is named in the "
                f"block, but no live work stands on its board "
                f"({stream['repo']}: 0 open PRs, 0 live claims) "
                "— the block names work the board does not show."
            )
        elif verdict == "live-not-named":
            lines.append(
                f"Active Work check: {name} has live work on "
                f"its board ({stream['repo']}: "
                f"{stream['open_prs']} open PR(s), "
                f"{stream['live_claims']} live claim(s)) but "
                "is not named in the block."
            )
        elif verdict == "named-not-watched":
            lines.append(
                f"Active Work check: {name} is named in the "
                "block, but no watched repo carries that name "
                "— the check cannot stand behind it."
            )
        elif verdict in ("named-unverified", "unverified"):
            problem = stream.get("problem", "")
            if verdict == "named-unverified":
                lines.append(
                    f"Active Work check: {name} is named in "
                    f"the block, but its board could not be "
                    f"read ({problem}), so the check cannot "
                    "say whether live work stands behind it."
                )
            else:
                lines.append(
                    f"Active Work check: {name}'s board could "
                    f"not be read ({problem}), so the check "
                    "cannot say whether it should be named."
                )
    if section["state"] == "mismatch":
        lines.append(
            "Active Work check: the block and the boards "
            "disagree — the lines above name where."
        )
    else:
        lines.append(
            "Active Work check: every direction that could be "
            "read agrees; the lines above name the boards that "
            "could not be read."
        )
    return lines
