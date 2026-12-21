"""The settled-green wake's holder judgment (GR #1538):
who holds the work a PR carries, read through the claims
record.

The settled-green derivation (GR #1479, extended by
#1538) knows the settlement and the PR; the wake's
addressee is the third fact, and it is not the adapter's
to invent — it stands in the claims record, the claim
grammar on the face of the issue the PR works on. This
module is that record's reader, pure over the texts it
is handed: the live read (the adapter live source's
``holder_for``) gathers the PR's record and each named
issue's comment bodies and hands them here.

The reading, in its order:

- **The PR's candidate issues are its own record's
  readings** — the landing closing's two readings
  (``landingclose.closing_refs``: the Refs-line and
  closing-keyword references first, the title's
  references where the record carries none), so a PR
  names its issues the same way at green as at merge.
- **Per issue, the standing claim is read in the claims
  ledger's grammar** — the protocol's §3 form the claim
  tool posts: a comment opening with ``/claim`` sets its
  ``Agent:`` line's hold; a comment opening with
  ``/release`` ends that Agent's own hold (the release
  grammar: a release is of its author's hold, and
  another agent's release ends nothing); a later claim
  by the same agent supersedes its own earlier block
  without moving the hold's start. A claim block naming
  no agent names no holder.
- **When two agents' holds stand live together** — a
  collision, which the ledger names as its own defect —
  the earliest standing claim holds (§3: first claim
  wins), and the wake addresses that holder.
- **The first candidate issue with a standing holder
  is the PR's holding.** A PR whose referenced issues
  carry no standing claim is held by no one: its
  settled green wakes no one — silence by addressing
  (GR #1503), not by absence.
"""

from __future__ import annotations

from .landingclose import closing_refs


def _agent_line(lines: list[str]) -> str:
    """The ``Agent:`` line's value in a claim or release
    block, or "" when the block names no agent."""
    for line in lines:
        if line.lower().startswith("agent:"):
            return line.split(":", 1)[1].strip()
    return ""


def standing_agent(texts: list[str]) -> str:
    """The agent whose claim stands over one issue's
    comment texts, handed in board order; "" when no
    claim stands. Pure: the same texts in the same order
    always name the same holder."""
    holds: dict[str, int] = {}
    order = 0
    for text in texts:
        lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
        if not lines:
            continue
        if lines[0] == "/claim":
            agent = _agent_line(lines[1:])
            if agent and agent not in holds:
                holds[agent] = order
                order += 1
        elif lines[0] == "/release":
            agent = _agent_line(lines[1:])
            if agent:
                holds.pop(agent, None)
    if not holds:
        return ""
    return min(holds, key=holds.get)


def candidate_issues(pr_payload: dict) -> list[int]:
    """The issues a PR's record names, under the landing
    closing's two readings in their order."""
    refs, _named_by = closing_refs(pr_payload)
    return refs


def resolve_holder(
    pr_payload: dict, comments_by_issue: dict[int, list[str]]
) -> dict | None:
    """The PR's standing holding — ``{"holder", "issue"}``
    for the first candidate issue whose claim stands —
    or None when no candidate carries one. An issue the
    comments map does not carry reads as claimless: the
    caller hands the map it read, and an unread issue
    names no holder rather than guessing one."""
    for number in candidate_issues(pr_payload):
        agent = standing_agent(comments_by_issue.get(number, []))
        if agent:
            return {"holder": agent, "issue": number}
    return None
