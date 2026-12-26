from __future__ import annotations
import time
from typing import Callable, Protocol
from ..convert import convert, table_boundary, table_webhook_payload
from ..envelope import Event, make_event
from ..sources import CommentRecord, GitHubSource, IssueRecord, PRRecord
from .vocabulary import AdapterConfig, Sink
from .comments import PollState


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
