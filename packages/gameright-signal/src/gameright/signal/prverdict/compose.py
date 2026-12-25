from __future__ import annotations
from gameright.core.statusprjudge import check_facts, judge, pr_facts
from gameright.core.statusprverdict import _MERGEABLE_STATES
from .gather import PR_RECORD_TYPES, SETTLEMENT_TYPES, gather, gather_issue_state, lift_checks_payload, lift_pr_payload
from .halves import _mergeability_half, _framing, _answer, _judged_table, _unknown, _unsettled


def compose(events, repo: str, number: int,
            issue_number: int | None = None,
            issue_event=None) -> dict:
    """The verdict over one PR's gathered movements
    (``gather``'s list, in seq order). Pure: the
    movements are values, the verdict is derived, and
    no state stands that the record does not carry."""
    record_events = [
        (seq, event) for seq, event in events
        if event.type in PR_RECORD_TYPES
        and lift_pr_payload(event) is not None
    ]
    settlements = []
    for seq, event in events:
        if event.type in SETTLEMENT_TYPES:
            payload = lift_checks_payload(event)
            if payload is not None:
                settlements.append((seq, event, payload))
    if not events:
        return _unknown(repo, number, issue_number)
    pr_payload = None
    pr = None
    if record_events:
        pr_payload = lift_pr_payload(record_events[-1][1])
        if pr_payload is not None:
            pr, problem = pr_facts(pr_payload)
            if problem is not None:
                pr = None
                pr_payload = None
    head = pr["head_sha"] if pr is not None else None
    if head is None and settlements:
        head = (settlements[-1][1].refs or {}).get("head_sha")
    framing = _framing(repo, number)
    if pr is not None and pr["state"] == "closed" and pr["merged_at"]:
        # The landing verdict: the judge's dispatch reads
        # the merged record; the checks payload is the
        # settlement the merged head settled under, or the
        # empty read a zero-CI landing hands the file form.
        checks_payload = {"check_runs": []}
        for seq, event, payload in settlements:
            if (event.refs or {}).get("head_sha") == head:
                checks_payload = payload
        issue_payload = None
        if issue_number is not None and issue_event is not None:
            issue_payload = {
                "state": "closed" if issue_event.type == "issue.closed"
                else "open"
            }
        found = judge(checks_payload, pr_payload, issue_payload)
        return _answer(
            repo, number, issue_number, head, found.status,
            found.fields["state"], [framing, *found.lines],
            _judged_table(checks_payload, head), dict(found.fields),
        )
    if pr is not None and pr["state"] == "closed":
        # Closed unmerged: the judge's closed branch, over
        # the head's settlement where one stands.
        checks_payload = {"check_runs": []}
        for seq, event, payload in settlements:
            if (event.refs or {}).get("head_sha") == head:
                checks_payload = payload
        found = judge(checks_payload, pr_payload, None)
        return _answer(
            repo, number, issue_number, head, found.status,
            found.fields["state"], [framing, *found.lines],
            _judged_table(checks_payload, head), dict(found.fields),
        )
    # The open PR: the latest settlement standing on its
    # current head judges, through the one judge. A
    # settlement standing on an older head is evidence
    # about that head, never this one.
    for seq, event, payload in reversed(settlements):
        if head is not None and (event.refs or {}).get("head_sha") != head:
            continue
        found = judge(payload, pr_payload, None)
        return _answer(
            repo, number, issue_number, head, found.status,
            found.fields["state"], [framing, *found.lines],
            _judged_table(payload, head), dict(found.fields),
        )
    if pr is None:
        # Movements stand but no PR record lifts (a record
        # the lift cannot read): the verdict is the
        # unknown's, over a record that exists — stated as
        # its own refusal, never fabricated.
        lines = [
            framing,
            f"PR verify: the journal's movements for "
            f"{repo}#{number} carry no pull-request record "
            "the composition can read — mergeability stands "
            "unread and no settlement can be attributed to a "
            "head, so no verdict is derived.",
        ]
        return _answer(
            repo, number, issue_number, head, "FAIL", "unknown",
            lines, [],
            {"state": "unknown", "checks": "unknown",
             "mergeability": "unread", "runs": 0, "settled": 0,
             "outstanding": 0, "failing": [], "judged_runs": [],
             "contested": [], "losses": [], "lost_runs": 0},
        )
    return _unsettled(repo, number, issue_number, pr, head)


def verdict_for(journal, repo: str, number: int,
                issue_number: int | None = None) -> dict:
    """The serve's answer for one PR: gather its
    movements from the journal and compose the verdict.
    The closing issue's state is gathered only when the
    PR's record stands merged — the one verdict that
    reads it."""
    events, _head = gather(journal, repo, number)
    issue_event = None
    if issue_number is not None and events:
        records = [
            event for _seq, event in events
            if event.type in PR_RECORD_TYPES
            and lift_pr_payload(event) is not None
        ]
        if records:
            payload = lift_pr_payload(records[-1])
            facts, problem = (None, None)
            if payload is not None:
                facts, problem = pr_facts(payload)
            if (
                problem is None and facts is not None
                and facts["state"] == "closed" and facts["merged_at"]
            ):
                issue_event = gather_issue_state(journal, repo, issue_number)
    return compose(events, repo, number, issue_number, issue_event)
