from __future__ import annotations
from .. import statusactive, statusclaimboard, statusclaimdomain
from ..statusclaimact import live_claims, scope_words
from .config import _formations, _named_lapses


class ClaimsSweepEvaluate:
    def evaluate_issue(self, record: dict, entry: dict | None,
                       dry_run: bool = False) -> str:
        """The sweep's acts on one open issue, judged
        by the ledger's own entry for it. Returns the
        outcome words: the acts performed, joined with
        `+`, or `held` when a live claim stands and
        nothing needed doing, or `clean`."""
        number = record["number"]
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        labels = record.get("labels") or []
        has_label = self.label in labels
        live = live_claims(entry)
        acts: list[str] = []

        # Collision naming, read against the formations
        # the sweep has already named. A named formation
        # that no longer stands lifts silently (issue
        # #1369): no comment, no act word — the ledger's
        # re-read already states the resolution, and a
        # comment restating it is the echo the
        # comment-traffic audit cut.
        named = _formations(comments)
        if entry and entry["verdict"] == "collision":
            standing = next(
                c for c in entry["claims"] if c["state"] == "standing"
            )
            for claim in entry["claims"]:
                if claim["state"] != "colliding":
                    continue
                pair = (standing["since"], claim["since"])
                if pair in named:
                    acts.append("already-named")
                else:
                    if not dry_run:
                        self.gh.comment(
                            number, self._collision_text(standing, claim)
                        )
                    acts.append("collision-named")

        # Lapse naming: the issue's current state is a
        # lapse (no live claim stands) and the hold has
        # not been named. A lapsed hold under a live
        # successor is history the ledger flags in its
        # section; the sweep leaves it unnamed here.
        if entry and entry["verdict"] == "lapsed":
            already = _named_lapses(comments)
            for claim in entry["claims"]:
                if claim["state"] != "lapsed":
                    continue
                if claim["since"] in already:
                    acts.append("already-named")
                    continue
                if not dry_run:
                    self.gh.comment(number, self._lapse_text(number, claim))
                acts.append("lapsed-named")

        # Label reconciliation: the labels are the
        # ledger's cache, and the cache follows the
        # read — the claim label and its active
        # companion stand as a pair, exactly where a
        # live claim stands.
        has_active = self.active_label in labels
        if live:
            if not has_label:
                problem = self._ensure_board_label(dry_run)
                if problem:
                    acts.append("label-failed")
                else:
                    if not dry_run:
                        self.gh.add_label(number, self.label)
                    acts.append("labelled")
            if not has_active:
                problem = self._ensure_board_label(
                    dry_run, self.active_label
                )
                if problem:
                    acts.append("active-label-failed")
                else:
                    if not dry_run:
                        self.gh.add_label(number, self.active_label)
                    acts.append("active-labelled")
        elif has_label or has_active:
            if entry is None:
                reason = "no claim"
            elif entry["verdict"] == "lapsed":
                reason = "lapsed"
            elif entry["verdict"] == "released":
                reason = "released"
            else:
                reason = "no claim"
            if has_label:
                if not dry_run:
                    self.gh.remove_label(number, self.label)
                acts.append(f"label-removed ({reason})")
            if has_active:
                if not dry_run:
                    self.gh.remove_label(number, self.active_label)
                acts.append(f"active-label-removed ({reason})")

        if acts:
            return "+".join(acts)
        return "held" if live else "clean"

    def evaluate_issue_assignment(
        self, record: dict, entry: dict | None, dry_run: bool = False
    ) -> str:
        """The sweep's acts on one open issue of an
        assignment-form board, judged by the assignment
        ledger's entry: the assignment stands exactly
        where a live derived hold stands, the retired
        label pair comes off wherever it stands, and no
        comment is ever posted — lapse and collision
        naming retire on this form; the ledger's lines
        are the record. Under GR #1729 the derivation is
        whole, so no entry stands beyond the read: an
        assignment with no live hold is cleared, fresh
        board activity or not — the windowed read's
        scan-bounded stay retired with the window."""
        number = record["number"]
        labels = record.get("labels") or []
        assignees = statusclaimboard.assignee_logins(record)
        live = live_claims(entry)
        acts: list[str] = []
        if self.label in labels:
            if not dry_run:
                self.gh.remove_label(number, self.label)
            acts.append("label-removed (retired form)")
        if self.active_label in labels:
            if not dry_run:
                self.gh.remove_label(number, self.active_label)
            acts.append("active-label-removed (retired form)")
        # A derived hold stands on the derivation alone
        # (the field corroborates, it does not
        # constitute), so a live hold missing its board
        # half is completed by setting the assignment; a
        # hold whose window has closed is dead either way
        # and never revives.
        if live:
            if not assignees:
                login = self._login()
                if login is None:
                    acts.append("assignment-failed")
                else:
                    if not dry_run:
                        self.gh.assign(number, login)
                    acts.append("assigned")
        elif assignees:
            if entry is None:
                reason = "no claim"
            elif entry.get("assignment_fossil"):
                reason = "fossil"
            elif entry["verdict"] == "lapsed":
                reason = "lapsed"
            elif entry["verdict"] == "released":
                reason = "released"
            elif any(
                claim["state"] == "unrecorded"
                for claim in entry["claims"]
            ):
                reason = "unrecorded"
            else:
                reason = "no live claim"
            if not dry_run:
                for login in assignees:
                    self.gh.unassign(number, login)
            acts.append(f"assignment-cleared ({reason})")
        if acts:
            return "+".join(acts)
        return "held" if live else "clean"

    def evaluate_closed(self, record: dict, dry_run: bool = False) -> str:
        """The closed-issue act: the labels come off a
        closed issue still wearing either — the fossils
        the ledger cannot see, since it reads open
        issues. On an assignment-form board the
        assignment comes off too: a closed issue's hold
        is over, whoever the derivation names."""
        labels = record.get("labels") or []
        acts: list[str] = []
        if self.label in labels:
            if not dry_run:
                self.gh.remove_label(record["number"], self.label)
            acts.append("closed-label-removed")
        if self.active_label in labels:
            if not dry_run:
                self.gh.remove_label(
                    record["number"], self.active_label
                )
            acts.append("closed-active-label-removed")
        if self.form == "assignment":
            assignees = statusclaimboard.assignee_logins(record)
            if assignees:
                if not dry_run:
                    for login in assignees:
                        self.gh.unassign(record["number"], login)
                acts.append("closed-assignment-cleared")
        return "+".join(acts) if acts else "nothing"
