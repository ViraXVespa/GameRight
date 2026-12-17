"""The adapters (plan §3.1–§3.5): intake from the systems of record.

Two paths, deliberately redundant (§2): **reported** movement,
emitted by the house machinery in the act itself, and **observed**
movement — GitHub webhooks first, polling as the reconciliation
fallback for missed deliveries and for sources with no push channel
(the queue, the runtime cross-check, the gates file, the flag
surface). Both paths derive the same ``source_key`` for the same
source movement, so the router fires it once whichever path saw it
first.

Every adapter is clock-explicit: ``poll(now)`` takes the reading
time, so the scripted suite drives time rather than waiting for it.
A poll adapter's first poll establishes its baseline silently —
movement is what changes after the baseline, which is what keeps a
fresh deployment from firing a signal for all of history.

**Adapter-of-record note (the desk's ruling on #952, 2026-12-17):**
the GitHub adapter of record is the Tranche 2 GitHub seat's
``githubadapter`` module, conformed to this face's denominated
vocabulary (``ci.red``/``ci.green``, ``vira.commented``,
``claim.released``, ISO-stamped keys) and PR'd against this branch.
The GitHub derivers below stand only until that PR lands — so the
publish endpoint is never without a webhook deriver — and retire in
the same act. The queue deriver below is likewise interim: the
Tranche 2 queue seat's module is the queue adapter of record when
it lands. The runtime, gates and flags derivers are the spine's.
"""

from __future__ import annotations

from .conventions import parse_claim
from .envelope import make_event
from .sources import (
    FixtureFlags,
    FixtureGates,
    FixtureGitHub,
    FixtureQueue,
    FixtureRuntime,
    FlagRecord,
    GateRecord,
    JobRecord,
    WorkerRecord,
)

AUTHOR_LOGINS = ("ViraXVespa",)


def _iso(ts: float) -> str:
    """ISO-8601 stamp for source keys — the face's denominated key
    scheme: a function of the source record and the transition only,
    never of the intake path."""
    from datetime import datetime, timezone

    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def _issue_key(repo: str, number: int, what: str, stamp: float) -> str:
    return f"github:{repo}:issue:{number}:{what}:{_iso(stamp)}"


def _pr_key(repo: str, number: int, what: str, stamp: float) -> str:
    return f"github:{repo}:pr:{number}:{what}:{_iso(stamp)}"


