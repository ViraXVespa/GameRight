"""The GitHub adapter (plan §3.1).

Brings GitHub's movement — issues, PRs, CI, comments across
DepthDriver, WhatDwellsBelow, and GameRight — into the journal as
§3.6 envelope events. Two intake paths, deliberately redundant (§2):

- **Webhook-first.** Deliveries are the primary intake: the
  subscribed set explicitly includes ``issue_comment`` and
  pull-request review comments, not only issue and PR state changes.
- **Polling as reconciliation fallback only.** The poller derives
  movement from changes since its last watermark — for webhook
  deliveries that were missed, and for the transitions webhooks do
  not carry (a PR turning conflicted, a check rollup settling). It
  is the fallback that bounds a missed delivery's silence, never
  the mechanism.

Every event this adapter emits is ``observed`` provenance — both
paths are the observed path of §2 — and every ``source_key`` is a
function of the source record and the transition only, never of the
intake path, so the same movement arriving by webhook and by poll
derives the same ``dedupe_key`` and the router fires it once (§3.6,
§9 item 8).

A comment by Vira is a first-class movement event in its own right
(§5 #19): her comments carry rulings, corrections, and flags, so a
comment from her emits ``vira.commented`` beside the ordinary
``comment.created``, and the router re-derives the issue's face
state on arrival instead of waiting for a census to notice.

Claims are read the way each board actually carries them (§4.0):
DepthDriver carries the ``claimed`` label, so its claims derive
from label transitions; GameRight and WhatDwellsBelow never
received the label, so their claims derive from the claim comments
themselves — a comment opening with ``/claim`` or ``/release``.
One derivation per board, so a claim that is both a label and a
comment still fires once.

CI state comes from the PR's check rollup, the PR-watcher route's
own source (§3.1), read by the poller; webhook ``check_run``
deliveries are not aggregated here, because one run's conclusion
is not the rollup's state. A conflicted PR with zero CI runs
carries that fact in its event, so the signal names the standing
diagnosis — conflict, not a CI failure (§5 #6).

The adapter keeps no current-state store. Its poll state is
watermarks and last-seen snapshots used for diffing only — intake
scaffolding, not a state copy (§1, settled item 2). If it were
deleted tomorrow the house loses nothing but the diff baseline;
truth stays on GitHub.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Protocol

from .envelope import Event, make_event

#: The board's owner login: a comment from her is a movement event
#: of its own type (§5 #19).
VIRA_LOGIN = "ViraXVespa"

#: Labels whose change is a gate movement (§3.1: gate-label
#: changes). The §4.0 face-state vocabulary: a wait appearing or
#: discharging on an issue's face is what the gates adapter and the
#: router read as gate movement from this source.
GATE_LABELS = frozenset(
    {"blocked", "needs-design-decision", "awaiting-verdict", "waiting-external"}
)

CLAIM_LABEL = "claimed"

#: How each board carries its claims (§4.0's recorded adoption
#: gap): "label" boards derive claims from the ``claimed`` label's
#: transitions; "comment" boards derive them from claim comments.
CLAIM_VIA_LABEL = "label"
CLAIM_VIA_COMMENT = "comment"

#: Rollup conclusions that make a head red. Anything else completed
#: counts toward green; a head with runs still in flight is
#: pending, and a head with no runs at all is none.
RED_CONCLUSIONS = frozenset(
    {"FAILURE", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"}
)

EVENT_TYPES = (
    "issue.opened",
    "issue.closed",
    "issue.reopened",
    "claim.taken",
    "claim.released",
    "pr.opened",
    "pr.updated",
    "pr.closed",
    "pr.merged",
    "pr.conflicted",
    "ci.red",
    "ci.green",
    "gate.changed",
    "comment.created",
    "vira.commented",
)


def parse_ts(value: str | None) -> float:
    """A GitHub ISO-8601 timestamp as epoch seconds (0.0 if absent)."""
    if not value:
        return 0.0
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def checks_state(rollup: list[dict]) -> tuple[str, int]:
    """A PR head's CI state from its check rollup: (state, count).

    State is one of "red", "green", "pending", "none". The count
    is the number of runs on the head — the fact §5 #6 needs to
    name a zero-CI conflict as a conflict, not a CI failure.
    """
    count = len(rollup)
    if count == 0:
        return "none", 0
    if any((run.get("conclusion") or "") in RED_CONCLUSIONS for run in rollup):
        return "red", count
    if all((run.get("status") or "") == "COMPLETED" for run in rollup):
        return "green", count
    return "pending", count


@dataclass(frozen=True)
class AdapterConfig:
    """What the adapter watches. Repos are "owner/name" strings."""

    repos: tuple[str, ...] = ()
    vira_login: str = VIRA_LOGIN
    gate_labels: frozenset = GATE_LABELS
    #: repo -> CLAIM_VIA_LABEL | CLAIM_VIA_COMMENT; a repo absent
    #: from the map is read by comment, the §4.0 default for boards
    #: that never received the label.
    claim_boards: dict = field(default_factory=dict)

    def claim_via(self, repo: str) -> str:
        return self.claim_boards.get(repo, CLAIM_VIA_COMMENT)


class Sink(Protocol):
    """The single emit seam: the journal binds by passing its
    append; tests pass a list's append. An adapter never knows
    what holds the events it emits."""

    def __call__(self, event: Event) -> None: ...


# ----------------------------------------------------------------
# Webhook intake
# ----------------------------------------------------------------


def _labels(issue: dict) -> set[str]:
    return {label["name"] for label in issue.get("labels", [])}


def _issue_refs(issue: dict) -> dict:
    return {"issue": issue["number"], "url": issue.get("html_url", "")}


def _pr_refs(pr: dict) -> dict:
    return {"pr": pr["number"], "url": pr.get("html_url", "")}


def _comment_events(
    config: AdapterConfig,
    *,
    repo: str,
    comment: dict,
    owner_number: int,
    on_pr: bool,
    observed_at: float,
    ingress: str,
) -> list[Event]:
    """The events one comment record carries: the comment itself,
    Vira's first-class event when the author is her, and a claim
    event when the comment is one and this board reads claims from
    comments."""
    events: list[Event] = []
    refs = {"comment": comment["id"], "url": comment.get("html_url", "")}
    refs["pr" if on_pr else "issue"] = owner_number
    author = (comment.get("user") or {}).get("login", "")
    refs["author"] = author
    occurred = parse_ts(comment.get("created_at"))
    key = f"github:comment:{comment['id']}"
    body = (comment.get("body") or "").lstrip()
    events.append(
        make_event(
            "comment.created",
            occurred_at=occurred,
            observed_at=observed_at,
            provenance="observed",
            source_key=key,
            source_record={"comment": comment},
            ingress=ingress,
            repo=repo,
            refs=refs,
            summary=f"{repo}#{owner_number}: comment by {author}",
        )
    )
    if author == config.vira_login:
        events.append(
            make_event(
                "vira.commented",
                occurred_at=occurred,
                observed_at=observed_at,
                provenance="observed",
                source_key=key,
                source_record={"comment": comment},
                ingress=ingress,
                repo=repo,
                refs=refs,
                summary=f"{repo}#{owner_number}: Vira commented",
            )
        )
    if config.claim_via(repo) == CLAIM_VIA_COMMENT:
        for marker, event_type in (("/claim", "claim.taken"), ("/release", "claim.released")):
            if body.startswith(marker):
                events.append(
                    make_event(
                        event_type,
                        occurred_at=occurred,
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"{key}:{event_type}",
                        source_record={"comment": comment},
                        ingress=ingress,
                        repo=repo,
                        refs=refs,
                        summary=f"{repo}#{owner_number}: claim {'taken' if event_type == 'claim.taken' else 'released'} (comment)",
                    )
                )
                break
    return events


def events_from_webhook(
    config: AdapterConfig,
    event_name: str,
    payload: dict,
    *,
    observed_at: float,
) -> list[Event]:
    """Derive envelope events from one webhook delivery.

    ``event_name`` is the X-GitHub-Event value; ``payload`` the
    parsed JSON body. Deliveries outside the subscribed set derive
    nothing.
    """
    repo = (payload.get("repository") or {}).get("full_name", "")
    action = payload.get("action", "")
    ingress = "github-webhook"
    events: list[Event] = []

    if event_name == "issues":
        issue = payload["issue"]
        n = issue["number"]
        updated = issue.get("updated_at", "")
        verb = {"opened": "issue.opened", "closed": "issue.closed", "reopened": "issue.reopened"}.get(action)
        if verb:
            events.append(
                make_event(
                    verb,
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:{verb}@{updated}",
                    source_record={"issue": issue},
                    ingress=ingress,
                    repo=repo,
                    refs=_issue_refs(issue),
                    summary=f"{repo}#{n} {verb.split('.')[1]}: {issue.get('title', '')}",
                )
            )
        elif action in ("labeled", "unlabeled"):
            label = (payload.get("label") or {}).get("name", "")
            taken = action == "labeled"
            if label == CLAIM_LABEL and config.claim_via(repo) == CLAIM_VIA_LABEL:
                events.append(
                    make_event(
                        "claim.taken" if taken else "claim.released",
                        occurred_at=parse_ts(updated),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:issue:{n}:{'claim.taken' if taken else 'claim.released'}@{updated}",
                        source_record={"issue": issue},
                        ingress=ingress,
                        repo=repo,
                        refs=_issue_refs(issue),
                        summary=f"{repo}#{n}: claim {'taken' if taken else 'released'}",
                    )
                )
            elif label in config.gate_labels:
                events.append(
                    make_event(
                        "gate.changed",
                        occurred_at=parse_ts(updated),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:issue:{n}:gate:{label}:{'added' if taken else 'removed'}@{updated}",
                        source_record={"issue": issue},
                        ingress=ingress,
                        repo=repo,
                        refs={**_issue_refs(issue), "label": label, "change": "added" if taken else "removed"},
                        summary=f"{repo}#{n}: gate label {label} {'added' if taken else 'removed'}",
                    )
                )
    elif event_name == "issue_comment" and action == "created":
        issue = payload["issue"]
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment=payload["comment"],
                owner_number=issue["number"],
                on_pr="pull_request" in issue,
                observed_at=observed_at,
                ingress=ingress,
            )
        )
    elif event_name == "pull_request_review_comment" and action == "created":
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment=payload["comment"],
                owner_number=payload["pull_request"]["number"],
                on_pr=True,
                observed_at=observed_at,
                ingress=ingress,
            )
        )
    elif event_name == "pull_request":
        pr = payload["pull_request"]
        n = pr["number"]
        if action == "opened":
            created = pr.get("created_at", "")
            events.append(
                make_event(
                    "pr.opened",
                    occurred_at=parse_ts(created),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:opened@{created}",
                    source_record={"pull_request": pr},
                    ingress=ingress,
                    repo=repo,
                    refs=_pr_refs(pr),
                    summary=f"{repo}#{n} PR opened: {pr.get('title', '')}",
                )
            )
        elif action in ("synchronize", "reopened"):
            sha = (pr.get("head") or {}).get("sha", "")
            events.append(
                make_event(
                    "pr.updated",
                    occurred_at=parse_ts(pr.get("updated_at")),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:updated@{sha}",
                    source_record={"pull_request": pr},
                    ingress=ingress,
                    repo=repo,
                    refs=_pr_refs(pr),
                    summary=f"{repo}#{n} PR updated (head {sha[:7]})",
                )
            )
        elif action == "closed":
            if pr.get("merged"):
                merged_at = pr.get("merged_at", "")
                events.append(
                    make_event(
                        "pr.merged",
                        occurred_at=parse_ts(merged_at),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:pr:{n}:merged@{merged_at}",
                        source_record={"pull_request": pr},
                        ingress=ingress,
                        repo=repo,
                        refs=_pr_refs(pr),
                        summary=f"{repo}#{n} PR merged: {pr.get('title', '')}",
                    )
                )
            else:
                updated = pr.get("updated_at", "")
                events.append(
                    make_event(
                        "pr.closed",
                        occurred_at=parse_ts(updated),
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"github:{repo}:pr:{n}:closed@{updated}",
                        source_record={"pull_request": pr},
                        ingress=ingress,
                        repo=repo,
                        refs=_pr_refs(pr),
                        summary=f"{repo}#{n} PR closed unmerged: {pr.get('title', '')}",
                    )
                )
    return events


# ----------------------------------------------------------------
# Poll intake (reconciliation fallback)
# ----------------------------------------------------------------


class GhSource(Protocol):
    """The poller's read surface over GitHub, in the adapter's
    normalized record shapes. The production client maps `gh`
    output into these; tests hand them over as fixtures."""

    def issues(self, repo: str) -> list[dict]: ...

    def pull_requests(self, repo: str) -> list[dict]: ...

    def comments(self, repo: str, since_id: int) -> list[dict]: ...


@dataclass
class PollState:
    """Diffing scaffolding: per-repo last-seen snapshots and the
    comment watermark. Not a state store — it records what the
    poller last saw so it can name what changed, and nothing else.
    JSON-serializable throughout."""

    baselined: bool = False
    issues: dict = field(default_factory=dict)  # repo -> {number: record}
    prs: dict = field(default_factory=dict)  # repo -> {number: record}
    comment_watermark: dict = field(default_factory=dict)  # repo -> max comment id

    def to_dict(self) -> dict:
        return {
            "baselined": self.baselined,
            "issues": self.issues,
            "prs": self.prs,
            "comment_watermark": self.comment_watermark,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PollState":
        return cls(
            baselined=bool(data.get("baselined", False)),
            issues=data.get("issues", {}),
            prs=data.get("prs", {}),
            comment_watermark=data.get("comment_watermark", {}),
        )


def _issue_poll_events(
    config: AdapterConfig, repo: str, old: dict | None, new: dict, observed_at: float
) -> list[Event]:
    events: list[Event] = []
    n = new["number"]
    updated = new.get("updatedAt", "")
    if old is None:
        if new["state"] == "OPEN":
            created = new.get("createdAt", "")
            events.append(
                make_event(
                    "issue.opened",
                    occurred_at=parse_ts(created),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:issue.opened@{created}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={"issue": n, "url": new.get("url", "")},
                    summary=f"{repo}#{n} opened: {new.get('title', '')}",
                )
            )
        return events
    if old["state"] != new["state"]:
        verb = "issue.closed" if new["state"] == "CLOSED" else "issue.reopened"
        events.append(
            make_event(
                verb,
                occurred_at=parse_ts(updated),
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:issue:{n}:{verb}@{updated}",
                source_record={"issue": new},
                ingress="github-poll",
                repo=repo,
                refs={"issue": n, "url": new.get("url", "")},
                summary=f"{repo}#{n} {verb.split('.')[1]}: {new.get('title', '')}",
            )
        )
    old_labels = {label["name"] for label in old.get("labels", [])}
    new_labels = {label["name"] for label in new.get("labels", [])}
    if config.claim_via(repo) == CLAIM_VIA_LABEL:
        if CLAIM_LABEL in new_labels - old_labels:
            events.append(
                make_event(
                    "claim.taken",
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:claim.taken@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={"issue": n, "url": new.get("url", "")},
                    summary=f"{repo}#{n}: claim taken",
                )
            )
        if CLAIM_LABEL in old_labels - new_labels:
            events.append(
                make_event(
                    "claim.released",
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:claim.released@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={"issue": n, "url": new.get("url", "")},
                    summary=f"{repo}#{n}: claim released",
                )
            )
    for label in sorted((new_labels - old_labels) | (old_labels - new_labels)):
        if label in config.gate_labels:
            change = "added" if label in new_labels else "removed"
            events.append(
                make_event(
                    "gate.changed",
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:gate:{label}:{change}@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={"issue": n, "url": new.get("url", ""), "label": label, "change": change},
                    summary=f"{repo}#{n}: gate label {label} {change}",
                )
            )
    return events


def _pr_poll_events(
    config: AdapterConfig, repo: str, old: dict | None, new: dict, observed_at: float
) -> list[Event]:
    events: list[Event] = []
    n = new["number"]
    updated = new.get("updatedAt", "")
    refs = {"pr": n, "url": new.get("url", "")}
    new_state, new_checks = checks_state(new.get("statusCheckRollup", []))
    if old is None:
        if new["state"] == "OPEN":
            created = new.get("createdAt", "")
            events.append(
                make_event(
                    "pr.opened",
                    occurred_at=parse_ts(created),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:opened@{created}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n} PR opened: {new.get('title', '')}",
                )
            )
        return events
    old_state, _ = checks_state(old.get("statusCheckRollup", []))
    old_sha = old.get("headRefOid", "")
    new_sha = new.get("headRefOid", "")
    if old["state"] == "OPEN" and new["state"] == "MERGED":
        merged_at = new.get("mergedAt", "")
        events.append(
            make_event(
                "pr.merged",
                occurred_at=parse_ts(merged_at),
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:merged@{merged_at}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR merged: {new.get('title', '')}",
            )
        )
    elif old["state"] == "OPEN" and new["state"] == "CLOSED":
        events.append(
            make_event(
                "pr.closed",
                occurred_at=parse_ts(updated),
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:closed@{updated}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR closed unmerged: {new.get('title', '')}",
            )
        )
    elif new["state"] == "OPEN" and old_sha != new_sha:
        events.append(
            make_event(
                "pr.updated",
                occurred_at=parse_ts(updated),
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:updated@{new_sha}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR updated (head {new_sha[:7]})",
            )
        )
    if new["state"] == "OPEN":
        was_dirty = old.get("mergeStateStatus") == "DIRTY"
        is_dirty = new.get("mergeStateStatus") == "DIRTY"
        if is_dirty and not was_dirty:
            conflict_refs = {**refs, "checks": new_checks}
            if new_checks == 0:
                summary = f"{repo}#{n} PR conflicted with 0 CI runs — conflict, not a CI failure"
            else:
                summary = f"{repo}#{n} PR conflicted"
            events.append(
                make_event(
                    "pr.conflicted",
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:conflicted@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=conflict_refs,
                    summary=summary,
                )
            )
        elif was_dirty and not is_dirty and old_sha == new_sha:
            events.append(
                make_event(
                    "pr.updated",
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:updated@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n} PR conflict cleared",
                )
            )
        if new_state in ("red", "green") and new_state != old_state:
            events.append(
                make_event(
                    f"ci.{new_state}",
                    occurred_at=parse_ts(updated),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:ci.{new_state}@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={**refs, "checks": new_checks},
                    summary=f"{repo}#{n} CI {new_state} ({new_checks} checks on {new_sha[:7]})",
                )
            )
    return events


def poll_once(
    config: AdapterConfig,
    source: GhSource,
    state: PollState,
    *,
    observed_at: float,
) -> tuple[list[Event], PollState]:
    """One reconciliation pass: derive the movement since the
    state's snapshots and return the events plus the advanced
    state. The first pass against an empty state establishes the
    baseline and emits nothing — movement is what changes after
    the adapter starts watching, not the board's whole history."""
    events: list[Event] = []
    new_state = PollState(
        baselined=True,
        issues={repo: dict(records) for repo, records in state.issues.items()},
        prs={repo: dict(records) for repo, records in state.prs.items()},
        comment_watermark=dict(state.comment_watermark),
    )
    for repo in config.repos:
        issue_records = source.issues(repo)
        pr_records = source.pull_requests(repo)
        if state.baselined:
            old_issues = state.issues.get(repo, {})
            for record in issue_records:
                events.extend(
                    _issue_poll_events(
                        config, repo, old_issues.get(str(record["number"])), record, observed_at
                    )
                )
            old_prs = state.prs.get(repo, {})
            for record in pr_records:
                events.extend(
                    _pr_poll_events(config, repo, old_prs.get(str(record["number"])), record, observed_at)
                )
            since = state.comment_watermark.get(repo, 0)
            for comment in source.comments(repo, since):
                events.extend(
                    _comment_events(
                        config,
                        repo=repo,
                        comment=comment["record"],
                        owner_number=comment["owner_number"],
                        on_pr=comment["on_pr"],
                        observed_at=observed_at,
                        ingress="github-poll",
                    )
                )
                new_state.comment_watermark[repo] = max(
                    new_state.comment_watermark.get(repo, 0), comment["record"]["id"]
                )
        new_state.issues[repo] = {str(r["number"]): r for r in issue_records}
        new_state.prs[repo] = {str(r["number"]): r for r in pr_records}
    return events, new_state


