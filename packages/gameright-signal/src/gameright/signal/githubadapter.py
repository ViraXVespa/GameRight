"""The GitHub adapter (plan §3.1) — the adapter of record for
GR #952 Tranche 2, as ruled on that issue's face (2026-12-17).

Brings GitHub's movement — issues, PRs, CI, comments across
DepthDriver, WhatDwellsBelow, and GameRight — into the journal as
§3.6 envelope events. Two intake paths, deliberately redundant (§2):

- **Webhook-first.** Deliveries are the primary intake: the
  subscribed set explicitly includes ``issue_comment`` and
  pull-request review comments, not only issue and PR state changes.
- **Polling as reconciliation fallback only.** The poller derives
  movement by diffing board snapshots read through ``sources.py``'s
  ``GitHubSource`` protocol — for webhook deliveries that were
  missed, and for the transitions webhooks do not carry (a PR
  turning conflicted, a check rollup settling). It is the fallback
  that bounds a missed delivery's silence, never the mechanism.

Every event this adapter emits is ``observed`` provenance — both
paths are the observed path of §2 — and every ``source_key`` is a
function of the source record and the transition only, never of
the intake path, so the same movement arriving by webhook and by
poll derives the same ``dedupe_key`` and the router fires it once
(§3.6, §9 item 8). Keys are ISO-stamped: the stamp is the
transition's own time (an issue's close stamps its ``closed_at``,
an open its ``created_at``), rendered in GitHub's own timestamp
form on both paths.

A comment by the installation's principal is a first-class
movement event in its own right (§5 #19, settled on #952's face —
the plan settles it, it is not a ref on another event): the
principal's comments carry rulings, corrections, and flags, so a
comment from the principal emits ``principal.commented`` beside
the ordinary ``comment.created``, and the router re-derives the
issue's face state on arrival instead of waiting for a census.
The type names the role, never the person: the deployment
declares who its principal is (``AdapterConfig.principal_login``),
and the person rides in the event's refs as the comment's author.

Claims are read the way each board actually carries them (§4.0):
DepthDriver carries the ``claimed`` label, so its claims derive
from label transitions; GameRight and WhatDwellsBelow never
received the label, so their claims derive from the claim comments
themselves — a comment opening with ``/claim`` or ``/release``.
One derivation per board, so a claim that is both a label and a
comment still fires once. ``claim.released`` is derived on both
derivations — a released claim is movement, not an absence.

CI state comes from the PR's check rollup, read by the poller
through the record's ``checks`` word (``sources.py``'s vocabulary:
success / failure / pending / none). Transitions into failure fire
``ci.red``; into success, ``ci.green``. A conflicted PR carries
its checks state in its event, and a conflicted PR whose rollup
word is ``none`` — zero CI runs — carries ``refs["checks"] == 0``
with the fact named in its summary, so the signal names the
standing diagnosis: conflict, not a CI failure (§5 #6). Webhook
``check_run`` deliveries derive the settled red (GR #1479):
one run's conclusion is not a settlement, so a completed
run's delivery is judged against the head's whole check set
— read live where the deployment wires the read — through
the watcher's verdict core, and only a settled red emits,
as ``ci.red`` under the poll path's own key. Red-so-far
emits nothing on this path. A settled green emits the
addressed wake (GR #1538): ``ci.wake``, once per PR
standing on the head whose referenced issue carries a
standing claim — the holder resolved live through the
source's holder read where the source offers one, the
judgment in ``ciwake``; an unheld settled green emits
nothing, so the green's silence is by addressing, not
by absence.

Conformance notes (the ruling's execution, 2026-12-17): the poll
path consumes ``sources.py``'s records (``IssueRecord``,
``PRRecord``, ``CommentRecord``) through the ``GitHubSource``
protocol, so the fixture board drives the adapter exactly as the
live source does. ``PRRecord`` carries the rollup as a word, not a
count, so a checks count rides on an event only where the record
states it — the zero case above; other CI events carry the
rollup word as ``refs["checks_state"]``. The records carry no
html_url, so poll-path refs name the issue/PR number without a
URL; webhook refs keep the payload's. The module's live source
(``GhCliSource``) returns ``sources.py`` records and populates the
fields the derivations read — mergeable, the checks word, review
comments — which ``sources.py``'s own ``GhGitHubSource`` leaves
unset at this writing; the overlap is named on #952 for the desk
and the spine seat to settle, and this source retires into theirs
when it populates fully.

The adapter keeps no current-state store. Its poll state is
last-seen snapshots used for diffing only — intake scaffolding,
not a state copy (§1, settled item 2). If it were deleted
tomorrow the house loses nothing but the diff baseline; truth
stays on GitHub.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Protocol

from .conventions import parse_claim
from .convert import convert, table_boundary, table_webhook_payload
from .envelope import Event, make_event
from .sources import CommentRecord, GitHubSource, IssueRecord, PRRecord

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
#: "assignment" boards (issue #1460) carry their claims in
#: the issue's assignment field, with the holder's identity
#: in the journal's claim events — events the claim act
#: itself appends. This adapter derives nothing for such a
#: board: neither the comment derivation nor the label
#: derivation fires, so an observed claim is never
#: double-fired beside the act's own reported event.
CLAIM_VIA_ASSIGNMENT = "assignment"

#: Rollup conclusions that make a head red. Anything else completed
#: counts toward green; a head with runs still in flight is
#: pending, and a head with no runs at all is none.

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
    "ci.wake",
    "gate.changed",
    "comment.created",
    "principal.commented",
)


def parse_ts(value: str | None) -> float:
    """A GitHub ISO-8601 timestamp as epoch seconds (0.0 if absent)."""
    if not value:
        return 0.0
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def iso_ts(epoch: float) -> str:
    """An epoch timestamp in GitHub's ISO-8601 form — the stamp the
    source_keys carry. The poll path renders record timestamps
    through this so its keys are byte-identical to the webhook
    path's, which carries GitHub's own strings."""
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class AdapterConfig:
    """What the adapter watches. Repos are "owner/name" strings."""

    repos: tuple[str, ...] = ()
    #: The deployment's principal, by login: a comment from this
    #: author is a movement event of its own type (§5 #19). The
    #: deployment declares who its principal is; the shipped
    #: default declares nobody, and an undeclared principal emits
    #: no ``principal.commented`` events.
    principal_login: str = ""
    gate_labels: frozenset = GATE_LABELS
    #: repo -> CLAIM_VIA_LABEL | CLAIM_VIA_COMMENT |
    #: CLAIM_VIA_ASSIGNMENT; a repo absent from the map is read
    #: by comment, the §4.0 default for boards that never
    #: received the label. An assignment board derives no
    #: claim events here (see CLAIM_VIA_ASSIGNMENT).
    claim_boards: dict = field(default_factory=dict)

    def claim_via(self, repo: str) -> str:
        return self.claim_boards.get(repo, CLAIM_VIA_COMMENT)


class Sink(Protocol):
    """The single emit seam: the journal binds by passing its
    append; tests pass a list's append. An adapter never knows
    what holds the events it emits."""

    def __call__(self, event: Event) -> None: ...


# ----------------------------------------------------------------
# Comment derivation — one shape for both paths. The webhook path
# feeds it payload records; the poll path feeds it sources.py
# CommentRecords. The events are the face's either way.
# ----------------------------------------------------------------


def _comment_events(
    config: AdapterConfig,
    *,
    repo: str,
    comment_id: str,
    author: str,
    body: str,
    created_at: float,
    url: str,
    owner_number: int,
    on_pr: bool,
    observed_at: float,
    ingress: str,
    source_record: dict,
) -> list[Event]:
    """The events one comment carries: the comment itself, the
    principal's first-class event when the author is the
    deployment's declared principal (§5 #19), and a claim event
    when the comment is one and this board reads claims from
    comments (§4.0)."""
    events: list[Event] = []
    refs = {"comment": comment_id, "url": url}
    refs["pr" if on_pr else "issue"] = owner_number
    refs["author"] = author
    key = f"github:comment:{comment_id}"
    events.append(
        make_event(
            "comment.created",
            occurred_at=created_at,
            observed_at=observed_at,
            provenance="observed",
            source_key=key,
            source_record=source_record,
            ingress=ingress,
            repo=repo,
            refs=refs,
            summary=f"{repo}#{owner_number}: comment by {author}",
        )
    )
    if config.principal_login and author == config.principal_login:
        events.append(
            make_event(
                "principal.commented",
                occurred_at=created_at,
                observed_at=observed_at,
                provenance="observed",
                source_key=key,
                source_record=source_record,
                ingress=ingress,
                repo=repo,
                refs=refs,
                summary=f"{repo}#{owner_number}: principal commented",
            )
        )
    if config.claim_via(repo) == CLAIM_VIA_COMMENT:
        stripped = (body or "").lstrip()
        claimed = False
        for marker, event_type in (("/claim", "claim.taken"), ("/release", "claim.released")):
            if stripped.startswith(marker):
                events.append(
                    make_event(
                        event_type,
                        occurred_at=created_at,
                        observed_at=observed_at,
                        provenance="observed",
                        source_key=f"{key}:{event_type}",
                        source_record=source_record,
                        ingress=ingress,
                        repo=repo,
                        refs=refs,
                        summary=f"{repo}#{owner_number}: claim "
                        f"{'taken' if event_type == 'claim.taken' else 'released'} (comment)",
                    )
                )
                claimed = True
                break
        if not claimed and parse_claim(body or "") is not None:
            # The §4.1 claim record is the shipped convention (the
            # spine's conventions.py): on a comment board, a comment
            # carrying a claim record IS a claim — the /claim marker
            # is the board's shorthand, not the only form. Keyed as
            # the marker form keys it, so a comment that somehow
            # carries both derives the claim once. (The bridge the
            # spine's interim deriver carried; kept at this
            # module's landing and named on #952.)
            events.append(
                make_event(
                    "claim.taken",
                    occurred_at=created_at,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"{key}:claim.taken",
                    source_record=source_record,
                    ingress=ingress,
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{owner_number}: claim taken (claim record)",
                )
            )
    return events


# ----------------------------------------------------------------
# Webhook intake
# ----------------------------------------------------------------


@dataclass
class PollState:
    """Diffing scaffolding: per-repo last-seen snapshots, as
    record_dicts. Not a state store — it records what the poller
    last saw so it can name what changed, and nothing else."""

    baselined: bool = False
    issues: dict = field(default_factory=dict)  # repo -> {number: record_dict}
    prs: dict = field(default_factory=dict)  # repo -> {number: record_dict}

    def to_dict(self) -> dict:
        return {
            "baselined": self.baselined,
            "issues": self.issues,
            "prs": self.prs,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PollState":
        return cls(
            baselined=bool(data.get("baselined", False)),
            issues=data.get("issues", {}),
            prs=data.get("prs", {}),
        )


def _record_comment_events(
    config: AdapterConfig,
    repo: str,
    old: dict | None,
    new: dict,
    *,
    owner_number: int,
    on_pr: bool,
    observed_at: float,
) -> list[Event]:
    """Comment events for comments present in the new snapshot
    but not the old — the poll path's comment derivation, over
    CommentRecords carried inside the issue/PR record."""
    events: list[Event] = []
    old_ids = {c["id"] for c in (old or {}).get("comments", [])}
    for comment in new.get("comments", []):
        if comment["id"] in old_ids:
            continue
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment_id=str(comment["id"]),
                author=comment.get("author", ""),
                body=comment.get("body") or "",
                created_at=float(comment.get("created_at") or 0.0),
                url="",
                owner_number=owner_number,
                on_pr=on_pr,
                observed_at=observed_at,
                ingress="github-poll",
                source_record={"comment": comment},
            )
        )
    return events


def _issue_poll_events(
    config: AdapterConfig, repo: str, old: dict | None, new: dict, observed_at: float
) -> list[Event]:
    events: list[Event] = []
    n = new["number"]
    refs = {"issue": n}
    updated = iso_ts(new.get("updated_at") or 0.0)
    if old is None:
        if new["state"] == "open":
            created = iso_ts(new.get("created_at") or 0.0)
            events.append(
                make_event(
                    "issue.opened",
                    occurred_at=new.get("created_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:issue.opened@{created}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n} opened: {new.get('title', '')}",
                )
            )
        return events
    if old["state"] != new["state"]:
        if new["state"] == "closed":
            verb = "issue.closed"
            stamp = iso_ts(new.get("closed_at") or new.get("updated_at") or 0.0)
            occurred = new.get("closed_at") or new.get("updated_at") or 0.0
        else:
            verb = "issue.reopened"
            stamp = updated
            occurred = new.get("updated_at") or 0.0
        events.append(
            make_event(
                verb,
                occurred_at=occurred,
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:issue:{n}:{verb}@{stamp}",
                source_record={"issue": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} {verb.split('.')[1]}: {new.get('title', '')}",
            )
        )
    old_labels = set(old.get("labels", []))
    new_labels = set(new.get("labels", []))
    if config.claim_via(repo) == CLAIM_VIA_LABEL:
        if CLAIM_LABEL in new_labels - old_labels:
            events.append(
                make_event(
                    "claim.taken",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:claim.taken@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n}: claim taken",
                )
            )
        if CLAIM_LABEL in old_labels - new_labels:
            events.append(
                make_event(
                    "claim.released",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:claim.released@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs=refs,
                    summary=f"{repo}#{n}: claim released",
                )
            )
    for label in sorted((new_labels - old_labels) | (old_labels - new_labels)):
        if label in config.gate_labels:
            change = "added" if label in new_labels else "removed"
            events.append(
                make_event(
                    "gate.changed",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:gate:{label}:{change}@{updated}",
                    source_record={"issue": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={**refs, "label": label, "change": change},
                    summary=f"{repo}#{n}: gate label {label} {change}",
                )
            )
    events.extend(
        _record_comment_events(config, repo, old, new, owner_number=n, on_pr=False, observed_at=observed_at)
    )
    return events


def _pr_poll_events(
    config: AdapterConfig, repo: str, old: dict | None, new: dict, observed_at: float
) -> list[Event]:
    events: list[Event] = []
    n = new["number"]
    # The verdict's facts ride the refs, as on the webhook
    # path (github_webhook._pr_refs): the journal persists
    # the envelope, never the source record, so the serve's
    # pr-verdict composition (GR #1698) reads exactly these.
    # The flat record carries no mergeable_state word and no
    # draft hold — the definite flag stands in their place.
    refs = {
        "pr": n,
        "head_sha": new.get("head_sha", ""),
        "state": new.get("state", ""),
        "merged": bool(new.get("merged")),
        "merged_at": iso_ts(new["merged_at"]) if new.get("merged_at") else "",
        "merge_commit_sha": "",
        "draft": False,
    }
    if isinstance(new.get("mergeable"), bool):
        refs["mergeable"] = new["mergeable"]
    updated = iso_ts(new.get("updated_at") or 0.0)
    if old is None:
        if new["state"] == "open":
            created = iso_ts(new.get("created_at") or 0.0)
            events.append(
                make_event(
                    "pr.opened",
                    occurred_at=new.get("created_at") or 0.0,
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
    old_sha = old.get("head_sha", "")
    new_sha = new.get("head_sha", "")
    if not old.get("merged") and new.get("merged"):
        merged_at = new.get("merged_at") or new.get("updated_at") or 0.0
        events.append(
            make_event(
                "pr.merged",
                occurred_at=merged_at,
                observed_at=observed_at,
                provenance="observed",
                source_key=f"github:{repo}:pr:{n}:merged@{iso_ts(merged_at)}",
                source_record={"pull_request": new},
                ingress="github-poll",
                repo=repo,
                refs=refs,
                summary=f"{repo}#{n} PR merged: {new.get('title', '')}",
            )
        )
    elif old["state"] == "open" and new["state"] == "closed":
        events.append(
            make_event(
                "pr.closed",
                occurred_at=new.get("updated_at") or 0.0,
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
    elif new["state"] == "open" and old_sha != new_sha:
        events.append(
            make_event(
                "pr.updated",
                occurred_at=new.get("updated_at") or 0.0,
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
    if new["state"] == "open":
        was_mergeable = old.get("mergeable")
        is_mergeable = new.get("mergeable")
        if is_mergeable is False and was_mergeable is not False:
            checks_word = new.get("checks", "none")
            conflict_refs = {**refs, "checks_state": checks_word}
            if checks_word == "none":
                # Zero CI runs on the head: the count the record
                # states exactly (§5 #6).
                conflict_refs["checks"] = 0
                summary = f"{repo}#{n} PR conflicted with 0 CI runs — conflict, not a CI failure"
            else:
                summary = f"{repo}#{n} PR conflicted"
            events.append(
                make_event(
                    "pr.conflicted",
                    occurred_at=new.get("updated_at") or 0.0,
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
        elif was_mergeable is False and is_mergeable is not False and old_sha == new_sha:
            events.append(
                make_event(
                    "pr.updated",
                    occurred_at=new.get("updated_at") or 0.0,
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
        old_checks = old.get("checks", "none")
        new_checks = new.get("checks", "none")
        if new_checks != old_checks and new_checks in ("failure", "success"):
            word = "red" if new_checks == "failure" else "green"
            events.append(
                make_event(
                    f"ci.{word}",
                    occurred_at=new.get("updated_at") or 0.0,
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:pr:{n}:ci.{word}@{new_sha}",
                    source_record={"pull_request": new},
                    ingress="github-poll",
                    repo=repo,
                    refs={**refs, "checks_state": new_checks},
                    summary=f"{repo}#{n} CI {word} (rollup {new_checks} on {new_sha[:7]})",
                )
            )
    events.extend(
        _record_comment_events(config, repo, old, new, owner_number=n, on_pr=True, observed_at=observed_at)
    )
    return events


def poll_once(
    config: AdapterConfig,
    source: GitHubSource,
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
    )
    for repo in config.repos:
        issue_records = [issue.record_dict() for issue in source.issues(repo)]
        pr_records = [pr.record_dict() for pr in source.prs(repo)]
        if state.baselined:
            old_issues = state.issues.get(repo, {})
            for record in issue_records:
                events.extend(
                    convert("github.issue", config, repo, old_issues.get(str(record["number"])), record, observed_at)
                )
            old_prs = state.prs.get(repo, {})
            for record in pr_records:
                events.extend(
                    convert("github.pr", config, repo, old_prs.get(str(record["number"])), record, observed_at)
                )
        new_state.issues[repo] = {str(r["number"]): r for r in issue_records}
        new_state.prs[repo] = {str(r["number"]): r for r in pr_records}
    return events, new_state


# ----------------------------------------------------------------
# The adapter
# ----------------------------------------------------------------


class GitHubAdapter:
    """The §3.1 adapter: webhook deliveries in, poll passes on a
    cadence, envelope events out through the sink. ``poll`` takes
    an explicit reading time when the caller drives the clock
    (the scripted suite does); otherwise the adapter's own clock
    reads it."""

    def __init__(
        self,
        config: AdapterConfig,
        sink: Sink,
        source: GitHubSource | None = None,
        *,
        clock: Callable[[], float] = time.time,
        store=None,
    ) -> None:
        self.config = config
        self.sink = sink
        self.source = source
        self.clock = clock
        self.poll_state = PollState()
        # The typed store the boundary maintains (GR #1565):
        # where one stands bound, every record this adapter
        # reads and every payload it converts stands tabled,
        # so the store's typed form derives from the same
        # reads as the journal's movements.
        self.store = store

    def handle_webhook(self, event_name: str, payload: dict) -> list[Event]:
        # The settled-red derivation's live read (GR #1479):
        # the source's, where the source offers one — the live
        # source reads a head's check facts; the fixture board
        # does not, and its deliveries derive nothing.
        checks_reader = getattr(self.source, "checks_for", None)
        # The settled-green wake's holder read (GR #1538):
        # the same seam — the source's, where it offers one.
        holder_reader = getattr(self.source, "holder_for", None)
        events = convert(
            "github.webhook",
            self.config, event_name, payload,
            observed_at=self.clock(), checks_reader=checks_reader,
            holder_reader=holder_reader,
        )
        if self.store is not None:
            table_webhook_payload(self.store, event_name, payload)
        for event in events:
            self.sink(event)
        return events

    def poll(self, now: float | None = None) -> list[Event]:
        if self.source is None:
            raise RuntimeError("polling requires a GitHubSource")
        observed_at = self.clock() if now is None else now
        events, self.poll_state = poll_once(
            self.config, self.source, self.poll_state, observed_at=observed_at
        )
        if self.store is not None:
            for repo in self.config.repos:
                table_boundary(
                    self.store, repo=repo,
                    issue_records=self.poll_state.issues.get(repo, {}).values(),
                    pr_records=self.poll_state.prs.get(repo, {}).values(),
                    claim_via=self.config.claim_via(repo),
                )
        for event in events:
            self.sink(event)
        return events
