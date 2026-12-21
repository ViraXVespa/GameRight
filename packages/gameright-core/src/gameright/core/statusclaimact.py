"""The claim command's claim act (issue #681), and
the :class:`Act` both acts stand on.

An :class:`Act` carries one act's target and run
state. The claim act: guard on the ledger's read
(another agent's live claim refuses; the same agent's
standing claim completes idempotently), derive the
Row (``statusclaimtext``), post the block, ensure the
labels, and verify — the ledger's re-read must show
the claim standing, keyed as derived, with the label
pair beside it, or the run names what it shows
instead. The release act stands in
``statusclaimrelease`` on the same Act.

Every half-act is named with its reason and remedy —
the claim comment standing without one of its labels,
the release standing without its labels' removal —
and a re-run completes it: the standing state is read
first, and no second block is ever posted over one
that stands.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from . import statusclaimboard as board
from . import statusclaims, statuspacket, statusrows
from . import statusclaimtext as text
from .found import Found

PROVENANCE = (
    "the act and its verification read the issue through "
    "`gh` at {at}: the issue's body, comments and labels "
    "from `gh issue view --json body,comments,labels,"
    "state`, the repo's open PRs from `gh pr list --state "
    "open --json number,title,body,createdAt,updatedAt`; "
    "the claim and release blocks are composed by the "
    "tool and verified against the claims ledger's own "
    "grammar before posting; the labels are applied "
    "(and created, when the board lacks them) through "
    "`gh` in the same act"
)


def live_claims(entry: dict | None) -> list[dict]:
    """The claims the ledger reads live on an issue —
    the standing one and any colliding later one."""
    if not entry:
        return []
    return [
        claim
        for claim in entry["claims"]
        if claim["state"] in ("standing", "colliding")
    ]


def scope_words(claim: dict) -> str:
    door = claim.get("door") or ""
    job = claim.get("job") or ""
    if door:
        name = f"{door}.{job}" if job else door
        if claim.get("batch"):
            return f"door {name}, batch {claim['batch']}"
        return f"door {name} (no row)"
    exception = claim.get("exception") or ""
    if exception:
        return f"no door ({exception})"
    if claim.get("batch"):
        return f"row {claim['row']}, batch {claim['batch']}"
    return f"row {claim['row']}"


@dataclass
class Act:
    """One act's target and run state: the lines and
    fields the run accumulates, shared by both acts."""

    repo: str
    issue: int
    agent: str
    moment: datetime
    lines: list
    fields: dict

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

    def _carry(self, claim: dict) -> None:
        self.fields["row"] = claim["row"]
        self.fields["batch"] = claim["batch"]
        self.fields["door"] = claim["door"]

    def _post_claim(
        self, record: dict, batch: str, note: str
    ) -> Found | None:
        """Post the claim block; a Found refusal when
        the act cannot proceed, None when it posted."""
        repo, issue, agent = self.repo, self.issue, self.agent
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        derivation = statusrows.find_record(
            record.get("body"),
            [c.get("body") for c in comments if isinstance(c, dict)],
        )
        doors = None
        door_note = ""
        if (
            derivation is not None
            and derivation.get("kind") == "none"
            and str(derivation.get("reason") or "").startswith("door:")
        ):
            doors, door_note = text.declared_doors(repo)
        row_line, refusal = text.derive_row(
            derivation, batch, doors, door_note
        )
        if refusal:
            return self.fail("no-row", refusal)
        date_text = self.moment.date().isoformat()
        body = text.claim_block(agent, row_line, date_text, note)
        parsed = statusclaims.parse_claim_record(body, doors)
        if parsed is None or "malformed" in parsed:
            # By construction this cannot happen; the
            # check stands so a composed block is never
            # posted on the tool's own say-so.
            return self.fail(
                "misshapen-block",
                "the composed claim block does not parse "
                "in the ledger's grammar — it was not "
                "posted. The defect is the tool's, and "
                "it is named rather than posted past.",
            )
        self._carry(parsed)
        url = board.post_comment(repo, issue, body) or ""
        if not url:
            return self.fail(
                "post-failed",
                f"the claim comment could not be posted "
                f"to {repo} #{issue} through `gh` — "
                "nothing was applied: no comment stands "
                "and the label was not attempted, so the "
                "act leaves no half behind it.",
            )
        self.lines.append(
            f"claim posted to {repo} #{issue} ({url}): "
            f"Row: {row_line}, keyed from the issue's "
            f"derivation record ({derivation['source']}), "
            f"Date: {date_text}."
        )
        return None

    def _verify_claim(self) -> Found:
        repo, issue, agent = self.repo, self.issue, self.agent
        record2, entry2, problem = self.reread()
        if record2 is None:
            return self.fail(
                "unverified",
                "the act's verification re-read failed: "
                + problem,
            )
        own2 = [
            c for c in live_claims(entry2) if c["agent"] == agent
        ]
        if not own2:
            return self.fail(
                "unverified",
                "the verification re-read does not show "
                f"{agent}'s claim standing live on "
                f"{repo} #{issue} — the act does not "
                "claim a success its own reader cannot "
                "see.",
            )
        own = own2[0]
        if own["state"] == "colliding":
            return self.fail(
                "collision",
                f"the claim posted and the label stands, "
                f"but the re-read shows {repo} #{issue} "
                "in collision — another live claim "
                "arrived while the act ran. The collision "
                "is the gate's to name and the issue's "
                "to resolve; the first claim stands (§3).",
            )
        standing_labels = board.label_names(record2)
        missing = [
            label
            for label in (board.CLAIM_LABEL, board.ACTIVE_LABEL)
            if label not in standing_labels
        ]
        if missing:
            named = (
                f"the {missing[0]} label does not stand"
                if len(missing) == 1
                else "the "
                + f"{board.CLAIM_LABEL} and "
                + f"{board.ACTIVE_LABEL} labels do not stand"
            )
            return self.fail(
                "half-act-label",
                f"the claim stands live in the ledger, "
                f"but {named} on the issue in the "
                "verification re-read — the act is a "
                "half-act, and re-running the claim "
                "completes it.",
            )
        self.lines.append(
            f"verified by the ledger's re-read: "
            f"{agent}'s claim on {repo} #{issue} stands "
            f"live ({scope_words(own)}, claimed "
            f"{own['date']}), and the "
            f"{board.CLAIM_LABEL} and "
            f"{board.ACTIVE_LABEL} labels stand on the "
            "issue."
        )
        self.lines.append(self.provenance_line())
        return Found(
            lines=self.lines, status="PASS", fields=self.fields
        )
