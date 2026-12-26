from __future__ import annotations
import re
from ..envelope import Event, format_ts, make_event
from ..finish import check_finish, find_packets, generate_handover
from .vocabulary import ORCHESTRATOR


class RouterPulls:
    def _on_pr_opened(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("pr", 0))
        pr = self._live_pr(repo, number)
        if pr is not None and pr.state != "open":
            return  # already superseded live (e.g. merged before its open was handled)
        self._emit("pr.opened", ORCHESTRATOR,
                   f"PR {repo}#{number} opened ({format_ts(event.occurred_at)} via {event.ingress})",
                   {"pr": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_ci_red(self, event: Event, now: float) -> None:
        # The face's stated form: CI transitions are two event
        # types, ci.red and ci.green — never one ci.transition.
        repo = event.repo
        number = int(event.refs.get("pr", 0) or 0)
        if number:
            self._emit("pr.red", "desk",
                       f"PR {repo}#{number} CI red on {str(event.refs.get('head_sha', ''))[:8]} — "
                       f"cure loop starts now ({format_ts(now)})",
                       {"pr": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_ci_green(self, event: Event, now: float) -> None:
        repo = event.repo
        number = int(event.refs.get("pr", 0) or 0)
        if not number:
            return
        pr = self._live_pr(repo, number)
        if pr is not None and pr.state == "open" and pr.mergeable:
            self._green_since.setdefault((repo, number), event.occurred_at)
            if (repo, number) not in self._green_signaled:
                self._green_signaled.add((repo, number))
                self._emit("pr.green", "landing owner",
                           f"PR {repo}#{number} green + mergeable — the merge slot is armed "
                           f"({format_ts(now)})",
                           {"pr": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_ci_wake(self, event: Event, now: float) -> None:
        # The settled-green wake (GR #1538): the derivation
        # addressed the event to the PR's holding seat and
        # no one else — the address is the event's whole
        # content — and the router delivers it to that
        # holder. A wake carrying no holder is not
        # delivered: the derivation gates on the address,
        # and this handler never widens it into a broadcast.
        repo = event.repo
        number = int(event.refs.get("pr", 0) or 0)
        holder = str(event.refs.get("holder", "") or "")
        if not number or not holder:
            return
        self._emit("pr.wake", holder,
                   f"PR {repo}#{number} settled green on "
                   f"{str(event.refs.get('head_sha', ''))[:8]} — "
                   f"{holder}'s wait is over ({format_ts(now)})",
                   {"pr": number, "repo": repo,
                    "issue": int(event.refs.get("issue", 0) or 0)},
                   event.type, event.occurred_at, now)

    def _on_pr_conflicted(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("pr", 0))
        naming = ""
        checks = event.refs.get("checks")
        if checks is None and self.github is not None:
            pr = self._live_pr(repo, number)
            checks = 0 if (pr is not None and pr.checks == "none") else None
        if checks == 0:
            # §5 #6: a conflicted PR with zero CI runs is named for
            # what it is — the conflict, not a CI failure. The event
            # carries the count (the face's stated form).
            naming = " Zero CI runs on this PR — the standing diagnosis is the conflict itself, not a CI failure."
        self._emit("pr.red", "desk",
                   f"PR {repo}#{number} conflicted.{naming} ({format_ts(now)})",
                   {"pr": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_pr_merged(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("pr", 0))
        self._green_since.pop((repo, number), None)
        self._emit("pr.merged", ORCHESTRATOR,
                   f"PR {repo}#{number} merged ({format_ts(event.occurred_at)}, observed via {event.ingress})",
                   {"pr": number, "repo": repo}, event.type, event.occurred_at, now)
        closing = list(event.refs.get("closing_refs") or [])
        if not closing and self.github is not None:
            # Neither intake path's payload carries closing refs; the
            # live PR record does (§3.7: live resolution before
            # acting). Read them there before judging the landing.
            pr = self._live_pr(repo, number)
            if pr is not None:
                closing = list(pr.closing_refs)
        for issue_number in closing:
            issue = self._live_issue(repo, int(issue_number))
            if issue is None:
                continue
            verdict = check_finish(issue)
            if verdict.successor is not None:
                self._fire_successor(repo, int(issue_number), verdict.successor, event, now, trigger="on-merge")
            else:
                self._emit("proofless", "desk",
                           f"{repo}#{issue_number} landed via PR #{number} with no successor "
                           f"declaration on its face (§4.2) — the landing dispatches nothing "
                           f"until one is declared ({format_ts(now)})",
                           {"issue": int(issue_number), "repo": repo}, event.type, event.occurred_at, now)

    def _fire_successor(self, repo: str, number: int, successor, event: Event, now: float, *, trigger: str) -> None:
        if successor is None or successor.terminal:
            return
        if successor.trigger and successor.trigger != trigger:
            return  # the declaration names its moment; this is not it
        # The duplicate guard (§3.8) guards the successor's own work.
        # The completed issue's claim still stands on its face at
        # landing — as it should; it is not the successor's carrier,
        # and guarding it would refuse every chained landing. When
        # the declaration names its target issue, that issue is what
        # the guard reads; an unnamed target is prose for the
        # receiving desk, whose own dispatch runs the guard then.
        target_match = re.search(r"#(\d+)", successor.target or "")
        if target_match:
            target_number = int(target_match.group(1))
            verdict = self.check_dispatch(repo, target_number)
            if not verdict.allowed:
                self._emit("gate.changed" if verdict.kind == "gate" else "duplicate", ORCHESTRATOR,
                           f"Successor dispatch for {repo}#{target_number} (declared on "
                           f"{repo}#{number}) refused: {verdict.reason} "
                           f"(carrier: {verdict.carrier}) ({format_ts(now)})",
                           {"issue": target_number, "repo": repo}, event.type, event.occurred_at, now)
                return
        self._emit("pr.merged", ORCHESTRATOR,
                   f"Successor for {repo}#{number} prepared (notify-only): {successor.target} "
                   f"→ {successor.owner} on {successor.trigger} ({format_ts(now)})",
                   {"issue": number, "repo": repo}, event.type, event.occurred_at, now,
                   packet={"action": "dispatch", "target": successor.target,
                           "owner": successor.owner, "trigger": successor.trigger,
                           "for_issue": number, "repo": repo})
