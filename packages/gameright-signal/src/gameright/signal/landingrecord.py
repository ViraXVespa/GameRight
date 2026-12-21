"""The landing closing's composed texts (issue
#1500): the landing record and the receipts
ledger's bullet, derived from a merged PR's own
record.

The judgment half — the plan, the Prove summary's
lift, the checks summary, the marker — stands in
``landingclose``; this module composes what the
closing posts and appends, from the reads handed
in, in the forms the issue's face states: the
record from the landing receipt's composition plus
the PR body's own Prove summary plus the closing's
acts as performed, and the bullet in the ledger's
standing form, every field board-derived.
"""

from __future__ import annotations

from dataclasses import dataclass

from gameright.core.statusprcompose import assemble

from .landingclose import closing_refs, marker, prove_summary
from .landingread import checks_account


@dataclass
class Acts:

    """The closing's acts as performed, handed to the
    record's composition in the performer's own words:
    each act's outcome, stated once, as it stands."""

    pickup: str
    receipt: str
    close: str
    successor: str | None = None
    remainder: str | None = None


def derive_record(repo: str, pr_payload: dict,
                  checks_payload: dict | None,
                  checks_note: str | None,
                  issue_reads: dict,
                  branch: tuple[str, str],
                  acts: Acts) -> str:
    """The landing record posted to the issue the PR
    closes, composed from the PR's own record: the
    landing receipt's composition over the reads, the
    Prove summary lifted from the PR's body, and the
    closing's acts as performed. Posted last among the
    acts, so every line states a performed fact."""
    number = int(pr_payload.get("number") or 0)
    receipt = assemble(repo, number, pr_payload, checks_payload,
                       checks_note, issue_reads, branch)
    lines = ["## Landing record — derived by the closing "
             "automation (GR #1500)", ""]
    lines.extend(receipt.lines)
    lines.append("")
    lines.append("## Prove (from the PR's own record)")
    summary = prove_summary(pr_payload.get("body"))
    if summary is None:
        lines.append("The PR's body carries no Prove summary — "
                     "the absence stands named, not filled.")
    else:
        lines.append(summary)
    lines.append("")
    lines.append("## The closing's acts")
    lines.append(f"- Pickup: {acts.pickup}")
    lines.append(f"- Receipt: {acts.receipt}")
    if acts.successor:
        lines.append(f"- Successor: {acts.successor}")
    if acts.remainder:
        lines.append(f"- Remainder: {acts.remainder}")
    lines.append(f"- Close: {acts.close}")
    lines.append("")
    lines.append(marker(repo, number,
                        str(pr_payload.get("merge_commit_sha")
                            or "")))
    return "\n".join(lines)


def derive_receipt(repo: str, pr_payload: dict,
                   checks_payload: object) -> str:
    """The receipts ledger's bullet for this merge,
    derived from the board's record: the PR's number
    and merge sha, the first issue its record names,
    its title and Prove summary as the substance, its
    merged-at, and its checks as the watcher read
    them. One line, in the ledger's standing form."""
    number = int(pr_payload.get("number") or 0)
    sha = str(pr_payload.get("merge_commit_sha") or "")[:8]
    refs, _named_by = closing_refs(pr_payload)
    issue = f"GR #{refs[0]}" if refs else "no issue named"
    title = str(pr_payload.get("title") or "").strip()
    parts = [f"- PR #{number} (merge {sha}) — {issue}: {title}."]
    summary = prove_summary(pr_payload.get("body"))
    if summary is not None:
        flat = " ".join(summary.split())
        parts.append(flat)
    parts.append(f"Merged {pr_payload.get('merged_at')}; "
                 f"{checks_account(checks_payload, pr_payload.get('merged_at'))}.")
    return " ".join(parts)
