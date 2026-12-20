"""The boundary conversion registry (GR #1565): conversion
is a library at the boundary, not a pipeline stage.

The Author's second point (GR #1565's face, 2026-12-20):
derivation is unnecessary as a hop — input is made implicitly
convertible into chain content by an ingestion
extension-method library; in this package's shape, a converter
registry at the boundary. Before this module, conversion stood
in three places wearing three names: the GitHub adapter's
webhook mapping, its poll derivation, and the serve's own
direct call into the webhook mapping (the hop the independent
graph read as the serve's derivation stage, G6). Now every
conversion the chain performs goes through this registry:
one implementation per input kind, invoked where the input
enters, by the adapter and the serve alike.

A converter takes a source input (a webhook delivery, a board
record's diff, a comment) and returns the chain's envelope
events. The registry also carries the boundary's second act —
the typed store's maintenance: a conversion that read a
board record tables it (``table_boundary`` below), so the
store's typed form and the journal's movements derive from
the same read, at the same moment, in one place.
"""

from __future__ import annotations

from typing import Callable

from .envelope import Event

#: kind -> converter. A converter's signature is its kind's
#: own; the registry routes, it does not reshape.
CONVERTERS: dict[str, Callable[..., list[Event]]] = {}


def register(kind: str):
    """Register one converter under its input kind."""

    def wrap(fn: Callable[..., list[Event]]) -> Callable[..., list[Event]]:
        CONVERTERS[kind] = fn
        return fn

    return wrap


def convert(kind: str, *args, **kwargs) -> list[Event]:
    """Convert one input through the registry — the boundary
    act every intake path performs."""
    _ensure_builtin()
    try:
        converter = CONVERTERS[kind]
    except KeyError:
        raise ValueError(
            f"no converter stands registered for input kind {kind!r}: "
            f"the registry carries {sorted(CONVERTERS)}"
        ) from None
    return converter(*args, **kwargs)


def kinds() -> list[str]:
    _ensure_builtin()
    return sorted(CONVERTERS)


_BUILTIN_DONE = False


def _ensure_builtin() -> None:
    """The standing conversions, registered on first use (the
    adapter module imports this registry, so registration
    waits until both stand): the GitHub adapter's derivations
    — webhook, issue diff, PR diff, and the comment derivation
    both paths share — each the implementation that already
    stood. The registry changes where conversion is invoked
    from, not what it derives."""
    global _BUILTIN_DONE
    if _BUILTIN_DONE:
        return
    _BUILTIN_DONE = True
    from .github_webhook import events_from_webhook
    from .githubadapter import _comment_events, _issue_poll_events, _pr_poll_events

    register("github.webhook")(events_from_webhook)
    register("github.issue")(_issue_poll_events)
    register("github.pr")(_pr_poll_events)
    register("github.comment")(_comment_events)


def table_boundary(store, *, repo: str, issue_records=(), pr_records=(),
                   claim_via: str = "comment") -> None:
    """The boundary's typed maintenance for one poll read:
    every record the conversion just diffed stands tabled —
    its issue row, and its claim standing recomputed from the
    record whole. The webhook path tables its own payloads
    through ``table_webhook_payload``; the poll path, which
    reads records whole, tables through here, so the store's
    baseline is the poll's snapshots and its currency is the
    webhook's deliveries, both written at the boundary."""
    for record in issue_records:
        store.table_issue_row(record)
        store.table_issue_claims(record, claim_via=claim_via)
    for record in pr_records:
        # PRs table no row of their own in this build — the
        # typed store's issue and claim tables are the board
        # state the chain's evaluations read; the PR record's
        # movements stand in the journal. Stated, not implied.
        _ = record


def issue_record_from_payload(issue: dict, repo: str) -> dict:
    """A webhook payload's issue object in the record shape
    the typed store tables: labels by name, the milestone by
    title, the timestamps as epochs."""
    from .githubadapter import parse_ts

    labels = []
    for label in issue.get("labels") or []:
        labels.append(str(label.get("name") if isinstance(label, dict) else label))
    milestone = issue.get("milestone") or {}
    return {
        "repo": repo,
        "number": int(issue.get("number") or 0),
        "title": str(issue.get("title") or ""),
        "state": str(issue.get("state") or "open"),
        "labels": labels,
        "milestone": str(milestone.get("title") or "") if isinstance(milestone, dict) else "",
        "created_at": parse_ts(issue.get("created_at")),
        "updated_at": parse_ts(issue.get("updated_at")),
    }


def table_webhook_payload(store, event_name: str, payload: dict) -> None:
    """The boundary's typed maintenance for one webhook
    delivery: the issue object a delivery carries stands
    tabled, and a comment a delivery carries folds its claim
    movement into the claims table. Deliveries carrying
    neither table nothing — the store states what the board
    showed it, and a delivery is a notification, not a
    snapshot."""
    repo = str((payload.get("repository") or {}).get("full_name") or "")
    if not repo:
        return
    issue = payload.get("issue")
    if isinstance(issue, dict) and issue.get("number") is not None:
        store.table_issue_row(issue_record_from_payload(issue, repo))
    comment = payload.get("comment")
    if isinstance(comment, dict) and isinstance(issue, dict):
        from .githubadapter import parse_ts

        store.table_comment_claim(
            repo, int(issue.get("number") or 0),
            str(comment.get("body") or ""),
            str((comment.get("user") or {}).get("login") or ""),
            parse_ts(comment.get("created_at")),
        )