class GitHubPollAdapter:
    """Observed GitHub movement, derived by diffing board snapshots
    (§3.1's fallback). The webhook path below is the primary intake;
    this deriver exists so a missed delivery is a bounded silence,
    not a lost event."""

    name = "github-poll"

    def __init__(self, source, repos: list[str], author_logins: tuple[str, ...] = AUTHOR_LOGINS):
        self.source = source
        self.repos = repos
        self.author_logins = author_logins
        self._baseline = False
        self._issue_state: dict[tuple[str, int], tuple[str, tuple[str, ...], float]] = {}
        self._pr_state: dict[tuple[str, int], tuple[str, str, bool | None, bool]] = {}
        self._comments_seen: set[str] = set()
        self._claims_seen: set[tuple[str, int]] = set()

    def _snapshot(self):
        issues, prs = {}, {}
        for repo in self.repos:
            for issue in self.source.issues(repo):
                issues[(repo, issue.number)] = issue
            for pr in self.source.prs(repo):
                prs[(repo, pr.number)] = pr
        return issues, prs

    def poll(self, now: float) -> list:
        events = []
        issues, prs = self._snapshot()
        first = not self._baseline
        for (repo, number), issue in sorted(issues.items()):
            prev = self._issue_state.get((repo, number))
            if prev is None:
                if not first:
                    events.append(make_event(
                        "issue.opened", occurred_at=issue.created_at, observed_at=now,
                        provenance="observed",
                        source_key=_issue_key(repo, number, "opened", issue.created_at),
                        source_record=issue.record_dict(), ingress=self.name, repo=repo,
                        refs={"issue": number}, summary=f"Issue #{number} opened: {issue.title}",
                    ))
            else:
                prev_state, prev_labels, _ = prev
                if prev_state == "open" and issue.state == "closed":
                    events.append(make_event(
                        "issue.closed", occurred_at=issue.closed_at or issue.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_issue_key(repo, number, "closed", issue.closed_at or issue.updated_at),
                        source_record=issue.record_dict(), ingress=self.name, repo=repo,
                        refs={"issue": number}, summary=f"Issue #{number} closed",
                    ))
                if prev_state == "closed" and issue.state == "open":
                    events.append(make_event(
                        "issue.reopened", occurred_at=issue.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_issue_key(repo, number, "reopened", issue.updated_at),
                        source_record=issue.record_dict(), ingress=self.name, repo=repo,
                        refs={"issue": number}, summary=f"Issue #{number} reopened",
                    ))
                added = tuple(lbl for lbl in issue.labels if lbl not in prev_labels)
                removed = tuple(lbl for lbl in prev_labels if lbl not in issue.labels)
                for label in added:
                    events.append(make_event(
                        "gate.changed", occurred_at=issue.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_issue_key(repo, number, f"label+{label}", issue.updated_at),
                        source_record={"label": label, "change": "added"}, ingress=self.name, repo=repo,
                        refs={"issue": number, "label": label, "change": "added"},
                        summary=f"Issue #{number} label added: {label}",
                    ))
                for label in removed:
                    events.append(make_event(
                        "gate.changed", occurred_at=issue.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_issue_key(repo, number, f"label-{label}", issue.updated_at),
                        source_record={"label": label, "change": "removed"}, ingress=self.name, repo=repo,
                        refs={"issue": number, "label": label, "change": "removed"},
                        summary=f"Issue #{number} label removed: {label}",
                    ))
                if "claimed" in added:
                    events.append(self._claim_event(repo, number, issue, now))
                if "claimed" in removed:
                    self._claims_seen.discard((repo, number))
                    events.append(make_event(
                        "claim.released", occurred_at=issue.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_issue_key(repo, number, "released", issue.updated_at),
                        source_record={"labels": list(issue.labels)}, ingress=self.name, repo=repo,
                        refs={"issue": number}, summary=f"Issue #{number} claim released",
                    ))
            self._issue_state[(repo, number)] = (issue.state, issue.labels, issue.updated_at)
            for comment in issue.comments:
                self._comment_events(events, repo, number, comment, now, first, pr=False)
        for (repo, number), pr in sorted(prs.items()):
            prev = self._pr_state.get((repo, number))
            state_sig = (pr.state, pr.checks, pr.mergeable, pr.merged)
            if prev is None:
                if not first:
                    events.append(make_event(
                        "pr.opened", occurred_at=pr.created_at, observed_at=now,
                        provenance="observed",
                        source_key=_pr_key(repo, number, "opened", pr.created_at),
                        source_record=pr.record_dict(), ingress=self.name, repo=repo,
                        refs={"pr": number}, summary=f"PR #{number} opened: {pr.title}",
                    ))
            else:
                prev_state, prev_checks, prev_mergeable, prev_merged = prev
                if not prev_merged and pr.merged:
                    events.append(make_event(
                        "pr.merged", occurred_at=pr.merged_at or pr.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_pr_key(repo, number, "merged", pr.merged_at or pr.updated_at),
                        source_record=pr.record_dict(), ingress=self.name, repo=repo,
                        refs={"pr": number, "closing_refs": list(pr.closing_refs)},
                        summary=f"PR #{number} merged",
                    ))
                elif prev_state == "open" and pr.state == "closed":
                    events.append(make_event(
                        "pr.closed", occurred_at=pr.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_pr_key(repo, number, "closed", pr.updated_at),
                        source_record=pr.record_dict(), ingress=self.name, repo=repo,
                        refs={"pr": number}, summary=f"PR #{number} closed unmerged",
                    ))
                if prev_checks != pr.checks and pr.state == "open" and pr.checks in ("success", "failure"):
                    kind = "ci.green" if pr.checks == "success" else "ci.red"
                    events.append(make_event(
                        kind, occurred_at=pr.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_pr_key(repo, number, f"{kind}:{pr.head_sha}", pr.updated_at),
                        source_record={"checks_from": prev_checks, "checks_to": pr.checks, "head_sha": pr.head_sha},
                        ingress=self.name, repo=repo,
                        refs={"pr": number, "from": prev_checks, "to": pr.checks, "head_sha": pr.head_sha},
                        summary=f"PR #{number} CI {prev_checks} → {pr.checks}",
                    ))
                if prev_mergeable is not False and pr.mergeable is False and pr.state == "open":
                    events.append(make_event(
                        "pr.conflicted", occurred_at=pr.updated_at, observed_at=now,
                        provenance="observed",
                        source_key=_pr_key(repo, number, "conflicted", pr.updated_at),
                        source_record={"mergeable": False, "checks": pr.checks}, ingress=self.name, repo=repo,
                        refs={"pr": number, "checks": 0 if pr.checks == "none" else None},
                        summary=f"PR #{number} conflicted",
                    ))
            self._pr_state[(repo, number)] = state_sig
            for comment in pr.comments:
                self._comment_events(events, repo, number, comment, now, first, pr=True)
        self._baseline = True
        return events

    def _claim_event(self, repo: str, number: int, issue, now: float):
        self._claims_seen.add((repo, number))
        return make_event(
            "claim.taken", occurred_at=issue.updated_at, observed_at=now,
            provenance="observed",
            source_key=_issue_key(repo, number, "claimed", issue.updated_at),
            source_record={"labels": list(issue.labels)}, ingress=self.name, repo=repo,
            refs={"issue": number}, summary=f"Issue #{number} claimed",
        )

    def _comment_events(self, events: list, repo: str, number: int, comment, now: float, first: bool, *, pr: bool) -> None:
        if comment.id in self._comments_seen:
            return
        self._comments_seen.add(comment.id)
        if first:
            return
        kind = "pr" if pr else "issue"
        events.append(make_event(
            "comment.created", occurred_at=comment.created_at, observed_at=now,
            provenance="observed",
            source_key=f"github:{repo}:comment:{comment.id}",
            source_record=comment.record_dict(), ingress=self.name, repo=repo,
            refs={kind: number, "comment_id": comment.id, "author": comment.author},
            summary=f"Comment by {comment.author} on {kind} #{number}",
        ))
        if comment.author in self.author_logins:
            # §5 #19: the Author's comment is a first-class movement
            # event of its own type — never a ref on another event.
            events.append(make_event(
                "vira.commented", occurred_at=comment.created_at, observed_at=now,
                provenance="observed",
                source_key=f"github:{repo}:comment:{comment.id}:vira",
                source_record=comment.record_dict(), ingress=self.name, repo=repo,
                refs={kind: number, "comment_id": comment.id, "author": comment.author},
                summary=f"The Author commented on {kind} #{number}",
            ))
        if not pr and (repo, number) not in self._claims_seen:
            issue = self.source.issue(repo, number)
            if issue is not None and "claimed" not in issue.labels and parse_claim(comment.body) is not None:
                events.append(make_event(
                    "claim.taken", occurred_at=comment.created_at, observed_at=now,
                    provenance="observed",
                    source_key=f"github:{repo}:comment:{comment.id}:claim",
                    source_record=comment.record_dict(), ingress=self.name, repo=repo,
                    refs={"issue": number, "comment_id": comment.id},
                    summary=f"Issue #{number} claimed (claim record comment)",
                ))
                self._claims_seen.add((repo, number))


