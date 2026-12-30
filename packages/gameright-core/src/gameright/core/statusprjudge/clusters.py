from __future__ import annotations
from ..watchverdict import GREEN_CONCLUSIONS


def _settled(fact: dict) -> bool:
    return fact["status"] == "completed"


def _failing(fact: dict) -> bool:
    return _settled(fact) and fact["conclusion"] not in GREEN_CONCLUSIONS


def _superseded(fact: dict, facts: list[dict]) -> bool:
    """Whether a completed run's standing is
    displaced by a successor (GR #2923): a run of
    the same name that started after this run's
    completion. The successor speaks for the
    name from its start, whatever it settles to —
    the completed run it succeeds no longer stands
    as the name's word. Runs that started before
    this run completed are concurrent, not
    successive — two events off one push, issue
    #865's case — and displace nothing; a candidate
    whose start stands at the completion's own
    instant shows no succession either (the cured
    record's shape, GR #2593, normalizes a fact's
    stamps to one instant, so equality is that
    shape's ordinary standing, and #865's dominance
    holds over it). A run
    carrying no readable completion, or a candidate
    successor carrying no readable start, displaces
    and is displaced by nothing on that leg: a
    stamp the read cannot carry sorts as no stamp,
    as it does everywhere in this derivation."""
    if not _settled(fact):
        return False
    completed = fact.get("completed")
    if completed is None:
        return False
    for other in facts:
        if other is fact or other["name"] != fact["name"]:
            continue
        started = other.get("started")
        if started is not None and started > completed:
            return True
    return False


def _judge_clusters(
    facts: list[dict],
) -> tuple[list[dict], list[dict]]:
    """(kept runs, contests) over one read's facts.

    A completed run superseded by a successor — a
    run of the same name that started after its
    completion (GR #2923) — drops before any
    clustering: its successor represents it, so it
    is no loss and no contest. What remains is
    chosen per name in two steps.
    Within one check suite, the newest cluster rules
    as it always has: every run standing at the
    suite's latest ``started_at`` for that name, so a
    re-run inside a suite supersedes and duplicate
    names in one second are each read. Across suites
    the newest cluster alone is never the rule when
    the suites disagree (issue #865): one head can
    carry two Actions runs under different events —
    a push run and a pull_request run on the same
    commit — and the read carries no event field, so
    where one suite's standing run for a name stands
    settled and failing and another's stands green,
    the failure dominates and the green run is set
    aside, named in the contest. Where no suite
    fails, the newest cluster across suites rules as
    before; an unsettled suite beside a failure is
    judged beside it, so the head reads as a wait,
    never green over either."""
    facts = [
        fact for fact in facts if not _superseded(fact, facts)
    ]
    by_name: dict[str, list[dict]] = {}
    for fact in facts:
        by_name.setdefault(fact["name"], []).append(fact)
    kept: list[dict] = []
    contests: list[dict] = []
    for name in sorted(by_name):
        groups: dict[object, list[dict]] = {}
        for fact in by_name[name]:
            groups.setdefault(fact.get("suite"), []).append(fact)
        standings: list[list[dict]] = []
        for group in groups.values():
            latest = None
            for fact in group:
                if fact["started"] is not None and (
                    latest is None or fact["started"] > latest
                ):
                    latest = fact["started"]
            standings.append(
                [fact for fact in group if fact["started"] == latest]
            )
        if len(standings) == 1:
            kept.extend(standings[0])
            continue
        failing_idx = {
            i for i, s in enumerate(standings) if any(_failing(f) for f in s)
        }
        unsettled_idx = {
            i
            for i, s in enumerate(standings)
            if any(not _settled(f) for f in s)
        }
        if failing_idx:
            judged = [
                fact
                for i, s in enumerate(standings)
                if i in failing_idx or i in unsettled_idx
                for fact in s
            ]
            aside = [
                fact
                for i, s in enumerate(standings)
                if i not in failing_idx and i not in unsettled_idx
                for fact in s
            ]
            kept.extend(judged)
            if aside:
                contests.append(
                    {"name": name, "judged": judged, "aside": aside}
                )
            continue
        latest = None
        for s in standings:
            for fact in s:
                if fact["started"] is not None and (
                    latest is None or fact["started"] > latest
                ):
                    latest = fact["started"]
        kept.extend(
            fact
            for s in standings
            for fact in s
            if fact["started"] == latest
        )
    return kept, contests
