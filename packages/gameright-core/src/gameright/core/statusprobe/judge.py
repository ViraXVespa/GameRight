"""The probe judges (issue #963): pure comparisons
of a surface's reading against a probe's injected
truth. Each judge returns ``(state, divergence)`` —
state one of ``pass``, ``divergence``, ``invalid``;
a divergence is the settled filing shape (the probe
id, the hop, the surface, the injected truth, the
actual reading, the read time, the tolerance
exceeded), and ``invalid`` means the probe's own
machinery malfunctioned: it files nothing and
re-runs. The judges read only the records the
surfaces themselves produce — no judge asks a
surface what the truth is.
"""
from __future__ import annotations

import re


def _divergence(
    probe: dict, surface: str, injected: str, actual: str, read_at: str
) -> dict:
    return {
        "probe": probe["id"],
        "hop": probe["hop"],
        "surface": surface,
        "injected": injected,
        "actual": actual,
        "read_at": read_at,
        "tolerance": probe["tolerance"],
    }


def _claims_entry(section: dict | None, repo: str, issue: int) -> dict | None:
    """The claims section's entry for one issue, or
    None when the section carries none (a board the
    section could not read carries no entry either —
    the caller judges that case invalid, not clean)."""
    if not isinstance(section, dict):
        return None
    for repo_entry in section.get("repos") or []:
        if repo_entry.get("repo") != repo:
            continue
        if repo_entry.get("verdict") in ("unverified", "off"):
            return None
        for entry in repo_entry.get("issues") or []:
            if entry.get("issue") == issue:
                return entry
        return {}
    return None


def judge_claim_live(
    probe: dict, section: dict | None, repo: str, issue: int,
    agent: str, read_at: str,
) -> tuple[str, dict | None]:
    """The after-claim read: a standing claim by the
    probe's agent must stand on the issue's entry."""
    entry = _claims_entry(section, repo, issue)
    if entry is None:
        return "invalid", None
    for claim in entry.get("claims") or []:
        if claim.get("agent") == agent and claim.get("state") == "standing":
            return "pass", None
    return "divergence", _divergence(
        probe, "the claims ledger's read of the issue face",
        f"a standing claim by {agent} on {repo}#{issue}",
        f"the entry reads {entry!r}",
        read_at,
    )


def judge_claim_released(
    probe: dict, section: dict | None, repo: str, issue: int,
    agent: str, read_at: str,
) -> tuple[str, dict | None]:
    """The after-release read: no live claim by the
    probe's agent stands — the release reads taken.
    An entry whose claims all read released, or no
    entry at all, is the taken form."""
    entry = _claims_entry(section, repo, issue)
    if entry is None:
        return "invalid", None
    for claim in entry.get("claims") or []:
        if claim.get("agent") == agent and claim.get("state") in (
            "standing", "colliding",
        ):
            return "divergence", _divergence(
                probe, "the claims ledger's read of the issue face",
                f"no live claim by {agent} on {repo}#{issue} "
                "after its release",
                f"the entry still reads the claim {claim.get('state')}",
                read_at,
            )
    return "pass", None


def judge_domain_claims(
    probe: dict, claims: list[dict] | None, span: dict | None,
    repo: str, issue: int, worker: str, expect: bool, read_at: str,
) -> tuple[str, dict | None]:
    """The serve's composed claims read: the probe
    issue's claim by the probe worker stands exactly
    when ``expect`` says it must."""
    if claims is None:
        return "invalid", None
    found = [
        claim
        for claim in claims
        if claim.get("issue") == issue
        and claim.get("agent") == worker
        and claim.get("repo") in (repo, repo.rsplit("/", 1)[-1])
    ]
    if expect and len(found) == 1:
        return "pass", None
    if not expect and not found:
        return "pass", None
    return "divergence", _divergence(
        probe, "the serve's composed claims read (GET /claims)",
        (
            f"exactly one standing claim for {repo}#{issue} "
            f"held by {worker}"
            if expect
            else f"no standing claim for {repo}#{issue}"
        ),
        (
            f"{len(found)} matching claim(s) stand in a read "
            f"of {(span or {}).get('standing_claims')} claims"
        ),
        read_at,
    )


