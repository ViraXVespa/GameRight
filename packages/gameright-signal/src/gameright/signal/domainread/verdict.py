from __future__ import annotations
from gameright.core.watchverdict import GREEN_CONCLUSIONS
from ..githubadapter import parse_ts
from .reads import _dict_rows


#: The staleness bound (GR #2446): a check standing
#: unsettled in the record longer than this, while its
#: head's sibling checks stand settled, is stale — its
#: completion event never landed (a dropped or
#: unretried webhook is the standing suspect), and the
#: record's last word would stand forever without the
#: layer's own cure. Priced at 10 minutes against the
#: board's standing run durations: whole workflow runs
#: — every check on a head, queueing included — stand
#: in the low minutes (the longest of the last 30
#: completed runs sampled for this build read 5.8
#: minutes), so a single check still standing 10
#: minutes past its own start, its siblings settled,
#: is past any duration the board ordinarily carries.
#: A check genuinely still running past the bound is
#: not harmed by the cure: the re-read reports it
#: running, and it settles on its own completion in
#: the ordinary course.
STALE_BOUND_SECONDS = 600.0


def stale_pending(runs, now: float,
                  bound: float = STALE_BOUND_SECONDS) -> list[str]:
    """The names of one head's judged runs standing
    stale in the record: unsettled, their facts older
    than the bound, with at least one sibling settled
    beside them. ``runs`` is the composed verdict's own
    carried set (the standing head's runs, each with
    its ``state`` and the ``updated_at`` its fact
    carries). A run whose fact carries no readable
    stamp — every fact landed before the carriage
    named one — can carry no age, so it never reads
    stale: the cure fires on a proved age, never on a
    missing one. With no sibling settled, an old
    unsettled set is a head still in flight, not a
    dropped completion, and nothing fires."""
    if not any(run["state"] == "completed" for run in runs):
        return []
    stale = []
    for run in runs:
        if run["state"] == "completed":
            continue
        try:
            stamp = parse_ts(run.get("updated_at") or "")
        except ValueError:
            stamp = 0.0  # a stamp the record cannot read
            # carries no age, as an absent one does not
        if stamp > 0.0 and now - stamp > bound:
            stale.append(run["name"])
    return stale


def pr_verdict(db, owner: str, name: str, number: int) -> dict:
    """One pull request's verdict, composed from its
    row in this layer: the per-run facts the write side
    lands on the row's ``checks`` (check name -> state,
    conclusion, updated_at, and the head the run ran
    on — the design's form: checks live on the pull
    request row, there is no checks table), judged
    with the house's green vocabulary.

    The judged set is the standing head's own runs
    (GR #1899): a fact carrying a head is judged only
    where that head is the row's; a fact carrying none
    — every fact landed before the carriage named it —
    judges as the row's, the transitional form, so a
    standing row's verdict survives the carriage's
    landing and tightens as its facts re-land. A row
    naming no head derives ``unknown`` with its ground
    stated: a verdict over checks that cannot be
    attributed to a head is a verdict about nothing
    that stands, and the row never reads green by
    default.

    The verdict's states, in the standing words: a PR
    the layer holds no row for is ``unknown`` — no
    verdict is derived, and it never reads as a silent
    green; a head whose checks stand empty or partly
    unsettled is ``unsettled`` — the wait is the
    verdict; every run settled with a conclusion
    outside the green set is ``red``, naming the
    failing runs; every run settled green is ``green``.
    The row's own facts (its state, its head, the
    worker holding it) ride the answer as they stand,
    and the answer carries the standing output form's
    members beside them — ``status`` (PASS only on
    green), the judged checks' ``table``, and
    ``fields`` — so the watcher's serve form renders
    this composition exactly as the canonical read
    renders its own. The row's state and its merged
    fact ride ``fields`` as ``pr_state`` and
    ``merged`` (GR #2006): the serve form copies
    ``fields`` alone, so what stands only at the
    answer's top level never reaches the surface
    that reads the verdict to act on the merge.
    """
    rows = _dict_rows(
        db,
        """
        SELECT p.id, p.state, p.head, p.title, p.checks,
               w.name AS worker_name
        FROM pull_requests p
        JOIN repositories r ON r.id = p.repository_id
        LEFT JOIN workers w ON w.id = p.worker_id
        WHERE r.owner = %s AND r.name = %s AND p.number = %s
        """,
        (owner, name, number),
    )
    ref = f"{owner}/{name}#{number}"
    if not rows:
        return {
            "state": "unknown",
            "status": "FAIL",
            "repo": f"{owner}/{name}",
            "number": number,
            "table": [],
            "fields": {"state": "unknown"},
            "lines": [
                f"PR verify: no verdict derived for {ref} — "
                "the read layer holds no row for it."
            ],
        }
    row = rows[0]
    head = str(row["head"] or "")
    checks = row["checks"] or {}
    carried = [
        {
            "name": check_name,
            "state": str(fact.get("state", "")),
            "conclusion": fact.get("conclusion"),
            "updated_at": str(fact.get("updated_at", "")),
            "head_sha": str(fact.get("head_sha") or ""),
        }
        for check_name, fact in sorted(checks.items())
    ]
    if not head:
        return {
            "state": "unknown",
            "status": "FAIL",
            "repo": f"{owner}/{name}",
            "number": number,
            "pr_state": row["state"],
            "merged": row["state"] == "merged",
            "head": row["head"],
            "title": row["title"],
            "worker": row["worker_name"],
            "checks": carried,
            "pending": [],
            "failing": [],
            "table": [],
            "fields": {"state": "unknown",
                       "pr_state": row["state"],
                       "merged": row["state"] == "merged"},
            "lines": [
                f"PR verify: no verdict derived for {ref} — "
                "its row names no head, so the checks it "
                "carries cannot be attributed to one."
            ],
        }
    runs = [
        run for run in carried
        if not run["head_sha"] or run["head_sha"] == head
    ]
    pending = [run["name"] for run in runs if run["state"] != "completed"]
    failing = [
        run["name"]
        for run in runs
        if run["state"] == "completed"
        and run["conclusion"] not in GREEN_CONCLUSIONS
    ]
    if not runs:
        verdict = "unsettled"
        line = (
            f"PR verify: {ref} stands unsettled — "
            "no checks stand on its row for its standing head."
        )
    elif pending:
        verdict = "unsettled"
        line = (
            f"PR verify: {ref} stands unsettled — "
            f"waiting on {', '.join(pending)}."
        )
    elif failing:
        verdict = "red"
        line = (
            f"PR verify: {ref} stands red — "
            f"failing: {', '.join(failing)}."
        )
    else:
        verdict = "green"
        line = f"PR verify: {ref} stands green — {len(runs)} runs settled."
    table = ["PR verify: judged checks: name, status, conclusion"]
    for run in runs:
        conclusion = run["conclusion"]
        if conclusion is None:
            conclusion = "none"
        table.append(f"{run['name']}\t{run['state']}\t{conclusion}")
    return {
        "state": verdict,
        "status": "PASS" if verdict == "green" else "FAIL",
        "repo": f"{owner}/{name}",
        "number": number,
        "pr_state": row["state"],
        "merged": row["state"] == "merged",
        "head": row["head"],
        "title": row["title"],
        "worker": row["worker_name"],
        "checks": runs,
        "pending": pending,
        "failing": failing,
        "table": table,
        "fields": {
            "state": verdict,
            "pr_state": row["state"],
            "merged": row["state"] == "merged",
            "checks": len(runs),
            "pending": len(pending),
            "failing": len(failing),
        },
        "lines": [line],
    }
