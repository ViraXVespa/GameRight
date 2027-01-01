from __future__ import annotations
from pathlib import Path
from .. import statusclaimboard as board
from .. import statusclaims, statuspacket, statusrows
from .. import statusclaimtext as text
from ..found import Found
from .words import live_claims, scope_words


class ActPost:
    def checkout_for(self, repo: str) -> Path | None:
        """The configured checkout for ``repo`` as a Path,
        or None where the status config configures none:
        the claim machinery's render fallback for a repo
        whose design instance does not stand (GR #3064)."""
        raw = (getattr(self, "checkouts", None) or {}).get(repo)
        if not raw:
            return None
        return Path(raw).expanduser()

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
            doors, door_note = text.declared_doors(
                repo, self.checkout_for(repo)
            )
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