def judge_packet_issue(
    probe: dict, section: dict | None, repo: str, issue: int,
    baseline_remaining: int, read_at: str,
) -> tuple[str, dict | None, int]:
    """The packet read: the probe issue stands in
    its section's new-issues list. Returns the
    section's remaining-open count beside the
    verdict, for the ledger's delta record."""
    if not isinstance(section, dict) or section.get("read") != "ok":
        return "invalid", None, -1
    issues = section.get("issues") or {}
    remaining = int(issues.get("remaining_open") or 0)
    numbers = [
        int(item.get("number") or 0) for item in issues.get("new") or []
    ]
    if issue in numbers:
        return "pass", None, remaining
    return "divergence", _divergence(
        probe, "the status packet's repo section (db form)",
        f"{repo}#{issue} standing in the section's new-issues "
        f"list, remaining_open risen from the baseline "
        f"{baseline_remaining}",
        f"the section's new list carries {numbers!r} and "
        f"remaining_open reads {remaining}",
        read_at,
    ), remaining


_REPORT_BLOCK = re.compile(
    r"^-- (.+?) --\n"
    r"New Issue - (\d+)\n"
    r"Issues Closed - (\d+)\n"
    r"Remaining Issues - (\d+)\n"
    r"PRs Merged - (\d+)",
    re.MULTILINE,
)


def report_figures(text: str) -> dict[str, dict[str, int]]:
    """The composed report's per-repo figures, keyed
    by the block's display name."""
    figures: dict[str, dict[str, int]] = {}
    for match in _REPORT_BLOCK.finditer(text or ""):
        figures[match.group(1)] = {
            "new": int(match.group(2)),
            "closed": int(match.group(3)),
            "remaining": int(match.group(4)),
            "merged": int(match.group(5)),
        }
    return figures


def packet_figures(packet: dict) -> dict[str, dict[str, int]]:
    """The packet's per-repo figures in the report's
    own terms, keyed by repo."""
    figures: dict[str, dict[str, int]] = {}
    for section in packet.get("repos") or []:
        issues = section.get("issues") or {}
        prs = section.get("prs") or {}
        figures[section.get("repo") or ""] = {
            "new": int(issues.get("new_count") or 0),
            "closed": int(issues.get("closed_count") or 0),
            "remaining": int(issues.get("remaining_open") or 0),
            "merged": int(prs.get("merged_count") or 0),
        }
    return figures


def judge_report(
    probe: dict, packet: dict, text: str, display: dict[str, str],
    read_at: str,
) -> tuple[str, dict | None]:
    """The composition read: the report's figures
    against the packet's, exact, repo by repo.
    ``display`` maps repo to the report's block name
    for it."""
    expected = packet_figures(packet)
    actual = report_figures(text)
    for repo, figures in expected.items():
        name = display.get(repo, repo)
        if actual.get(name) != figures:
            return "divergence", _divergence(
                probe, "the generate-composed status report",
                f"{repo} figures {figures!r}",
                f"the report's {name} block reads "
                f"{actual.get(name)!r}",
                read_at,
            )
    if not expected:
        return "invalid", None
    return "pass", None


def judge_verify(
    probe: dict, serve_fields: dict | None, file_fields: dict | None,
    read_at: str,
) -> tuple[str, dict | None]:
    """The checks' own reads: the serve form's
    verdict against the file form's, over the same
    head. The two forms state one truth in two
    vocabularies: over an open PR both state the
    head's verdict (green, red, unsettled); over a
    merged PR the serve form states green with its
    merged flag standing, and the file form states
    the landing verdict, landed — its checks half
    green by the landing's own derivation.
    Agreement is judged on the substance: the same
    checks verdict and the same merge state. A
    refused or uncertified state on either side is
    the harness's own failure to read — invalid."""
    if not serve_fields or not file_fields:
        return "invalid", None
    serve_state = str(serve_fields.get("state") or "")
    file_state = str(file_fields.get("state") or "")
    if not serve_state or not file_state or "refused" in (
        serve_state, file_state,
    ) or file_state == "unverified":
        return "invalid", None
    if serve_state == file_state:
        return "pass", None
    serve_merged = str(serve_fields.get("merged") or "").lower() == "true"
    if file_state == "landed" and serve_state == "green" and serve_merged:
        return "pass", None
    return "divergence", _divergence(
        probe, "status pr-verify (serve form against file form)",
        f"the file form's verdict state {file_state!r}",
        f"the serve form's verdict state {serve_state!r} "
        f"(merged={serve_merged})",
        read_at,
    )
