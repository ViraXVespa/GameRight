from __future__ import annotations
from gameright.core.statusprjudge.clusters import _judge_clusters
from gameright.core.watchverdict import GREEN_CONCLUSIONS
from ..domainwrite.checks_fold import flatten_checks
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


#: The verdict lag's bound (GR #2535, leg A): a pull
#: request's row standing unable to settle a verdict
#: because the layer's own carriage lags — its head
#: never landed, or its merge movement never landed
#: behind a settled green — is cured by the same
#: derived re-read past this bound. Priced at 600
#: seconds, standing beside the staleness bound: the
#: head's own landing, measured on the layer's
#: history twin over the rows that ever gained one,
#: runs a median of 59 seconds (the head-carrying
#: delivery ordinarily lands inside a minute of the
#: row's first standing movement), so a row still
#: headless 600 seconds past that movement is past
#: any ordinary delay — and unlike a stale check,
#: which may genuinely still run, a pull request's
#: head stands on the board from its first moment,
#: so the re-read at the bound finds the fact it
#: lands. The same bound runs from a green
#: settlement for the state form: armed auto-merge
#: fires on settlement, and the merge movement
#: ordinarily lands in seconds.
LAG_BOUND_SECONDS = 600.0


def _stamp_text(value):
    """One standing moment as the answer carries it:
    ISO text for a database stamp, the value itself
    where it already stands as text, None where no
    moment stands."""
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _stamp_epoch(value) -> float:
    """One carried stamp as an epoch, or 0.0 where the
    stamp cannot be read: a stamp the record cannot
    read carries no age, as an absent one does not
    (GR #2446's discipline, carried whole)."""
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if hasattr(value, "timestamp"):
        try:
            return float(value.timestamp())
        except (OverflowError, OSError, ValueError):
            return 0.0
    try:
        return parse_ts(str(value))
    except ValueError:
        return 0.0


def headless_stale(checks, opened_at, updated_at,
                   now: float,
                   bound: float = LAG_BOUND_SECONDS) -> bool:
    """Whether a headless row's lag stands past the
    bound: the row names no head, and its standing
    evidence — the earliest readable moment it
    carries, its opening, a check fact's stamp, or
    the record's own stamp — stands older than the
    bound. The earliest moment is the measure: the
    head has had since the row's first standing
    movement to land, and movements landing since do
    not re-arm the wait. A row carrying no readable
    stamp at all — the bare ensure's birth, before
    any fact lands — carries no age and never reads
    stale: the cure fires on a proved age, never on
    a missing one."""
    facts = flatten_checks(checks) \
        if isinstance(checks, dict) else (checks or [])
    stamps = [
        _stamp_epoch(fact.get("updated_at"))
        for fact in facts
        if isinstance(fact, dict)
    ]
    stamps.append(_stamp_epoch(opened_at))
    stamps.append(_stamp_epoch(updated_at))
    readable = [stamp for stamp in stamps if stamp > 0.0]
    if not readable:
        return False
    return now - min(readable) > bound


def state_stale(runs, now: float,
                bound: float = LAG_BOUND_SECONDS) -> bool:
    """Whether a settled verdict's state lag stands
    past the bound: every judged run stands
    completed, and the settlement — the latest
    judged fact's stamp — stands older than the
    bound. The serve reads this only under a green
    verdict on a row still standing open: the
    landing's movement is the fact that lags, and a
    red standing open is ordinary (its cure is a
    hand's), so no state lag is judged for it here.
    A judged set carrying no readable stamp carries
    no settlement age and never reads stale."""
    if not runs:
        return False
    if any(run["state"] != "completed" for run in runs):
        return False
    stamps = [
        _stamp_epoch(run.get("updated_at")) for run in runs
    ]
    readable = [stamp for stamp in stamps if stamp > 0.0]
    if not readable:
        return False
    return now - max(readable) > bound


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


def _started_epoch(value):
    """One run's start as an epoch, or None where
    the record carries no readable start: the
    cluster rule places a run by its start, and a
    start is never fabricated — an unstamped run
    stands as its suite's only evidence, judged
    as it stands."""
    stamp = _stamp_epoch(value)
    return stamp if stamp > 0.0 else None


def _describe_run(fact: dict) -> str:
    """One judged run's identity, as the verdict
    names it — the file form's words (its
    ``_describe``): the check's name with its run
    and suite where the record carries them."""
    text = str(fact["name"])
    if fact.get("run_id") is not None:
        text += f" (run {fact['run_id']}"
        if fact.get("suite") is not None:
            text += f", suite {fact['suite']}"
        text += ")"
    elif fact.get("suite") is not None:
        text += f" (suite {fact['suite']})"
    return text


