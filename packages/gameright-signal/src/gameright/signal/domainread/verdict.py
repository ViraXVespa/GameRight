from __future__ import annotations
from gameright.core.watchverdict import GREEN_CONCLUSIONS
from .reads import _dict_rows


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
    renders its own."""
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
            "fields": {"state": "unknown"},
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
            "checks": len(runs),
            "pending": len(pending),
            "failing": len(failing),
        },
        "lines": [line],
    }
