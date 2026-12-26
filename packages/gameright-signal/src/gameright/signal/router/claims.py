from __future__ import annotations
import re
from ..conventions import WAIT_LABELS, parse_claim
from ..envelope import Event, format_ts, make_event
from ..finish import check_finish, find_packets, generate_handover
from .vocabulary import ORCHESTRATOR


class RouterClaims:
    def _on_claim_taken(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("issue", 0))
        issue = self._live_issue(repo, number)
        claim = None
        if issue is not None:
            for text in [issue.body or "", *[c.body for c in issue.comments]]:
                claim = parse_claim(text) or claim
        key = (repo, number)
        if claim is None or not claim.complete:
            missing = claim.missing if claim is not None else ["claim record"]
            self._emit("claim.taken", "desk",
                       f"Claim on {repo}#{number} is incomplete — missing {', '.join(missing)} "
                       f"(claim seen {format_ts(event.occurred_at)} via {event.ingress}; §4.1)",
                       {"issue": number, "repo": repo}, event.type, event.occurred_at, now,
                       packet={"action": "post_comment", "repo": repo, "issue": number,
                               "body": f"This claim is incomplete (§4.1): missing {', '.join(missing)}. "
                                       "The stall timer arms from the declared expectation."})
            return
        deadline = claim.deadline
        self._claims[key] = {
            "claimant": claim.claimant, "claimed_at": event.occurred_at,
            "deadline": deadline, "expected": claim.expected,
        }
        # No store write stands here (GR #1729): the claim's
        # standing is the journal's derivation, effected by
        # the claim.taken event this handler emits below in
        # the append that carries it — the router's book
        # above is its stall machinery, not a ledger.
        self._emit("claim.taken", ORCHESTRATOR,
                   f"Claim taken on {repo}#{number} by {claim.claimant}: expected "
                   f"{claim.expected} by {claim.by_when} (armed {format_ts(now)})",
                   {"issue": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_worker_started(self, event: Event, now: float) -> None:
        self._emit("worker.started", ORCHESTRATOR,
                   f"Worker {event.worker} started on {event.refs.get('issue_ref', '')} "
                   f"({format_ts(event.occurred_at)}, {event.provenance} via {event.ingress})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_worker_finished(self, event: Event, now: float) -> None:
        issue_ref = str(event.refs.get("issue_ref", ""))
        match = re.match(r"(.+)#(\d+)$", issue_ref)
        if match and self.github is not None:
            repo, number = match.group(1), int(match.group(2))
            issue = self._live_issue(repo, number)
            if issue is not None:
                verdict = check_finish(issue)
                if not verdict.ok:
                    self._emit("proofless", ORCHESTRATOR,
                               f"Finish reported for {repo}#{number} by {event.worker} is refused: "
                               f"{'; '.join(verdict.missing)} — a finish without proof does not exist "
                               f"as a finish (§4.3, {format_ts(now)})",
                               {"issue": number, "repo": repo}, event.type, event.occurred_at, now)
                    return
                self._emit("worker.finished", ORCHESTRATOR,
                           f"Worker {event.worker} finished {repo}#{number} with its proof packet "
                           f"on the face (verified live {format_ts(now)})",
                           {"issue": number, "repo": repo}, event.type, event.occurred_at, now)
                self._fire_successor(repo, number, verdict.successor, event, now, trigger="on-finish")
                return
        self._emit("worker.finished", ORCHESTRATOR,
                   f"Worker {event.worker} finished {issue_ref} ({format_ts(event.occurred_at)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_worker_heartbeat_missed(self, event: Event, now: float) -> None:
        brief = ""
        if self.github is not None:
            brief = generate_handover(
                self.github, self.repos, journal_events=self._journal_events,
                gates=self.gates.gates() if self.gates is not None else [],
                sub_contact=event.sub_contact, worker=event.worker, now=now,
            )
        self._emit("worker.died", ORCHESTRATOR,
                   f"Worker {event.worker} heartbeat lost (last beat "
                   f"{format_ts(float(event.refs.get('last_heartbeat', event.occurred_at)))}); "
                   f"handover brief generated from the records ({format_ts(now)})",
                   {**event.refs, "handover_brief": brief}, event.type, event.occurred_at, now)

    def _on_claim_released(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("issue", 0))
        self._claims.pop((repo, number), None)
        self._stall_stage.pop((repo, number), None)
        # No store write stands here (GR #1729): the release's
        # standing is the journal's derivation, effected by
        # the claim.released event itself in its append —
        # this handler's book is the stall machinery's, not
        # a ledger, and it writes nothing beside the journal.
        self._emit("claim.taken", ORCHESTRATOR,
                   f"Claim on {repo}#{number} released — its stall timer is disarmed "
                   f"({format_ts(event.occurred_at)} via {event.ingress})",
                   {"issue": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_comment_created(self, event: Event, now: float) -> None:
        repo = event.repo
        number = int(event.refs.get("issue", 0) or 0)
        if number and self.github is not None:
            issue = self._live_issue(repo, number)
            if issue is not None:
                for text in [issue.body or "", *[c.body for c in issue.comments]]:
                    self.questions.observe(repo, number, text)

    def _on_principal_commented(self, event: Event, now: float) -> None:
        # §5 #19, settled by the plan (the desk's ruling, 2026-12-17):
        # the Author's comment is a first-class movement event of its
        # own type — the issue's face state is re-derived on arrival.
        repo = event.repo
        number = int(event.refs.get("issue", 0) or 0)
        if not number:
            return
        issue = self._live_issue(repo, number)
        face = ""
        if issue is not None:
            for text in [issue.body or "", *[c.body for c in issue.comments]]:
                self.questions.observe(repo, number, text)
            waits = [lbl for lbl in issue.labels if lbl in WAIT_LABELS]
            face = f" Face re-read live: state {issue.state}, waits on face: {', '.join(waits) or 'none'}."
        self._emit("author.comment", "desk",
                   f"The Author commented on {repo}#{number} ({format_ts(event.occurred_at)}).{face}",
                   {"issue": number, "repo": repo,
                    "comment_id": event.refs.get("comment_id", event.refs.get("comment"))},
                   event.type, event.occurred_at, now)

    def _on_issue_closed(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("issue", 0))
        issue = self._live_issue(repo, number)
        if issue is None:
            return
        verdict = check_finish(issue)
        if not verdict.ok:
            self._emit("proofless", ORCHESTRATOR,
                       f"{repo}#{number} closed with no proof on its face: "
                       f"{'; '.join(verdict.missing)} — the closure is unproven until the record "
                       f"carries it (§5 #14, flagged {format_ts(now)})",
                       {"issue": number, "repo": repo}, event.type, event.occurred_at, now)

    def _on_issue_labeled(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("issue", 0))
        added = event.refs.get("labels_added", [])
        if "blocked" in added:
            issue = self._live_issue(repo, number)
            if issue is not None:
                text = (issue.body or "") + "\n" + "\n".join(c.body for c in issue.comments)
                if not re.search(r"#\d+", text):
                    self._emit("stall", "desk",
                               f"{repo}#{number} is labeled blocked with no blocking issue "
                               f"referenced on its face (§4.0) — the wait is incomplete "
                               f"({format_ts(now)})",
                               {"issue": number, "repo": repo}, event.type, event.occurred_at, now)
