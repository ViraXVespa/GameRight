"""The router (plan §3.7): the brain of the signaling layer.

The router consumes the journal and turns movement into signals.
It dedupes (the same source event seen by both intake paths fires
once), orders (a merge that arrives before its PR-open still
resolves correctly, because every signal is **live-resolved**
against the source before it is acted on — a signal whose live
state has already superseded it is not emitted), runs the timers
(stall deadlines from claim declarations, green-PR ageing, flag
ageing, question deadlines, adapter watermarks), and prepares the
standing-order actuators' packets.

**Notify-only (§13 item 2, at its default):** the actuators here
prepare the exact dispatch packet and signal main with it. Nothing
in this module fires a dispatch, submits a queue job, or merges a
PR. Direct firing unlocks per-actuator only on test evidence, in a
later beat, by the Author's pace.

Every signal carries its provenance and time (§4.5): what happened,
the source it was resolved against, and when — state is never
asserted without its as-of.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .conventions import WAIT_LABELS, parse_claim
from .envelope import Event, format_ts, make_event
from .finish import check_finish, find_packets, generate_handover
from .journal import ReadResult
from .questions import QuestionManager

#: Catalogue numbers (§5) for the signals this router emits.
CATALOGUE = {
    "claim.taken": 1,
    "worker.started": 2,
    "worker.finished": 3,
    "worker.died": 4,
    "pr.opened": 5,
    "pr.red": 6,
    "pr.green": 7,
    "pr.merged": 8,
    "gpu.queued": 9,
    "gpu.started": 10,
    "gpu.finished": 11,
    "gate.changed": 12,
    "stall": 13,
    "proofless": 14,
    "question.deadline": 15,
    "flag": 16,
    "unhealthy": 17,
    "duplicate": 18,
    "author.comment": 19,
    "staffing.understaffed": 20,
    "triage.flagged": 21,
    "pr.wake": 22,
}

CRITICAL_KINDS = {"gpu.finished", "gate.changed", "flag", "worker.died", "proofless"}

#: The routing vocabulary's role receivers (the house-ism sweep's
#: cure, #951): the type names the role; the deployment names its
#: holder. ORCHESTRATOR — the deployment's coordinating seat.
#: PRINCIPAL — the person whose decision or attention an item
#: waits on (a gate's release, flag ageing's final escalation, a
#: reserved question's deadline). The flag receiver — the desk
#: that owns flag ingestion — is deployment-declared (the
#: Router's flag_receiver, from deployment.json), defaulting to
#: the role name.
ORCHESTRATOR = "orchestrator"
PRINCIPAL = "principal"
DEFAULT_FLAG_RECEIVER = "flag-desk"

FLAG_AGEING = (4 * 3600, 12 * 3600, 20 * 3600)
GREEN_PR_STALL = 15 * 60
GPU_UNSUBMITTED_STALL = 60
WATERMARK_STALE = 120


@dataclass
class Signal:
    kind: str
    receiver: str
    summary: str
    refs: dict = field(default_factory=dict)
    event_type: str = ""
    occurred_at: float = 0.0
    signaled_at: float = 0.0
    packet: dict | None = None

    @property
    def catalogue(self) -> int:
        return CATALOGUE.get(self.kind, 0)

    @property
    def critical(self) -> bool:
        return self.kind in CRITICAL_KINDS

    @property
    def latency(self) -> float:
        return self.signaled_at - self.occurred_at

    def to_dict(self) -> dict:
        return {
            "kind": self.kind, "catalogue": self.catalogue, "receiver": self.receiver,
            "summary": self.summary, "refs": self.refs, "event_type": self.event_type,
            "occurred_at": self.occurred_at, "signaled_at": self.signaled_at,
            "critical": self.critical, "packet": self.packet,
        }


class ListSink:
    """The prototype's signal inbox: an in-memory list, optionally
    mirrored to a JSONL file (the deployment's inbox of record)."""

    def __init__(self, path: str | Path | None = None):
        self.signals: list[Signal] = []
        self.path = Path(path) if path else None

    def emit(self, signal: Signal) -> None:
        self.signals.append(signal)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(signal.to_dict(), sort_keys=True) + "\n")


@dataclass
class DispatchVerdict:
    allowed: bool
    carrier: str = ""  # who/what already carries the work, when refused
    reason: str = ""
    kind: str = "duplicate"  # duplicate | gate — the refusal's catalogue family


