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

A comment by Vira is a first-class movement event in its own right
(§5 #19, settled on #952's face — the plan settles it, it is not a
ref on another event): her comments carry rulings, corrections,
and flags, so a comment from her emits ``vira.commented`` beside
the ordinary ``comment.created``, and the router re-derives the
issue's face state on arrival instead of waiting for a census.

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
``check_run`` deliveries are not aggregated here, because one
run's conclusion is not the rollup's state.

Conformance notes (the ruling's execution, 2026-12-17): the poll
path consumes ``sources.py``'s records (``IssueRecord``,
``PRRecord``, ``CommentRecord``) through the ``GitHubSource``
protocol, so the fixture board drives the adapter exactly as the
live source does. ``PRRecord`` carries the rollup as a word, not a
count, so a checks count rides on an event only where the record
denominates it — the zero case above; other CI events carry the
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
from .envelope import Event, make_event
from .sources import CommentRecord, GitHubSource, IssueRecord, PRRecord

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


def iso_ts(epoch: float) -> str:
    """An epoch timestamp in GitHub's ISO-8601 form — the stamp the
    source_keys carry. The poll path renders record timestamps
    through this so its keys are byte-identical to the webhook
    path's, which carries GitHub's own strings."""
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def checks_state(rollup: list[dict]) -> tuple[str, int]:
    """A PR head's CI state from its check rollup, in
    ``sources.py``'s rollup vocabulary: (word, count).

    The word is one of "failure", "success", "pending", "none"
    (``PRRecord.checks``). The count is the number of runs on the
    head — the fact §5 #6 needs to name a zero-CI conflict as a
    conflict, not a CI failure.
    """
    count = len(rollup)
    if count == 0:
        return "none", 0
    if any((run.get("conclusion") or "") in RED_CONCLUSIONS for run in rollup):
        return "failure", count
    if all((run.get("status") or "") == "COMPLETED" for run in rollup):
        return "success", count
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
    """The events one comment carries: the comment itself, Vira's
    first-class event when the author is her (§5 #19), and a claim
    event when the comment is one and this board reads claims from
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
    if author == config.vira_login:
        events.append(
            make_event(
                "vira.commented",
                occurred_at=created_at,
                observed_at=observed_at,
                provenance="observed",
                source_key=key,
                source_record=source_record,
                ingress=ingress,
                repo=repo,
                refs=refs,
                summary=f"{repo}#{owner_number}: Vira commented",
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


def _issue_refs(issue: dict) -> dict:
    return {"issue": issue["number"], "url": issue.get("html_url", "")}


def _pr_refs(pr: dict) -> dict:
    return {"pr": pr["number"], "url": pr.get("html_url", "")}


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
        verb = {"opened": "issue.opened", "closed": "issue.closed", "reopened": "issue.reopened"}.get(action)
        if verb:
            # The stamp is the transition's own time, so the poll
            # path — which reads the same transition off the record
            # — derives the identical key.
            if action == "opened":
                stamp = issue.get("created_at", "")
            elif action == "closed":
                stamp = issue.get("closed_at") or issue.get("updated_at", "")
            else:
                stamp = issue.get("updated_at", "")
            events.append(
                make_event(
                    verb,
                    occurred_at=parse_ts(stamp),
                    observed_at=observed_at,
                    provenance="observed",
                    source_key=f"github:{repo}:issue:{n}:{verb}@{stamp}",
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
            updated = issue.get("updated_at", "")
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
        comment = payload["comment"]
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment_id=str(comment["id"]),
                author=(comment.get("user") or {}).get("login", ""),
                body=comment.get("body") or "",
                created_at=parse_ts(comment.get("created_at")),
                url=comment.get("html_url", ""),
                owner_number=issue["number"],
                on_pr="pull_request" in issue,
                observed_at=observed_at,
                ingress=ingress,
                source_record={"comment": comment},
            )
        )
    elif event_name == "pull_request_review_comment" and action == "created":
        comment = payload["comment"]
        events.extend(
            _comment_events(
                config,
                repo=repo,
                comment_id=str(comment["id"]),
                author=(comment.get("user") or {}).get("login", ""),
                body=comment.get("body") or "",
                created_at=parse_ts(comment.get("created_at")),
                url=comment.get("html_url", ""),
                owner_number=payload["pull_request"]["number"],
                on_pr=True,
                observed_at=observed_at,
                ingress=ingress,
                source_record={"comment": comment},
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
# Poll intake (reconciliation fallback) — diffing sources.py
# records read through the GitHubSource protocol. Snapshots are
# held as record_dicts, so the state stays JSON-serializable and
# the diff reads one vocabulary on both sides.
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
    refs = {"pr": n}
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
                # denominates exactly (§5 #6).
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
                    _issue_poll_events(config, repo, old_issues.get(str(record["number"])), record, observed_at)
                )
            old_prs = state.prs.get(repo, {})
            for record in pr_records:
                events.extend(
                    _pr_poll_events(config, repo, old_prs.get(str(record["number"])), record, observed_at)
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

    def poll(self, now: float | None = None) -> list[Event]:
        if self.source is None:
            raise RuntimeError("polling requires a GitHubSource")
        observed_at = self.clock() if now is None else now
        events, self.poll_state = poll_once(
            self.config, self.source, self.poll_state, observed_at=observed_at
        )
        for event in events:
            self.sink(event)
        return events


# ----------------------------------------------------------------
# Production source: GitHub read through `gh`, in sources.py
# records. Populates the fields the derivations read — mergeable,
# the checks rollup word, review comments — and re-reads the
# board on every call: a poll source that caches would diff
# against its own memory, not the board.
# ----------------------------------------------------------------


def _subprocess_runner(argv: list[str]) -> str:
    return subprocess.run(argv, capture_output=True, text=True, check=True).stdout


class GhCliSource:
    """``GitHubSource`` over the `gh` CLI (§3.1: GitHub read via
    gh — issues with labels, state, timestamps; PRs with mergeable
    state and the check rollup, the PR-watcher route's own source
    for CI). The runner is injectable so the mapping is testable
    without a network."""

    def __init__(self, runner: Callable[[list[str]], str] = _subprocess_runner) -> None:
        self.runner = runner

    def _json(self, args: list[str]) -> object:
        return json.loads(self.runner(["gh", *args]))

    def _comments_by_number(self, repo: str) -> dict[int, list[dict]]:
        """All comments on the repo's issues and PRs — conversation
        comments from the issues endpoint (which carries PR
        conversation comments too) and review comments from the
        pulls endpoint — grouped by the owner's number, oldest
        first. The two endpoints' ids share one sequence."""
        grouped: dict[int, list[dict]] = {}
        for endpoint, url_field in (
            (f"repos/{repo}/issues/comments", "issue_url"),
            (f"repos/{repo}/pulls/comments", "pull_request_url"),
        ):
            rows = self._json(["api", endpoint, "--paginate"]) or []
            for row in rows:
                owner_url = row.get(url_field) or ""
                try:
                    number = int(owner_url.rstrip("/").rsplit("/", 1)[-1])
                except ValueError:
                    continue
                grouped.setdefault(number, []).append(row)
        for rows in grouped.values():
            rows.sort(key=lambda r: (r.get("created_at") or "", r.get("id") or 0))
        return grouped

    @staticmethod
    def _comment_record(row: dict) -> CommentRecord:
        return CommentRecord(
            id=str(row["id"]),
            author=(row.get("user") or {}).get("login", ""),
            body=row.get("body") or "",
            created_at=parse_ts(row.get("created_at")),
            updated_at=parse_ts(row.get("updated_at")),
        )

    def issues(self, repo: str) -> list[IssueRecord]:
        rows = self._json(
            [
                "issue", "list", "--repo", repo, "--state", "all", "--limit", "500",
                "--json", "number,title,state,labels,author,body,createdAt,updatedAt,closedAt,url",
            ]
        )
        comments = self._comments_by_number(repo)
        records = []
        for row in rows:
            number = int(row["number"])
            records.append(
                IssueRecord(
                    repo=repo,
                    number=number,
                    title=row.get("title", ""),
                    state=str(row.get("state", "open")).lower(),
                    author=(row.get("author") or {}).get("login", ""),
                    labels=tuple(label["name"] for label in row.get("labels", [])),
                    body=row.get("body") or "",
                    comments=tuple(self._comment_record(c) for c in comments.get(number, [])),
                    created_at=parse_ts(row.get("createdAt")),
                    updated_at=parse_ts(row.get("updatedAt")),
                    closed_at=parse_ts(row.get("closedAt")) if row.get("closedAt") else None,
                )
            )
        return records

    def prs(self, repo: str) -> list[PRRecord]:
        rows = self._json(
            [
                "pr", "list", "--repo", repo, "--state", "all", "--limit", "500",
                "--json",
                "number,title,state,labels,author,body,createdAt,updatedAt,mergedAt,"
                "headRefOid,mergeable,mergeStateStatus,statusCheckRollup,closingIssuesReferences,url",
            ]
        )
        comments = self._comments_by_number(repo)
        records = []
        for row in rows:
            number = int(row["number"])
            gh_state = str(row.get("state", "OPEN")).upper()
            if row.get("mergeStateStatus") == "DIRTY" or row.get("mergeable") == "CONFLICTING":
                mergeable: bool | None = False
            elif row.get("mergeable") == "MERGEABLE":
                mergeable = True
            else:
                mergeable = None
            checks_word, _count = checks_state(row.get("statusCheckRollup") or [])
            records.append(
                PRRecord(
                    repo=repo,
                    number=number,
                    title=row.get("title", ""),
                    state="open" if gh_state == "OPEN" else "closed",
                    merged=bool(row.get("mergedAt")) or gh_state == "MERGED",
                    merged_at=parse_ts(row.get("mergedAt")) if row.get("mergedAt") else None,
                    author=(row.get("author") or {}).get("login", ""),
                    labels=tuple(label["name"] for label in row.get("labels", [])),
                    body=row.get("body") or "",
                    comments=tuple(self._comment_record(c) for c in comments.get(number, [])),
                    created_at=parse_ts(row.get("createdAt")),
                    updated_at=parse_ts(row.get("updatedAt")),
                    head_sha=row.get("headRefOid", ""),
                    mergeable=mergeable,
                    checks=checks_word,
                    closing_refs=tuple(
                        int(ref["number"]) for ref in row.get("closingIssuesReferences", [])
                    ),
                )
            )
        return records

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return next((r for r in self.issues(repo) if r.number == number), None)

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return next((r for r in self.prs(repo) if r.number == number), None)