def events_from_webhook(event_name: str, payload: dict, now: float, author_logins: tuple[str, ...] = AUTHOR_LOGINS) -> list:
    """The primary GitHub intake (§3.1): a webhook delivery mapped to
    events with the same source identities the polling deriver
    produces, so a movement both paths see is one event to the
    router. The subscribed set includes ``issue_comment`` and
    pull-request review comments, not only state changes."""
    events = []
    repo = ((payload.get("repository") or {}).get("full_name")) or ""
    action = payload.get("action", "")
    ingress = "github-webhook"

    def stamp(value) -> float:
        from datetime import datetime

        if not value:
            return now
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()

    if event_name == "issues" and isinstance(payload.get("issue"), dict):
        issue = payload["issue"]
        number = int(issue["number"])
        mapping = {"opened": "issue.opened", "closed": "issue.closed", "reopened": "issue.reopened"}
        if action in mapping:
            occurred = stamp(issue.get("closed_at") if action == "closed" else issue.get("updated_at"))
            events.append(make_event(
                mapping[action], occurred_at=occurred, observed_at=now, provenance="observed",
                source_key=_issue_key(repo, number, action, occurred),
                source_record=issue, ingress=ingress, repo=repo,
                refs={"issue": number}, summary=f"Issue #{number} {action}",
            ))
        if action in ("labeled", "unlabeled"):
            label = (payload.get("label") or {}).get("name", "")
            change = "added" if action == "labeled" else "removed"
            occurred = stamp(issue.get("updated_at"))
            events.append(make_event(
                "gate.changed", occurred_at=occurred, observed_at=now, provenance="observed",
                source_key=_issue_key(repo, number, f"label{'+' if change == 'added' else '-'}{label}", occurred),
                source_record={"label": label, "change": change}, ingress=ingress, repo=repo,
                refs={"issue": number, "label": label, "change": change},
                summary=f"Issue #{number} label {change}: {label}",
            ))
            if label == "claimed" and change == "added":
                events.append(make_event(
                    "claim.taken", occurred_at=occurred, observed_at=now, provenance="observed",
                    source_key=_issue_key(repo, number, "claimed", occurred),
                    source_record={"labels": [label]}, ingress=ingress, repo=repo,
                    refs={"issue": number}, summary=f"Issue #{number} claimed",
                ))
            if label == "claimed" and change == "removed":
                events.append(make_event(
                    "claim.released", occurred_at=occurred, observed_at=now, provenance="observed",
                    source_key=_issue_key(repo, number, "released", occurred),
                    source_record={"labels": []}, ingress=ingress, repo=repo,
                    refs={"issue": number}, summary=f"Issue #{number} claim released",
                ))
    elif event_name in ("issue_comment", "pull_request_review_comment") and action == "created":
        comment = payload.get("comment") or {}
        issue = payload.get("issue") or {}
        pr_obj = payload.get("pull_request") or {}
        number = int(issue.get("number") or pr_obj.get("number") or 0)
        is_pr = "pull_request" in issue or event_name == "pull_request_review_comment"
        author = (comment.get("user") or {}).get("login", "")
        events.append(make_event(
            "comment.created", occurred_at=stamp(comment.get("created_at")), observed_at=now,
            provenance="observed",
            source_key=f"github:{repo}:comment:{comment.get('id')}",
            source_record=comment, ingress=ingress, repo=repo,
            refs={("pr" if is_pr else "issue"): number, "comment_id": str(comment.get("id")),
                  "author": author},
            summary=f"Comment by {author} on {'pr' if is_pr else 'issue'} #{number}",
        ))
        if author in author_logins:
            events.append(make_event(
                "vira.commented", occurred_at=stamp(comment.get("created_at")), observed_at=now,
                provenance="observed",
                source_key=f"github:{repo}:comment:{comment.get('id')}:vira",
                source_record=comment, ingress=ingress, repo=repo,
                refs={("pr" if is_pr else "issue"): number, "comment_id": str(comment.get("id")),
                      "author": author},
                summary=f"The Author commented on {'pr' if is_pr else 'issue'} #{number}",
            ))
        body = comment.get("body") or ""
        if not is_pr and parse_claim(body) is not None:
            events.append(make_event(
                "claim.taken", occurred_at=stamp(comment.get("created_at")), observed_at=now,
                provenance="observed",
                source_key=f"github:{repo}:comment:{comment.get('id')}:claim",
                source_record=comment, ingress=ingress, repo=repo,
                refs={"issue": number, "comment_id": str(comment.get("id"))},
                summary=f"Issue #{number} claimed (claim record comment)",
            ))
    elif event_name == "pull_request" and isinstance(payload.get("pull_request"), dict):
        pr = payload["pull_request"]
        number = int(pr["number"])
        if action == "opened":
            events.append(make_event(
                "pr.opened", occurred_at=stamp(pr.get("created_at")), observed_at=now,
                provenance="observed",
                source_key=_pr_key(repo, number, "opened", stamp(pr.get("created_at"))),
                source_record=pr, ingress=ingress, repo=repo,
                refs={"pr": number}, summary=f"PR #{number} opened",
            ))
        elif action == "closed":
            if pr.get("merged"):
                occurred = stamp(pr.get("merged_at"))
                events.append(make_event(
                    "pr.merged", occurred_at=occurred, observed_at=now, provenance="observed",
                    source_key=_pr_key(repo, number, "merged", occurred),
                    source_record=pr, ingress=ingress, repo=repo,
                    refs={"pr": number, "closing_refs": []}, summary=f"PR #{number} merged",
                ))
            else:
                occurred = stamp(pr.get("updated_at"))
                events.append(make_event(
                    "pr.closed", occurred_at=occurred, observed_at=now, provenance="observed",
                    source_key=_pr_key(repo, number, "closed", occurred),
                    source_record=pr, ingress=ingress, repo=repo,
                    refs={"pr": number}, summary=f"PR #{number} closed unmerged",
                ))
        elif action == "synchronize":
            occurred = stamp(pr.get("updated_at"))
            events.append(make_event(
                "pr.updated", occurred_at=occurred, observed_at=now, provenance="observed",
                source_key=_pr_key(repo, number, f"updated:{(pr.get('head') or {}).get('sha', '')}", occurred),
                source_record=pr, ingress=ingress, repo=repo,
                refs={"pr": number}, summary=f"PR #{number} updated",
            ))
    elif event_name == "check_run" and action == "completed":
        run = payload.get("check_run") or {}
        conclusion = run.get("conclusion") or ""
        if conclusion not in ("success", "failure", "cancelled"):
            return events
        kind = "ci.green" if conclusion == "success" else "ci.red"
        occurred = stamp(run.get("completed_at"))
        events.append(make_event(
            kind, occurred_at=occurred, observed_at=now, provenance="observed",
            source_key=f"github:{repo}:check_run:{run.get('id')}:{kind}",
            source_record=run, ingress=ingress, repo=repo,
            refs={"head_sha": run.get("head_sha", ""), "to": "success" if kind == "ci.green" else "failure"},
            summary=f"CI {kind.rsplit('.', 1)[-1]} on {str(run.get('head_sha', ''))[:8]}",
        ))
    return events