def pr_verdict(db, owner: str, name: str, number: int) -> dict:
    """One pull request's verdict, composed from its
    row in this layer: the per-run facts the write side
    lands on the row's ``checks`` (check name -> check
    suite -> the run's state, conclusion, updated_at,
    the head it ran on, its start, its suite, and its
    run id — the design's form: checks live on the pull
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

    The head's runs are judged by the cluster rule
    (GR #2593) — the same rule the file form judges
    by, imported from the core judge so the two
    forms agree by construction: per name, the
    newest cluster within a suite stands; across
    suites a settled failure dominates, the judged
    set carrying the failing and unsettled clusters
    with the settled-green clusters set aside in a
    contest the lines name; where no suite fails,
    the newest cluster across suites rules. The
    record holds one standing run per (name,
    suite) — the fold resolved each suite's
    recency at landing — so the composition judges
    the slots' standings: every standing run is
    judged, or set aside in a contest the lines
    name; none is dropped in silence, which is
    the file form's loss discipline in the stored
    shape. Before the fold carried the suite
    (GR #2593), this composition judged the
    name-keyed map entry by entry, and a settled
    failing run overwritten by name in the fold was
    absent from the set judged here — the
    divergence probe P5b (GR #2584) caught standing.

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
    and its draft and armed standings ride with them
    (GR #2884: the arming the write leg has landed
    since GR #2534, stated here so a desk's read of
    a pull request names its arming beside its
    verdict — in the answer and in ``fields``, the
    member the serve form carries), and the answer
    carries the standing output form's
    members beside them — ``status`` (PASS only on
    green), the judged checks' ``table``, ``reasons``
    (the failing runs' reasons as their facts state
    them, GR #2864), and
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
               p.opened_at, p.updated_at, p.draft, p.armed,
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
            "reasons": [],
            "fields": {"state": "unknown", "armed": None,
                       "draft": None},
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
            "name": str(fact.get("name") or ""),
            "state": str(fact.get("state", "")),
            "conclusion": fact.get("conclusion"),
            "updated_at": str(fact.get("updated_at", "")),
            "head_sha": str(fact.get("head_sha") or ""),
            "started_at": str(fact.get("started_at") or ""),
            "suite": fact.get("suite"),
            "run_id": fact.get("run_id"),
            "reason": fact.get("reason"),
        }
        for fact in flatten_checks(checks)
    ]
    carried.sort(key=lambda run: (
        run["name"], run["started_at"],
        str(run["suite"] if run["suite"] is not None else "")))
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
            "armed": row["armed"],
            "draft": row["draft"],
            # The row's own standing moments (GR
            # #2535): the lag judgement reads its
            # evidence off the answer, as the
            # staleness cure reads the carried runs —
            # the serve derives the lag from what the
            # composition already holds, never from a
            # second read of the row.
            "opened_at": _stamp_text(row["opened_at"]),
            "updated_at": _stamp_text(row["updated_at"]),
            "checks": carried,
            "pending": [],
            "failing": [],
            "reasons": [],
            "table": [],
            "fields": {"state": "unknown",
                       "pr_state": row["state"],
                       "armed": row["armed"],
                       "draft": row["draft"],
                       "merged": row["state"] == "merged"},
            "lines": [
                f"PR verify: no verdict derived for {ref} — "
                "its row names no head, so the checks it "
                "carries cannot be attributed to one."
            ],
        }
    head_runs = [
        run for run in carried
        if not run["head_sha"] or run["head_sha"] == head
    ]
    facts = [
        {
            "name": run["name"],
            "status": run["state"],
            "conclusion": run["conclusion"],
            "started": _started_epoch(run["started_at"]),
            "completed": _started_epoch(run["updated_at"]),
            "suite": run["suite"],
            "run_id": run["run_id"],
            "carried": run,
        }
        for run in head_runs
    ]
    kept, contests = _judge_clusters(facts)
    runs = [fact["carried"] for fact in kept]
    pending = [run["name"] for run in runs if run["state"] != "completed"]
    failing = [
        run["name"]
        for run in runs
        if run["state"] == "completed"
        and run["conclusion"] not in GREEN_CONCLUSIONS
    ]
    # The failing runs' reasons, as their facts state
    # them (GR #2864): a reason the run itself stated —
    # landed on its fact by the serve's cure from the
    # run's own annotations — rides the answer in the
    # member the watcher's serve form already prints,
    # so a housed job's red names the check that
    # failed, in its own words, beside the job's name.
    # A fact stating no reason contributes no entry:
    # the client names that check reason-unavailable,
    # and nothing here fabricates one.
    reasons = [
        {
            "name": run["name"],
            "conclusion": run["conclusion"],
            "reason": run["reason"],
        }
        for run in runs
        if run["state"] == "completed"
        and run["conclusion"] not in GREEN_CONCLUSIONS
        and isinstance(run.get("reason"), str)
        and run["reason"].strip()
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
    lines = [line]
    for contest in contests:
        judged = ", ".join(
            f"{_describe_run(fact['carried'])} "
            f"({fact['conclusion'] or fact['status']})"
            for fact in contest["judged"]
        )
        aside = ", ".join(
            f"{_describe_run(fact['carried'])} "
            f"({fact['conclusion'] or fact['status']})"
            for fact in contest["aside"]
        )
        lines.append(
            f"PR verify: '{contest['name']}' stands in more than "
            "one check suite on this head and the suites "
            f"disagree — the verdict judges {judged}; set aside: "
            f"{aside}. Where clusters disagree a failure "
            "dominates: the newest cluster alone never carries "
            "a name over a failure standing in another suite."
        )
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
        "armed": row["armed"],
        "draft": row["draft"],
        "checks": runs,
        "pending": pending,
        "failing": failing,
        "reasons": reasons,
        "table": table,
        "fields": {
            "state": verdict,
            "pr_state": row["state"],
            "armed": row["armed"],
            "draft": row["draft"],
            "merged": row["state"] == "merged",
            "checks": len(runs),
            "pending": len(pending),
            "failing": len(failing),
        },
        "lines": lines,
    }