# ----------------------------------------------------------------
# The adapter
# ----------------------------------------------------------------


class GitHubAdapter:
    """The §3.1 adapter: webhook deliveries in, poll passes on a
    cadence, envelope events out through the sink."""

    def __init__(
        self,
        config: AdapterConfig,
        sink: Sink,
        source: GhSource | None = None,
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.config = config
        self.sink = sink
        self.source = source
        self.clock = clock
        self.poll_state = PollState()

    def handle_webhook(self, event_name: str, payload: dict) -> list[Event]:
        events = events_from_webhook(self.config, event_name, payload, observed_at=self.clock())
        for event in events:
            self.sink(event)
        return events

    def poll(self) -> list[Event]:
        if self.source is None:
            raise RuntimeError("polling requires a GhSource")
        events, self.poll_state = poll_once(
            self.config, self.source, self.poll_state, observed_at=self.clock()
        )
        for event in events:
            self.sink(event)
        return events


# ----------------------------------------------------------------
# Production source: GitHub read through `gh`
# ----------------------------------------------------------------


def _gh_json(runner: Callable[..., str], args: list[str]) -> object:
    return json.loads(runner(["gh", *args]))


def _subprocess_runner(argv: list[str]) -> str:
    return subprocess.run(argv, capture_output=True, text=True, check=True).stdout


class GhCliSource:
    """GhSource over the `gh` CLI (§3.1: GitHub read via gh —
    issues with labels, assignees, state, timestamps; PRs with
    mergeable state and the check rollup, the PR-watcher route's
    own source for CI). The runner is injectable so the mapping is
    testable without a network."""

    def __init__(self, runner: Callable[[list[str]], str] = _subprocess_runner) -> None:
        self.runner = runner

    def issues(self, repo: str) -> list[dict]:
        rows = _gh_json(
            self.runner,
            [
                "issue", "list", "--repo", repo, "--state", "all", "--limit", "500",
                "--json", "number,title,state,labels,assignees,createdAt,updatedAt,url",
            ],
        )
        return rows  # gh's field names are the normalized shape

    def pull_requests(self, repo: str) -> list[dict]:
        rows = _gh_json(
            self.runner,
            [
                "pr", "list", "--repo", repo, "--state", "all", "--limit", "500",
                "--json",
                "number,title,state,labels,createdAt,updatedAt,url,mergedAt,"
                "headRefOid,mergeable,mergeStateStatus,statusCheckRollup",
            ],
        )
        return rows

    def comments(self, repo: str, since_id: int) -> list[dict]:
        found: list[dict] = []
        for endpoint, on_pr in (
            (f"repos/{repo}/issues/comments", None),
            (f"repos/{repo}/pulls/comments", True),
        ):
            rows = _gh_json(self.runner, ["api", endpoint, "--paginate"])
            for row in rows:
                if row["id"] <= since_id:
                    continue
                owner_url = row.get("issue_url") or row.get("pull_request_url") or ""
                try:
                    owner_number = int(owner_url.rstrip("/").rsplit("/", 1)[-1])
                except ValueError:
                    continue
                found.append(
                    {
                        "record": row,
                        "owner_number": owner_number,
                        "on_pr": bool(on_pr) if on_pr is not None else "pull_request" in owner_url,
                    }
                )
        found.sort(key=lambda item: item["record"]["id"])
        return found