class QueueAdapter:
    """GPU queue movement (§3.2): job lifecycle from queue snapshots.
    Classification (productive vs verification) rides on the job
    record — the queue's own declaration, from its linked issue."""

    name = "queue"

    def __init__(self, source):
        self.source = source
        self._baseline = False
        self._states: dict[str, tuple[str, int]] = {}
        self._tenant_busy = False

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        running = False
        for job in self.source.jobs():
            prev = self._states.get(job.id)
            if job.state == "running":
                running = True
            if prev is None:
                if not first:
                    events.append(self._job_event("queue.job_queued", job, job.submitted_at, now))
                    if job.state in ("running", "finished", "failed"):
                        events.append(self._job_event(self._state_event_type(job.state), job, job.started_at or job.finished_at or now, now))
            else:
                prev_state, prev_restarts = prev
                if prev_state != job.state and job.state in ("running", "finished", "failed"):
                    stamp_at = job.started_at if job.state == "running" else job.finished_at
                    events.append(self._job_event(self._state_event_type(job.state), job, stamp_at or now, now))
                if job.restarts > prev_restarts and job.state == "running":
                    events.append(make_event(
                        "queue.job_repeating", occurred_at=now, observed_at=now, provenance="observed",
                        source_key=f"queue:{job.id}:repeating:{job.restarts}",
                        source_record=job.record_dict(), ingress=self.name,
                        refs={"job": job.id, "issue_ref": job.issue_ref, "restarts": job.restarts},
                        summary=f"Queue job {job.id} restarting (×{job.restarts}) — the wedge pattern",
                    ))
            self._states[job.id] = (job.state, job.restarts)
        if self._baseline and self._tenant_busy and not running:
            events.append(make_event(
                "queue.tenant_idle", occurred_at=now, observed_at=now, provenance="observed",
                source_key=f"queue:tenant_idle:{now:.3f}",
                source_record={"running": False}, ingress=self.name,
                refs={}, summary="GPU queue tenant idle",
            ))
        self._tenant_busy = running
        self._baseline = True
        return events

    def _job_event(self, type: str, job: JobRecord, occurred: float, now: float):
        return make_event(
            type, occurred_at=occurred, observed_at=now, provenance="observed",
            source_key=f"queue:{job.id}:{type.rsplit('_', 1)[-1]}:{occurred:.3f}",
            source_record=job.record_dict(), ingress=self.name,
            refs={"job": job.id, "issue_ref": job.issue_ref, "kind": job.kind},
            summary=f"Queue job {job.id} {type.rsplit('_', 1)[-1]} ({job.kind or 'unclassified'}{', ' + job.issue_ref if job.issue_ref else ''})",
        )

    @staticmethod
    def _state_event_type(state: str) -> str:
        # The denominated lifecycle vocabulary: a job that enters
        # `running` has *started* — queue.job_started is the type the
        # router and the face name; there is no queue.job_running.
        return {"running": "queue.job_started"}.get(state, f"queue.job_{state}")


