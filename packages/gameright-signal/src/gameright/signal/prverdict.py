"""The pr-verdict composition (GR #1698): one PR's
verdict, derived from the journal at the serve.

The Author's ruling (2026-12-21): "PR watchers shouldn't
be polling at all... That's not how a signal system
works." ``gameright status pr-verify`` judged reads a
caller polled from GitHub per PR per round; the verdict
it polls for already stands in the house's own record —
the pull_request payloads the webhooks journal as
source records, and the settlements the check-run
derivation judges (``ci.settled``, and the routing forms
``ci.red`` / ``ci.wake`` that carry the same run set).
This module is the serve's composition of that record:
it folds one PR's journal movements into the canonical
payloads and judges them through the one judge
(``gameright.core.statusprjudge``), so the serve's
verdict cannot differ from the file form's by door. It
is a read of the journal at request time, in the one
projection's family — no derivation stands beside it,
and nothing here writes.

The composition reads the journal as the journal
stands. The envelope persists refs, never the source
record — a record stands in the journal only as its
hash (``source_hash``), by the envelope's own design —
so the verdict's facts are the ones the derivations
stamp into the movements' refs: a PR movement carries
its head, state, merge instant and mergeability
reading; a settlement carries its judged run set. The
derivations stamp them since this build (GR #1698);
a movement derived before it carries neither, and the
composition reads it as it stands — no record — never
as a fabricated one.

The composition's evidence discipline:

- the PR payload is the journal's latest PR movement
  for the PR, its refs lifted into the judge's
  vocabulary below: the mergeability word and flag
  pass through exactly as the record carried them, so
  the judge's branches certify exactly what they
  certify over a handed read — no more (a flag true
  without a word stands unknown there) and no less (a
  flag false is the conflict on both doors). A record
  carrying neither stands unknown, and an unknown half
  certifies nothing;
- the checks payload is the latest settlement standing
  on the PR's current head. A head with no settlement in
  the record is not an empty read — it is a positive
  fact the journal states, and the verdict says so in
  its own form: unsettled, the wait is the verdict. A
  PR the journal carries no movement for at all is the
  named unknown: no verdict is derived, and it never
  reads as a silent green;
- the landing half rides the same judge: a merged
  record dispatches to the landing verdict, and a named
  closing issue's state reads from the journal's own
  issue movements.

The read is bounded by the head's own establishment:
gathering scans backward from the journal's head and
stops at the movement that established the head under
judgement (or at the PR's opening), since no settlement
for that head can stand earlier. The named-unknown
answer is the scan's one unbounded case — it must read
to the journal's start to say nothing stands — the
cost class the claims read already proved (GR #1680:
418,906 events scanned in 0.71s through the serve's own
pages; this read is in-process).
"""
from __future__ import annotations

from gameright.core.statusprjudge import check_facts, judge, pr_facts
from gameright.core.statusprverdict import _MERGEABLE_STATES

#: The journal movements that carry a pull_request
#: record for a PR.
PR_RECORD_TYPES = frozenset(
    {"pr.opened", "pr.updated", "pr.merged", "pr.closed", "pr.conflicted"}
)

#: The settlement movements: the record form and the
#: two routing forms, each carrying the settlement's
#: whole run set in its source record. (The poll path's
#: ci.green carries the rollup word only and no run set;
#: the composition does not read it — named on
#: GR #1698's face as a standing remainder.)
SETTLEMENT_TYPES = frozenset({"ci.settled", "ci.red", "ci.wake"})

#: The issue movements a closing issue's state reads from.
ISSUE_STATE_TYPES = frozenset(
    {"issue.opened", "issue.closed", "issue.reopened"}
)

_PAGE = 2048


# ----------------------------------------------------------------
# The lifts: journal movements' refs into the judge's
# canonical payloads. The refs are what the journal
# persists; a movement whose refs carry no verdict
# facts (one derived before this build) lifts to None.


def lift_pr_payload(event) -> dict | None:
    """One PR movement's refs lifted into the canonical
    PR payload ``pr_facts`` judges. The word and the
    flag pass through exactly as the refs carry them —
    the judge's own branches decide what they certify
    (a flag standing true without a word certifies
    nothing there, exactly as a handed read's does; a
    flag standing false is the conflict on both doors).
    A movement whose refs name no head lifts to None —
    the composition reads it as no record, never as a
    fabricated one."""
    refs = event.refs or {}
    head = refs.get("head_sha")
    if not isinstance(head, str) or not head:
        return None
    merged_at = refs.get("merged_at")
    word = refs.get("mergeable_state")
    return {
        "state": refs.get("state"),
        "merged_at": merged_at if isinstance(merged_at, str) and merged_at else None,
        "merge_commit_sha": refs.get("merge_commit_sha") or "",
        "mergeable_state": word if isinstance(word, str) and word else None,
        "mergeable": refs.get("mergeable"),
        "draft": bool(refs.get("draft")),
        "head": {"sha": head, "ref": ""},
        "body": None,
    }


