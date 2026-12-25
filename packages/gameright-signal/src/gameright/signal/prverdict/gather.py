from __future__ import annotations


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