class RuntimeAdapter:
    """Worker lifecycle (§3.3): reported emissions from the
    dispatch/finish wrappers, cross-checked by the observed poll
    over the runtime source."""

    name = "runtime"

    def __init__(self, source=None):
        self.source = source
        self._baseline = False
        self._states: dict[str, str] = {}
        self._missed: set[tuple[str, float]] = set()

    def report_started(self, worker: WorkerRecord, now: float):
        return make_event(
            "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="reported",
            source_key=f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref},
            summary=f"Worker {worker.worker_id} started ({worker.issue_ref})",
        )

    def report_finished(self, worker: WorkerRecord, now: float, proof_ref: str = ""):
        return make_event(
            "worker.finished", occurred_at=worker.finished_at or now, observed_at=now, provenance="reported",
            source_key=f"runtime:{worker.worker_id}:finished:{(worker.finished_at or now):.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": proof_ref},
            summary=f"Worker {worker.worker_id} finished",
        )

    def poll(self, now: float) -> list:
        events = []
        if self.source is None:
            return events
        first = not self._baseline
        for worker in self.source.workers():
            prev = self._states.get(worker.worker_id)
            if prev is None and not first:
                events.append(make_event(
                    "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="observed",
                    source_key=f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}",
                    source_record=worker.record_dict(), ingress=self.name,
                    sub_contact=worker.sub_contact, worker=worker.worker_id,
                    refs={"issue_ref": worker.issue_ref},
                    summary=f"Worker {worker.worker_id} started (observed)",
                ))
            if worker.state == "running" and now - worker.last_heartbeat > worker.heartbeat_interval:
                miss_key = (worker.worker_id, worker.last_heartbeat)
                if miss_key not in self._missed:
                    self._missed.add(miss_key)
                    events.append(make_event(
                        "worker.heartbeat_missed", occurred_at=worker.last_heartbeat + worker.heartbeat_interval,
                        observed_at=now, provenance="observed",
                        source_key=f"runtime:{worker.worker_id}:heartbeat_missed:{worker.last_heartbeat:.3f}",
                        source_record=worker.record_dict(), ingress=self.name,
                        sub_contact=worker.sub_contact, worker=worker.worker_id,
                        refs={"issue_ref": worker.issue_ref, "last_heartbeat": worker.last_heartbeat},
                        summary=f"Worker {worker.worker_id} heartbeat lost",
                    ))
            self._states[worker.worker_id] = worker.state
        self._baseline = True
        return events


