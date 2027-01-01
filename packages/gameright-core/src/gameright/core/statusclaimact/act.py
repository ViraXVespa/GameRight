from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from .. import statusclaimboard as board
from .. import statusclaims, statuspacket, statusrows
from ..found import Found
from .words import PROVENANCE, live_claims, scope_words
from .post import ActPost


@dataclass
class Act(ActPost):
    """One act's target and run state: the lines and
    fields the run accumulates, shared by both acts."""

    repo: str
    issue: int
    agent: str
    moment: datetime
    lines: list
    fields: dict
    # The status config's configured checkouts, by repo:
    # the claim machinery's render fallback for a repo
    # whose design instance does not stand (GR #3064).
    checkouts: dict = field(default_factory=dict)

    def fail(self, error: str, *extra: str) -> Found:
        return Found(
            lines=self.lines + list(extra),
            status="FAIL",
            fields={**self.fields, "error": error},
        )

    def provenance_line(self) -> str:
        return (
            "provenance: "
            + PROVENANCE.format(at=statuspacket._iso(self.moment))
            + "."
        )

    def reread(self) -> tuple[dict | None, dict | None, str]:
        return board.issue_entry(self.repo, self.issue, self.moment)

    # -- the claim act -------------------------------------------------

    def run_claim(
        self,
        record: dict,
        entry: dict | None,
        batch: str,
        note: str,
    ) -> Found:
        repo, issue, agent = self.repo, self.issue, self.agent
        live = live_claims(entry)
        own_live = [c for c in live if c["agent"] == agent]
        other_live = [c for c in live if c["agent"] != agent]
        if other_live:
            standing = next(
                (c for c in other_live if c["state"] == "standing"),
                other_live[0],
            )
            return self.fail(
                "held-by-another",
                f"{repo} #{issue} already stands under a "
                f"live claim — {standing['agent']} "
                f"({scope_words(standing)}, claimed "
                f"{standing['date']}) holds it. The first "
                "claim wins (§3); this tool does not post "
                "the colliding claim the gate would then "
                "name. Resolve the hold on the issue, or "
                "wait for it to lapse or be released.",
            )
        if own_live:
            own = own_live[0]
            self._carry(own)
            self.lines.append(
                f"{agent} already holds {repo} #{issue} "
                f"live ({scope_words(own)}, claimed "
                f"{own['date']}) — no second block was "
                "posted; the act completes around the "
                "standing claim."
            )
        else:
            refusal = self._post_claim(record, batch, note)
            if refusal is not None:
                return refusal
        half = board.ensure_label(repo, issue, record, self.lines)
        if not half:
            half = board.ensure_label(
                repo, issue, record, self.lines, board.ACTIVE_LABEL
            )
        if half:
            return self.fail(
                "half-act-label",
                f"the claim stands live in the ledger, "
                f"but its label half did not land: {half}. "
                "The act is a half-act — the claim comment "
                "stands and the board's label cache does "
                "not show it whole. Re-running the claim "
                "completes the act: the standing claim is "
                "read, no second block is posted, and the "
                "labels are applied.",
            )
        return self._verify_claim()