def route_query(store, repo: str, number: int) -> dict:
    """Routing as a query (GR #1565): who holds this issue,
    and does a claim stand on it — answered from the typed
    store's claims table in one read. The board router's
    matching was a process standing between the store and
    delivery, re-deriving claim state from comment text as
    it went; in the re-derived form the match is this join
    over the claims table, and the router's own claim
    movements write through to the same table in the act
    (Router's store binding), so the query and the router
    read one derivation — the store's."""
    holders = store.holders(repo, number)
    return {"repo": repo, "number": number,
            "claimed": bool(holders), "holders": holders}


class Router:
    def __init__(
        self,
        journal,
        *,
        github=None,
        queue=None,
        gates=None,
        repos: list[str] | None = None,
        sink: ListSink | None = None,
        staging_provider=None,
        flag_receiver: str = DEFAULT_FLAG_RECEIVER,
        principal_logins: tuple[str, ...] = (),
        store=None,
    ):
        self.journal = journal
        self.github = github
        # The typed store (GR #1565): where one stands bound,
        # the router's claim movements write through to the
        # claims table in the act, so the matching state the
        # router keeps is the store's — and any reader's
        # routing question is a query over that table
        # (route_query below), not a second fold.
        self.store = store
        self.queue = queue
        self.gates = gates
        self.repos = repos or []
        self.sink = sink or ListSink()
        self.staging_provider = staging_provider or (lambda: [])
        self.flag_receiver = flag_receiver
        self.principal_logins = principal_logins
        self.questions = QuestionManager()
        self._cursor = 0
        self._seen: set[str] = set()
        self._claims: dict[tuple[str, int], dict] = {}
        self._issue_movement: dict[tuple[str, int], float] = {}
        self._green_since: dict[tuple[str, int], float] = {}
        self._green_signaled: set[tuple[str, int]] = set()
        self._flag_age_signaled: dict[str, set[float]] = {}
        self._watermarks: dict[str, float] = {}
        self._stale_signaled: set[str] = set()
        self._dead_signaled: set[int] = set()
        self._stall_stage: dict[tuple[str, int], int] = {}
        self._gpu_finish_at: float | None = None
        self._gpu_idle_signaled = False
        self._journal_events: list[tuple[int, Event]] = []

    # ------------------------------------------------------------
    # Intake and processing
    # ------------------------------------------------------------

    def note_adapter_poll(self, name: str, now: float) -> None:
        self._watermarks[name] = now
        self._stale_signaled.discard(name)

    def process_available(self, now: float) -> list[Signal]:
        """Handle every journal event past the cursor, in order."""
        before = len(self.sink.signals)
        read: ReadResult = self.journal.read(from_seq=self._cursor + 1)
        for seq, raw in read.dead_letters:
            if seq > self._cursor:
                self._cursor = seq
            if seq not in self._dead_signaled:
                self._dead_signaled.add(seq)
                self._emit("unhealthy", ORCHESTRATOR,
                           f"Journal row {seq} is unreadable and was dead-lettered: {raw} "
                           f"(as of {format_ts(now)})",
                           {}, "journal.dead_letter", now, now)
        for seq, event in read.events:
            self._cursor = seq
            self._journal_events.append((seq, event))
            if event.dedupe_key in self._seen:
                continue  # both intake paths saw it; it fires once
            self._seen.add(event.dedupe_key)
            self._handle(event, now)
        return self.sink.signals[before:]

    def _emit(self, kind, receiver, summary, refs, event_type, occurred_at, now, packet=None) -> Signal:
        signal = Signal(kind=kind, receiver=receiver, summary=summary, refs=refs,
                        event_type=event_type, occurred_at=occurred_at, signaled_at=now, packet=packet)
        self.sink.emit(signal)
        return signal

    # ------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------

    def _handle(self, event: Event, now: float) -> None:
        handler = getattr(self, f"_on_{event.type.replace('.', '_')}", None)
        if handler is not None:
            handler(event, now)
        if event.repo:
            raw_issue = event.refs.get("issue")
            # Two refs dialects share the key: GitHub events carry
            # the issue NUMBER; queue events carry the cross-repo
            # ref string ("DepthDriver#639"). Only the number keys
            # this board's movement map.
            if isinstance(raw_issue, int) or (isinstance(raw_issue, str) and raw_issue.isdigit()):
                key = (event.repo, int(raw_issue))
                self._issue_movement[key] = max(self._issue_movement.get(key, 0.0), event.occurred_at)

    def _live_issue(self, repo: str, number: int):
        return self.github.issue(repo, number) if self.github is not None else None

    def _live_pr(self, repo: str, number: int):
        return self.github.pr(repo, number) if self.github is not None else None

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
        if self.store is not None:
            # The claim references the issue. The row has to
            # stand first; the database rejects the reference
            # otherwise (GR #1657).
            if issue is not None:
                self.store.table_issue_row(issue.record_dict())
            self.store.set_claim(repo, number, claim.claimant,
                                 taken=True, at=event.occurred_at)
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

    def _on_claim_released(self, event: Event, now: float) -> None:
        repo, number = event.repo, int(event.refs.get("issue", 0))
        standing = self._claims.pop((repo, number), None)
        self._stall_stage.pop((repo, number), None)
        if self.store is not None:
            # The release ends the holder the record names;
            # where this router never saw the take (a claim
            # standing from before its watch), the store's
            # standing holders for the issue are the record —
            # release each, so the table and the board agree.
            agents = [standing["claimant"]] if standing else self.store.holders(repo, number)
            for agent in agents:
                self.store.set_claim(repo, number, agent,
                                     taken=False, at=event.occurred_at)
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

    # ------------------------------------------------------------
    # GPU queue movement (the adapter of record's vocabulary:
    # gpu.job_* and the two tenant conditions, queue_adapter.py)
    # ------------------------------------------------------------

    def _on_gpu_job_started(self, event: Event, now: float) -> None:
        self._gpu_idle_signaled = False
        self._emit("gpu.started", ORCHESTRATOR,
                   f"GPU tenant: job {event.refs.get('job_id')} started "
                   f"({event.refs.get('issue') or ''}, {format_ts(event.occurred_at)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_job_finished(self, event: Event, now: float) -> None:
        self._after_gpu_finish(event, now, failed=False)

    def _on_gpu_job_failed(self, event: Event, now: float) -> None:
        self._emit("gpu.finished", ORCHESTRATOR,
                   f"Queue job {event.refs.get('job_id')} FAILED — a queue defect, signaled at once "
                   f"({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)
        self._after_gpu_finish(event, now, failed=True)

    def _after_gpu_finish(self, event: Event, now: float, *, failed: bool) -> None:
        self._gpu_finish_at = event.occurred_at
        # The vacancy is signaled by this finish; a tenant-idle edge
        # for the same vacancy (same poll batch) must not signal it
        # a second time.
        self._gpu_idle_signaled = True
        # The successor, in order of authority: the feeder's own
        # staged-next, carried on the terminal event by the adapter
        # of record; then this deployment's desk-staged productive
        # work (staged for the channel, not yet in the feeder).
        staged_next = event.refs.get("staged_next")
        desk_staged = [j for j in self.staging_provider() if j.kind == "productive"]
        if staged_next:
            self._emit("gpu.finished", ORCHESTRATOR,
                       f"GPU job {event.refs.get('job_id')} {'failed' if failed else 'finished'}; "
                       f"next productive job staged in the feeder: {staged_next} — submission "
                       f"packet prepared (notify-only) ({format_ts(now)})",
                       {**event.refs, "next_job": staged_next}, event.type, event.occurred_at, now,
                       packet={"action": "submit_queue_job", "job": staged_next})
        elif desk_staged:
            nxt = desk_staged[0]
            self._emit("gpu.finished", ORCHESTRATOR,
                       f"GPU job {event.refs.get('job_id')} {'failed' if failed else 'finished'}; "
                       f"next productive job desk-staged: {nxt.id} ({nxt.issue_ref}) — submission "
                       f"packet prepared (notify-only) ({format_ts(now)})",
                       {**event.refs, "next_job": nxt.id}, event.type, event.occurred_at, now,
                       packet={"action": "submit_queue_job", "job": nxt.id, "issue_ref": nxt.issue_ref})
        else:
            owner = event.refs.get("staging_owner")
            naming = (f"staging owner: {owner}"
                      if owner else
                      "no staging owner stands named on the event")
            self._emit("gpu.finished", ORCHESTRATOR,
                       f"GPU job {event.refs.get('job_id')} {'failed' if failed else 'finished'} and NO "
                       f"productive successor is staged — the channel is about to idle; "
                       f"{naming} ({format_ts(now)})",
                       dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_job_repeating(self, event: Event, now: float) -> None:
        self._emit("gpu.finished", ORCHESTRATOR,
                   f"Queue job {event.refs.get('job_id')} is running again after a "
                   f"{event.refs.get('prior_result_status')} finish — the restart-loop wedge, "
                   f"a queue defect ({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_tenant_idle(self, event: Event, now: float) -> None:
        if self._gpu_idle_signaled:
            return  # this vacancy was already signaled by its finish
        self._gpu_idle_signaled = True
        staged = [j for j in self.staging_provider() if j.kind == "productive"]
        owner = event.refs.get("staging_owner")
        naming = (f" Productive work stands desk-staged ({staged[0].issue_ref}) — submit it."
                  if staged else
                  (f" No productive successor is staged; staging owner: {owner}."
                   if owner else
                   " No productive successor is staged."))
        self._emit("gpu.finished", ORCHESTRATOR,
                   f"GPU tenant idle: no job running, none pending, none staged.{naming} "
                   f"({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gpu_tenant_verification_only(self, event: Event, now: float) -> None:
        self._emit("gpu.queued", ORCHESTRATOR,
                   f"GPU tenant busy only with verification (job {event.refs.get('tenant_job')}) "
                   f"while productive work waits ({event.refs.get('waiting_issue') or event.refs.get('waiting_job')}) "
                   f"— the ordering problem, named while it stands ({format_ts(now)})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_gate_changed(self, event: Event, now: float) -> None:
        # Two carriers share this type: the registry adapter (a
        # gate's state changed: refs gate/from/to) and the GitHub
        # adapter (a gate label changed on an issue's face).
        if "to" in event.refs:
            to = event.refs.get("to")
            receivers = ORCHESTRATOR
            summary = (f"Gate {event.refs.get('gate')} {event.refs.get('from')} → {to} "
                       f"({format_ts(event.occurred_at)} via the registry)")
            if to == "released":
                receivers = PRINCIPAL
                summary += " — held work whose gate this was can move on its on-gate-release trigger."
            self._emit("gate.changed", receivers, summary, dict(event.refs), event.type, event.occurred_at, now)
            return
        self._emit("gate.changed", ORCHESTRATOR,
                   f"Gate label changed on {event.repo}#{event.refs.get('issue')}: "
                   f"{event.summary} ({format_ts(event.occurred_at)} via {event.ingress})",
                   dict(event.refs), event.type, event.occurred_at, now)

    def _on_flag_raised(self, event: Event, now: float) -> None:
        if event.refs.get("principal_flag"):
            self._flag_age_signaled.setdefault(str(event.refs.get("flag")), set())
            self._emit("flag", self.flag_receiver,
                       f"The Author's flag {event.refs.get('flag')} raised on "
                       f"{event.refs.get('subject')} ({format_ts(event.occurred_at)}) — ingestion starts now",
                       dict(event.refs), event.type, event.occurred_at, now)

    # ------------------------------------------------------------
    # The duplicate guard and gate check (§3.8)
    # ------------------------------------------------------------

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

    # ------------------------------------------------------------
    # Timers
    # ------------------------------------------------------------

    def tick(self, now: float) -> list[Signal]:
        before = len(self.sink.signals)
        # Claim stalls: measured against the claim's own declared
        # expectation, live-resolved before firing (§5 #13).
        for (repo, number), claim in list(self._claims.items()):
            deadline = claim.get("deadline")
            if deadline is None or now <= deadline:
                continue
            last_movement = self._issue_movement.get((repo, number), 0.0)
            if last_movement > deadline:
                continue  # it moved; the stall cannot survive its own check
            stage = self._stall_stage.get((repo, number), 0)
            window = max(deadline - claim["claimed_at"], 1.0)
            if stage == 0:
                self._stall_stage[(repo, number)] = 1
                self._emit("stall", "desk",
                           f"{repo}#{number} gone quiet past its declared expectation "
                           f"(\"{claim['expected']}\" by {format_ts(deadline)}); last movement "
                           f"{format_ts(last_movement)} — stall packet, not a riddle ({format_ts(now)})",
                           {"issue": number, "repo": repo}, "timer.stall", deadline, now)
            elif stage == 1 and now > deadline + window:
                self._stall_stage[(repo, number)] = 2
                self._emit("stall", ORCHESTRATOR,
                           f"{repo}#{number} still quiet at second expiry (declared expectation "
                           f"was {format_ts(deadline)}) ({format_ts(now)})",
                           {"issue": number, "repo": repo}, "timer.stall", deadline, now)
        # Green PRs unmerged past 15 minutes.
        for (repo, number), since in list(self._green_since.items()):
            pr = self._live_pr(repo, number)
            if pr is None or pr.state != "open":
                self._green_since.pop((repo, number), None)
                continue
            if now - since > GREEN_PR_STALL:
                self._green_since.pop((repo, number), None)
                self._emit("stall", "landing owner",
                           f"PR {repo}#{number} green + mergeable and unmerged for "
                           f"{int((now - since) // 60)} min ({format_ts(now)})",
                           {"pr": number, "repo": repo}, "timer.stall", since + GREEN_PR_STALL, now)
        # A staged GPU successor unsubmitted a minute after a finish.
        if self._gpu_finish_at is not None and now - self._gpu_finish_at > GPU_UNSUBMITTED_STALL:
            staged = [j for j in self.staging_provider() if j.kind == "productive"]
            running = False
            if self.queue is not None:
                running = any(j.state == "running" for j in self.queue.jobs())
            if staged and not running:
                finish_at = self._gpu_finish_at
                self._gpu_finish_at = None
                self._emit("stall", ORCHESTRATOR,
                           f"Staged GPU job {staged[0].id} ({staged[0].issue_ref}) unsubmitted "
                           f"{int(now - finish_at)}s after the channel freed ({format_ts(now)})",
                           {"job": staged[0].id}, "timer.stall", finish_at + GPU_UNSUBMITTED_STALL, now)
            else:
                self._gpu_finish_at = None
        # Flag ageing at 4h / 12h / 20h (§5 #16).
        if self.github is not None:
            pass  # flags are tracked from their events, below
        for flag_id, signaled in list(self._flag_age_signaled.items()):
            raised = next(
                (ev.occurred_at for _seq, ev in self._journal_events
                 if ev.type == "flag.raised" and str(ev.refs.get("flag")) == flag_id),
                None,
            )
            if raised is None:
                continue
            for threshold in FLAG_AGEING:
                if now - raised >= threshold and threshold not in signaled:
                    signaled.add(threshold)
                    receiver = PRINCIPAL if threshold >= FLAG_AGEING[-1] else ORCHESTRATOR
                    self._emit("flag", receiver,
                               f"The Author's flag {flag_id} is {int(threshold // 3600)}h old and "
                               f"unresolved (raised {format_ts(raised)}, read live {format_ts(now)})",
                               {"flag": flag_id}, "timer.flag_ageing", raised + threshold, now)
        # Question deadlines (§3.10).
        for outcome in self.questions.tick(now):
            question = outcome.question
            if outcome.kind == "default_applied":
                self.journal.append(make_event(
                    "question.default_applied", occurred_at=now, observed_at=now, provenance="derived",
                    source_key=f"questions:{question.repo}#{question.issue}:{question.packet.question}:applied:{now:.3f}",
                    source_record={"question": question.packet.question, "default": question.packet.default},
                    ingress="router", repo=question.repo,
                    refs={"issue": question.issue},
                    summary=f"Decision default applied on {question.repo}#{question.issue}: {question.packet.default}",
                ))
                self._emit("question.deadline", ORCHESTRATOR,
                           f"Decision packet on {question.repo}#{question.issue} reached its deadline; "
                           f"default applied and recorded: {question.packet.default} ({format_ts(now)})",
                           {"issue": question.issue, "repo": question.repo}, "timer.question", now, now,
                           packet={"action": "post_comment", "repo": question.repo,
                                   "issue": question.issue, "body": outcome.record_text})
            else:
                self._emit("question.deadline", PRINCIPAL,
                           f"Reserved decision packet on {question.repo}#{question.issue} is at its "
                           f"deadline — escalation only, nothing applied. Question: "
                           f"{question.packet.question} | Recommendation: {question.packet.recommendation} "
                           f"| Options: {question.packet.options} | Parked: {question.repo}#{question.issue} "
                           f"({format_ts(now)})",
                           {"issue": question.issue, "repo": question.repo}, "timer.question", now, now)
        # Adapter watermarks (§5 #17).
        for name, watermark in list(self._watermarks.items()):
            if now - watermark > WATERMARK_STALE and name not in self._stale_signaled:
                self._stale_signaled.add(name)
                self._emit("unhealthy", ORCHESTRATOR,
                           f"Adapter {name} watermark stale since {format_ts(watermark)} "
                           f"(>{WATERMARK_STALE}s, read {format_ts(now)}) — movement from that "
                           "source is not current",
                           {"adapter": name}, "timer.watermark", watermark + WATERMARK_STALE, now)
        return self.sink.signals[before:]