class GatesAdapter:
    """Gate movement (§3.4): the registry file's state changes."""

    name = "gates"

    def __init__(self, source):
        self.source = source
        self._baseline = False
        self._states: dict[str, str] = {}
        self._changes: dict[str, int] = {}

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        for gate in self.source.gates():
            prev = self._states.get(gate.gate_id)
            if prev is not None and prev != gate.state and not first:
                self._changes[gate.gate_id] = self._changes.get(gate.gate_id, 0) + 1
                events.append(make_event(
                    "gate.changed", occurred_at=now, observed_at=now, provenance="observed",
                    source_key=f"gates:{gate.gate_id}:{gate.state}:{self._changes[gate.gate_id]}",
                    source_record=gate.record_dict(), ingress=self.name,
                    refs={"gate": gate.gate_id, "from": prev, "to": gate.state},
                    summary=f"Gate {gate.gate_id} {prev} → {gate.state}: {gate.title}",
                ))
            self._states[gate.gate_id] = gate.state
        self._baseline = True
        return events


class FlagsAdapter:
    """The Author's flags on the studio surface (§3.5): raised and
    cleared. Ageing is the router's timer work, from raised_at."""

    name = "flags"

    def __init__(self, source, author_persons: tuple[str, ...] = ("Vira",)):
        self.source = source
        self.author_persons = author_persons
        self._baseline = False
        self._seen: dict[str, bool] = {}

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        for flag in self.source.flags():
            prev_resolved = self._seen.get(flag.flag_id)
            if prev_resolved is None:
                if not first:
                    events.append(self._flag_event("flag.raised", flag, flag.raised_at, now))
            elif not prev_resolved and flag.resolved:
                events.append(self._flag_event("flag.cleared", flag, now, now))
            self._seen[flag.flag_id] = flag.resolved
        self._baseline = True
        return events

    def _flag_event(self, type: str, flag: FlagRecord, occurred: float, now: float):
        return make_event(
            type, occurred_at=occurred, observed_at=now, provenance="observed",
            source_key=f"flags:{flag.flag_id}:{type.rsplit('.', 1)[-1]}:{occurred:.3f}",
            source_record=flag.record_dict(), ingress=self.name,
            refs={"flag": flag.flag_id, "person": flag.person,
                  "author_flag": flag.person in self.author_persons, "subject": flag.subject},
            summary=f"Flag {flag.flag_id} {type.rsplit('.', 1)[-1]} by {flag.person} ({flag.subject})",
        )
