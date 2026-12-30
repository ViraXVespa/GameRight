"""bodyform — the served-body form of the standalone claims
check (GR #2724).

The Author's output principle: a command's default output is
its verdict; detail is the exception — carried when the verdict
is a failure, or produced when a flag asks for it. The check's
`Found` lines are the machine record programmatic consumers
read (the test kit and the standalone suite read
`run_claims_check`'s Found), and that record stands whole.
What the standalone command *serves* as its default body is
this form:

  the header verbatim, one count line per read repo carrying
  its live claims as a count — the standing and colliding
  states, the claims live on the board — the flagged set
  whole, exactly as `section_lines` composes it (collisions,
  lapsed, released, malformed and unrecorded claims, the
  assignment fossils, the closing state line), and the
  provenance line verbatim.

The whole ledger — one line per claim, every state — is the
excess this form drops: the live population enumerated beside
its own exceptions. It stands behind `--all`, byte-identical
to the run's standing body. A board declared off or one that
could not be read carries no count line — its naming line in
the flagged set is its account, as it stands in the ledger.

Refusals (a bad config, an empty pool — no section stands)
serve as composed: no section stands, and the body is already
its verdict's own explanation. The packet and report path
(`section_for_packet`, `section_lines`,
`section_lines_composed`) never passes through here: `status
report` keeps the full enumeration its own form carries.
"""
from __future__ import annotations

from ..found import Found
from .lines import _display, section_lines

_LIVE_STATES = ("standing", "colliding")


def _live_count(repo_entry: dict) -> int:
    """A read repo's live claims: the standing and colliding
    states — the claims live on the board. Lapsed, released
    and unrecorded claims are the flagged set's account, not
    this count's."""
    return sum(
        1
        for item in repo_entry["issues"]
        for claim in item["claims"]
        if claim["state"] in _LIVE_STATES
    )


def flagged_body(found: Found, section: dict | None) -> Found:
    """``found`` with its lines in the flagged form, for the
    standalone command's boundary. Status and fields stand
    exactly as the run composed them; only the served lines
    change. A run that composed no section — a refusal —
    stands as composed."""
    if section is None:
        return found
    lines = [found.lines[0]]
    for repo_entry in section["repos"]:
        if repo_entry["verdict"] != "read":
            continue
        lines.append(
            f"{_display(repo_entry['repo'])}: "
            f"{_live_count(repo_entry)} live claim(s) "
            "stand on the board."
        )
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    return Found(lines=lines, status=found.status, fields=found.fields)