def _record_head(event) -> str | None:
    """The head sha a PR movement's refs name — the
    gather's era boundary reads it without the full
    lift."""
    sha = (event.refs or {}).get("head_sha")
    return sha if isinstance(sha, str) and sha else None


def lift_checks_payload(event) -> dict | None:
    """One settlement movement's run set, lifted from
    its refs into the canonical check-runs payload: the
    derivation's reduced facts ({name, status,
    conclusion, suite}) re-shaped to the read the judge
    projects. The facts carry no started_at and no run
    id — the derivation never recorded them — so the
    judge's cluster rule reads the set as one cluster
    per suite, which is what a settlement is: the
    head's whole set, judged at one instant. A movement
    whose refs carry no run set lifts to None."""
    runs = (event.refs or {}).get("runs")
    if not isinstance(runs, list):
        return None
    head = (event.refs or {}).get("head_sha")
    lifted = []
    for fact in runs:
        if not isinstance(fact, dict):
            continue
        suite = fact.get("suite")
        lifted.append(
            {
                "name": fact.get("name") or "",
                "status": fact.get("status") or "",
                "conclusion": fact.get("conclusion"),
                "started_at": None,
                "head_sha": head,
                "id": None,
                "check_suite": {"id": suite} if suite is not None else None,
            }
        )
    return {"check_runs": lifted}


# ----------------------------------------------------------------
# The gather: the PR's movements, read backward from the head.


def _ref_number(event, key: str) -> int | None:
    value = (event.refs or {}).get(key)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _for_pr(event, repo: str, number: int) -> bool:
    return event.repo == repo and _ref_number(event, "pr") == number


def _head_seq(journal) -> int:
    top = journal.tail(1)
    return top.events[0][0] if top.events else 0


def gather(journal, repo: str, number: int):
    """(the PR's movements in seq order, the head they
    stand under) — read backward from the journal's head
    in pages, stopping at the movement that established
    the current head or at the PR's opening: no
    settlement for the head under judgement can stand
    earlier, so the read never walks the PR's whole life
    unless its head is its first. A PR with no movements
    reads the whole journal and returns empty — the
    named unknown's stated cost."""
    collected: list[tuple[int, object]] = []
    current_head: str | None = None
    end = _head_seq(journal)
    while end >= 1:
        start = max(1, end - _PAGE + 1)
        read = journal.read(from_seq=start, limit=end - start + 1)
        stop = False
        for seq, event in reversed(read.events):
            if not _for_pr(event, repo, number):
                continue
            if event.type in PR_RECORD_TYPES:
                head = _record_head(event)
                if head is not None:
                    if current_head is None:
                        current_head = head
                    elif head != current_head:
                        # The previous head's era: its
                        # record is not this head's, and
                        # nothing above the boundary is
                        # left unread — the boundary event
                        # itself is not collected.
                        stop = True
                        break
                    collected.append((seq, event))
                    if event.type == "pr.opened":
                        stop = True
                        break
                    continue
            collected.append((seq, event))
        if stop:
            break
        end = start - 1
    collected.reverse()
    return collected, current_head


def gather_issue_state(journal, repo: str, number: int):
    """The latest issue movement standing for one issue
    (its state event), or None: read backward until the
    first match — the first match backward is the latest
    state the journal holds."""
    end = _head_seq(journal)
    while end >= 1:
        start = max(1, end - _PAGE + 1)
        read = journal.read(from_seq=start, limit=end - start + 1)
        for seq, event in reversed(read.events):
            if (
                event.repo == repo
                and event.type in ISSUE_STATE_TYPES
                and _ref_number(event, "issue") == number
            ):
                return event
        end = start - 1
    return None


# ----------------------------------------------------------------
# The verdict forms the judge's dispatch does not reach:
# the head the journal has not settled, and the PR the
# journal does not know. Both are composed in the
# standing output form; the mergeability half below is
# the judge's own branch, rendered for the journal door
# and pinned against it by the suite, so the two doors
# cannot drift.


