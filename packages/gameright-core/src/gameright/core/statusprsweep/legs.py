from __future__ import annotations
from datetime import datetime, timedelta, timezone
from ..statusprjudge import check_facts
from ..statusprverdict import merge_verdict


class PrSweepLegs:
    def _checks_state(self, head: str) -> tuple[str, list[str]]:
        """The head's check state under the union
        verdict (issue #865): the whole check-run read
        judged by pr-verify's own judge — ``empty``,
        ``unsettled``, ``red`` or ``green`` — with the
        verdict's failing names beside it, for the cure
        naming to carry. A read the judge refuses is
        the sweep's failure, never a PR's verdict: the
        sweep judges nothing under a read it cannot
        parse. A read whose runs the projection could
        not attribute to this head (issue #898) reads
        ``partial`` where nothing stood judged — never
        ``empty``, so no cure is named over a read the
        judge could not account for."""
        kept, contests, losses, problem = check_facts(
            self.gh.check_runs(head), head
        )
        if problem is not None:
            raise RuntimeError(
                f"the check-runs read for {head[:7]} was refused: {problem}"
            )
        verdict = merge_verdict(kept, None, contests=contests, losses=losses)
        return verdict.fields["checks"], list(verdict.fields.get("failing") or [])

    def _block_leg(self, pr: dict, comments: list[dict],
                   directive: bool, zero_past_grace: bool, checks: str,
                   age: timedelta, dry_run: bool) -> str:
        number, head = pr["number"], pr["head_sha"]
        finding = directive or zero_past_grace
        blocked_head, lifted = self._block_state(comments)
        standing = blocked_head is not None and not lifted

        if finding:
            if standing and blocked_head == head:
                return "already-blocked"
            if not dry_run:
                self.gh.comment(number, self._block_text(pr, age, directive, zero_past_grace))
                if self.label not in pr["labels"]:
                    self.gh.add_label(number, self.label)
            return "blocked"
        if standing:
            if checks != "green":
                # The head has not read settled and green
                # under the union verdict — a contested
                # head (a failure dominating, a green run
                # set aside) or a judged run still in
                # flight. The block holds: a failure is a
                # flag, an unsettled run a wait, and
                # neither is the sweep's to lift over.
                return "block-held"
            if not dry_run:
                self.gh.comment(number, self._lift_text(pr))
                if self.label in pr["labels"]:
                    self.gh.remove_label(number, self.label)
            return "lifted"
        if self.label in pr["labels"]:
            # The label without the sweep's block under it is a person's
            # act, not the sweep's to lift.
            return "label-not-ours"
        return "clean"

    def _cure_leg(self, pr: dict, comments: list[dict], cure_ready: bool,
                  moved: datetime | None, idle: timedelta | None,
                  conflicted: bool, zero_past_grace: bool,
                  dry_run: bool, standing_red: bool = False,
                  failing: list[str] | None = None) -> str | None:
        number, head = pr["number"], pr["head_sha"]
        cured_head, lifted = self._cure_state(comments)
        standing = cured_head is not None and not lifted

        if cure_ready:
            if standing and cured_head == head:
                return "already-cure-ready"
            if not dry_run:
                self.gh.comment(number, self._cure_text(pr, moved, idle,
                                                        conflicted,
                                                        zero_past_grace,
                                                        standing_red,
                                                        failing))
                if self.cure_label not in pr["labels"]:
                    self.gh.add_label(number, self.cure_label)
            return "cure-ready"
        if standing:
            if not dry_run:
                self.gh.comment(number, self._cure_lift_text(pr))
                if self.cure_label in pr["labels"]:
                    self.gh.remove_label(number, self.cure_label)
            return "cure-lifted"
        if self.cure_label in pr["labels"]:
            # The label without the sweep's naming under it is a person's
            # act, not the sweep's to lift.
            return "cure-label-not-ours"
        return None

    def sweep(self, dry_run: bool = False) -> list[tuple[int, str]]:
        return [(pr["number"], self.evaluate(pr, dry_run)) for pr in self.gh.open_prs()]
