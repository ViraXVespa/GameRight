from __future__ import annotations
import re
from ..conventions import WAIT_LABELS, parse_claim
from ..envelope import Event, format_ts, make_event
from .vocabulary import DispatchVerdict, ORCHESTRATOR, Signal


class RouterDispatch:
    def check_dispatch(self, repo: str, issue_number: int) -> DispatchVerdict:
        """Before any dispatch: is this defect already in flight —
        an open claim, an active worker, or a fix riding inside
        another issue's open PR? Is it gated? A refusal names the
        carrier."""
        if self.github is None:
            return DispatchVerdict(True)
        issue = self._live_issue(repo, issue_number)
        if issue is not None:
            if "blocked" in issue.labels:
                return DispatchVerdict(False, f"{repo}#{issue_number} itself", "the issue is gated (blocked)", kind="gate")
            for text in [issue.body or "", *[c.body for c in issue.comments]]:
                claim = parse_claim(text)
                if claim is not None and claim.claimant:
                    return DispatchVerdict(False, f"claim by {claim.claimant}", "an open claim already carries this work")
            if "claimed" in issue.labels:
                return DispatchVerdict(False, f"{repo}#{issue_number} (claimed label)", "an open claim already carries this work")
        for pr in self.github.prs(repo):
            if pr.state != "open":
                continue
            if issue_number in pr.closing_refs:
                return DispatchVerdict(False, f"PR #{pr.number}", "a fix for this defect rides inside an open PR")
            text = f"{pr.title}\n{pr.body or ''}"
            if re.search(rf"(?i)\b(fix|fixes|close|closes|resolve|resolves)\s+#{issue_number}\b", text):
                return DispatchVerdict(False, f"PR #{pr.number}", "a fix for this defect rides inside an open PR")
        return DispatchVerdict(True)

    def prepare_dispatch(self, repo: str, issue_number: int, *, target: str, owner: str, now: float) -> Signal:
        """The notify-only actuator form: check, then prepare the
        packet and signal — or refuse, naming the carrier (§5 #18)."""
        verdict = self.check_dispatch(repo, issue_number)
        if not verdict.allowed:
            return self._emit("gate.changed" if verdict.kind == "gate" else "duplicate", ORCHESTRATOR,
                              f"Dispatch for {repo}#{issue_number} refused before it starts: "
                              f"{verdict.reason} (carrier: {verdict.carrier}) ({format_ts(now)})",
                              {"issue": issue_number, "repo": repo}, "dispatch.check", now, now)
        return self._emit("duplicate", ORCHESTRATOR,
                          f"Dispatch packet prepared (notify-only) for {repo}#{issue_number}: "
                          f"{target} → {owner} ({format_ts(now)})",
                          {"issue": issue_number, "repo": repo}, "dispatch.check", now, now,
                          packet={"action": "dispatch", "target": target, "owner": owner,
                                  "for_issue": issue_number, "repo": repo})