def _mergeability_half(pr: dict | None) -> tuple[str, list[str]]:
    """(the mergeability word, its lines) for the
    unsettled form: ``statusprverdict.merge_verdict``'s
    mergeability half, branch for branch. The unknown
    branch's remedy differs by door — the file form
    re-reads the PR; the journal door's record is the
    read, so its line names the record instead. Every
    other line stands as the judge's own."""
    if pr is None:
        return "unread", [
            "PR verify: no PR read was handed — mergeability "
            "stands unread, and an unread half certifies nothing."
        ]
    if pr["draft"]:
        return "draft", [
            "PR verify: the PR stands as a draft — the author's "
            "own hold, named rather than passed."
        ]
    if pr["mergeable_state"] == "dirty" or pr["mergeable"] is False:
        return "conflicting", [
            "PR verify: the PR read stands conflicting "
            "(mergeable_state: dirty) — the obstacle is the "
            "branch, not the queue; zero CI runs beside a "
            "conflict is the conflict's own shape, not a quiet "
            "queue."
        ]
    if pr["mergeable_state"] in _MERGEABLE_STATES:
        return "mergeable", [
            f"PR verify: the PR read stands mergeable "
            f"(mergeable_state: {pr['mergeable_state']})."
        ]
    return "unknown", [
        "PR verify: the journal's latest record of the PR "
        f"carries mergeable_state {pr['mergeable_state']!r} — "
        "not a state this verdict can certify, and the record "
        "names nothing cleaner."
    ]


def _framing(repo: str, number: int) -> str:
    return (
        f"PR verify: this verdict derives from the journal's "
        f"record for {repo}#{number} — the serve's composition "
        "of the PR's own movements, judged by the one judge; "
        "no GitHub read stands behind it."
    )


def _answer(repo, number, issue, head, status, state, lines, table, fields):
    return {
        "repo": repo,
        "pr": number,
        "issue": issue,
        "head_sha": head,
        "status": status,
        "state": state,
        "lines": lines,
        "table": table,
        "fields": {**fields, "source": "journal"},
    }


def _judged_table(checks_payload, head) -> list[str]:
    """Kept runs, one row each — the file form's judged
    table (issue #1236), over the composed payload."""
    kept, _contests, _losses, problem = check_facts(checks_payload, head)
    if problem or not kept:
        return []
    rows = ["PR verify: judged checks: name, status, conclusion"]
    for fact in kept:
        conclusion = fact["conclusion"]
        if conclusion is None:
            conclusion = "none"
        rows.append(f"{fact['name']}\t{fact['status']}\t{conclusion}")
    return rows


def _unknown(repo: str, number: int, issue: int | None) -> dict:
    lines = [
        _framing(repo, number),
        f"PR verify: the journal carries no record of "
        f"{repo}#{number} — no pull-request movement for it "
        "stands in the record, so no verdict is derived. A PR "
        "whose events never arrived reads as unknown, never "
        "as a silent green.",
    ]
    return _answer(
        repo, number, issue, None, "FAIL", "unknown", lines, [],
        {"state": "unknown", "checks": "unknown",
         "mergeability": "unread", "runs": 0, "settled": 0,
         "outstanding": 0, "failing": [], "judged_runs": [],
         "contested": [], "losses": [], "lost_runs": 0},
    )


def _unsettled(repo: str, number: int, issue: int | None,
               pr: dict, head: str | None) -> dict:
    mergeable, merge_lines = _mergeability_half(pr)
    lines = [
        _framing(repo, number),
        f"PR verify: no settlement stands in the journal for "
        f"this head ({(head or '')[:7]}) — CI has not settled "
        "on it in the record; a run in progress is a wait, "
        "not a colour, and only settled runs count as "
        "verdicts.",
        *merge_lines,
    ]
    fields = {
        "runs": 0, "settled": 0, "outstanding": 0, "failing": [],
        "judged_runs": [], "contested": [], "losses": [],
        "lost_runs": 0, "checks": "unsettled",
        "mergeability": mergeable,
    }
    if pr.get("mergeable_state") is not None:
        fields["mergeable_state"] = pr["mergeable_state"]
    if mergeable == "conflicting":
        state = "conflicting"
        lines.append(
            "PR verify: NOT MERGEABLE — the branch conflicts; "
            "resolve on the branch (merge the base in, regenerate "
            "what the tree generates, re-verify on fresh reads), "
            "never merge around it."
        )
    elif mergeable == "draft":
        state = "draft"
        lines.append("PR verify: NOT MERGEABLE — the PR is a draft.")
    else:
        state = "unsettled"
        lines.append(
            "PR verify: NOT MERGEABLE YET — no settlement stands "
            "in the journal for this head; the wait is the verdict."
        )
    fields["state"] = state
    return _answer(repo, number, issue, head, "FAIL", state, lines, [], fields)


# ----------------------------------------------------------------
# The composition itself.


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
