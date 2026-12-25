from __future__ import annotations
from datetime import datetime, timedelta, timezone
from .config import DEFAULTS, age_words, carries_directive, fmt_time, is_bot, marker, parse_time, read_marker
from .legs import PrSweepLegs


class PrSweep(PrSweepLegs):
    def __init__(self, gh, cfg: dict, now: datetime | None = None):
        self.gh, self.cfg = gh, cfg
        self.now = now or datetime.now(timezone.utc)
        self.label = cfg["label"]
        self.grace = timedelta(minutes=cfg["grace_minutes"])
        self.cure_label = cfg.get("cure_label", DEFAULTS["cure_label"])
        self.stale = timedelta(minutes=cfg.get("stale_minutes", DEFAULTS["stale_minutes"]))

    # -- the standing block, read back from the sweep's own comments
    def _block_state(self, comments: list[dict]) -> tuple[str | None, bool]:
        """(head of the latest block, whether a lift already answered it).
        Only the sweep's own (bot) comments count: a quoted marker in a
        person's comment is prose, not state."""
        blocked_head, lifted = None, False
        for c in comments:
            kind = read_marker(c["body"])
            if not kind or not is_bot(c.get("user")):
                continue
            if kind[0] == "block":
                blocked_head, lifted = kind[1].get("head"), False
            elif kind[0] == "lift":
                lifted = True
        return blocked_head, lifted

    def _block_text(self, pr: dict, age: timedelta,
                    directive: bool, zero_past_grace: bool) -> str:
        head = pr["head_sha"]
        reasons = []
        if zero_past_grace:
            reasons.append(
                f"- Its head commit (`{head[:7]}`) stands at **zero check runs**, "
                f"{age_words(age)} after the head's last activity — CI has had its "
                f"grace window ({self.cfg['grace_minutes']} minutes) and produced "
                f"nothing. Merging from this state lands the change unverified "
                f"while the pull request reads as clean.")
        if directive:
            reasons.append(
                "- Its head commit's message carries a **CI-suppression directive** "
                "(referred to by description, never quoted), so CI "
                "was switched off by the message itself.")
        return (f"{marker('block', head=head)}\n"
                f"**Blocked by the PR sweep: this pull request cannot verify itself.**\n\n"
                + "\n".join(reasons) +
                f"\n\nThe `{self.label}` label is a hard stop for merging. Push a head "
                f"whose message carries no suppression directive and whose check "
                f"runs judge settled and green, and the sweep lifts this block on "
                f"its next pass — a head whose check suites disagree is judged on "
                f"the failure standing among them, so a green run beside a failure "
                f"does not lift it. The design is "
                f"DepthDriver's PR sweeper (its issue #2133); this guard is "
                f"GameRight issue #838.")

    def _lift_text(self, pr: dict) -> str:
        head = pr["head_sha"]
        return (f"{marker('lift', head=head)}\n"
                f"**Block lifted by the PR sweep.** The head (`{head[:7]}`) now "
                f"reads settled and green over its check runs, so the "
                f"`{self.label}` label comes off.")

    # -- the cure naming, read back from the sweep's own comments
    def _cure_state(self, comments: list[dict]) -> tuple[str | None, bool]:
        """(head of the latest cure naming, whether a lift answered it).
        Only the sweep's own (bot) comments count, as for the block."""
        cured_head, lifted = None, False
        for c in comments:
            kind = read_marker(c["body"])
            if not kind or not is_bot(c.get("user")):
                continue
            if kind[0] == "cure":
                cured_head, lifted = kind[1].get("head"), False
            elif kind[0] == "curelift":
                lifted = True
        return cured_head, lifted

    def _cure_text(self, pr: dict, moved: datetime, idle: timedelta,
                   conflicted: bool, zero_past_grace: bool,
                   standing_red: bool = False,
                   failing: list[str] | None = None) -> str:
        head = pr["head_sha"]
        reasons = []
        if conflicted:
            reasons.append(
                "- It stands **in conflict with its base** (mergeable state: "
                "dirty), so no CI can start on it at all.")
        if zero_past_grace:
            reasons.append(
                f"- Its head stands at **zero check runs** past the grace "
                f"window ({self.cfg['grace_minutes']} minutes), so nothing is "
                f"verifying it.")
        if standing_red:
            names = ", ".join(f"`{name}`" for name in (failing or []))
            reasons.append(
                f"- Its head's settled check runs stand **red** "
                f"(failing: {names}), and the head has not moved since — "
                f"red in motion is the merge gate's business, but a red "
                f"head standing unmoved past the cure window is a stall "
                f"nobody is disposing (issue #1009).")
        return (f"{marker('cure', head=head, moved=fmt_time(moved))}\n"
                f"**Cure-ready (PR sweep): this branch has stopped moving "
                f"and cannot land itself.**\n\n"
                f"- Its head commit (`{head[:7]}`) is dated "
                f"**{fmt_time(moved)}** — {age_words(idle)} ago. The head has "
                f"not moved within the cure window "
                f"({self.cfg['stale_minutes']} minutes); comments and other "
                f"activity on the pull request are not branch movement.\n"
                + "\n".join(reasons) +
                f"\n\nThe `{self.cure_label}` label names this branch for a "
                f"cure worker under the standing claim machinery — the owner's "
                f"activity does not hold it. The sweep states and "
                f"dispatches nothing itself; dispatching the cure is the "
                f"desks' act. Push a head that clears the stall and the "
                f"sweep lifts this naming on its next pass. The design is "
                f"DepthDriver's PR sweeper (its issue #2213); the sweep's "
                f"block is GameRight issue #838's guard.")

    def _cure_lift_text(self, pr: dict) -> str:
        head = pr["head_sha"]
        return (f"{marker('curelift', head=head)}\n"
                f"**Cure-ready lifted by the PR sweep.** The head "
                f"(`{head[:7]}`) has moved or the stall has otherwise "
                f"cleared, so the `{self.cure_label}` label comes off.")


    def evaluate(self, pr: dict, dry_run: bool = False) -> str:
        head = pr["head_sha"]
        commit = self.gh.head_commit(head)
        checks, failing = self._checks_state(head)
        directive = carries_directive(commit["message"])
        stamps = [parse_time(pr["updated_at"])]
        if commit.get("date"):
            stamps.append(parse_time(commit["date"]))
        age = self.now - max(stamps)
        zero_past_grace = checks == "empty" and not pr["draft"] and age >= self.grace
        comments = self.gh.pr_comments(pr["number"])

        # Head movement is the head commit's own date: a push that moves
        # the branch replaces the head, while comments, labels and polls
        # — the owner's activity — never do.
        moved = parse_time(commit["date"]) if commit.get("date") else None
        idle = (self.now - moved) if moved is not None else None
        conflicted = pr.get("mergeable_state") == "dirty"
        # Settled-red standing unmoved is a stall (issue
        # #1009): the union verdict reads ``red`` only
        # when a failure stands settled — an unsettled
        # read is a wait, never a colour — so this leg
        # names no head whose runs are still in flight.
        standing_red = checks == "red"
        cure_ready = (not pr["draft"]
                      and (conflicted or zero_past_grace or standing_red)
                      and idle is not None and idle >= self.stale)

        block = self._block_leg(pr, comments, directive,
                                zero_past_grace, checks, age, dry_run)
        cure = self._cure_leg(pr, comments, cure_ready, moved, idle,
                              conflicted, zero_past_grace, dry_run,
                              standing_red=standing_red, failing=failing)
        parts = [p for p in (block, cure) if p and p != "clean"]
        return "+".join(parts) if parts else "clean"
