from __future__ import annotations
from ..found import _content_line, _yaml_scalar, parse_routes
from .dispositions import _duplicate_stop_rows, step_outcomes
from .row import _row


def stops_read(
    text: str, steps: list[dict]
) -> tuple[dict | None, list[str]]:
    """(routes, problems) for one declaration's text and its
    parsed steps: routes is None when the declaration
    carries no stops table (the absence is the read's to
    name, not a defect), else a mapping of step name to
    outcome rows in declaration order, with every shape,
    drift and coverage problem in plain words. Coverage is
    judged over the enabled steps: every outcome one can
    return owes a row."""
    data = parse_routes(text)
    if "stops" not in data:
        return None, []
    problems: list[str] = []
    step_dupes, outcome_dupes = _duplicate_stop_rows(text)
    for name in step_dupes:
        problems.append(
            f"the stops table declares step {name!r} more "
            "than once — each step's rows stand under one "
            "entry (the later entry would silently replace "
            "the first)"
        )
    for pair in outcome_dupes:
        problems.append(
            f"the stops table declares the row for {pair} "
            "more than once — each stop has one row (the "
            "later row would silently replace the first)"
        )
    by_name = {step["name"]: step for step in steps}
    positions = {step["name"]: i for i, step in enumerate(steps)}
    raw = data.get("stops")
    if not isinstance(raw, dict):
        problems.append(
            f"stops is {raw!r}, not a mapping of step name "
            "to its outcome rows — write one entry per step, "
            "each naming a disposition per outcome the step "
            "can return"
        )
        return {}, problems
    if not raw:
        problems.append(
            "the stops table declares no rows — an empty "
            "table routes nothing; write one row per outcome "
            "the enabled steps can return, or drop the "
            "table and let the read name its absence"
        )
    routes: dict[str, dict] = {}
    for name, entry in raw.items():
        name = str(name)
        step = by_name.get(name)
        if step is None:
            problems.append(
                f"the stops table routes step {name!r}, "
                "which the declaration does not declare — "
                "the table routes the declaration's own "
                "steps; declare the step, or drop its rows"
            )
            continue
        if not isinstance(entry, dict):
            problems.append(
                f"the stops entry for step {name!r} is "
                f"{entry!r}, not a mapping of outcome to its "
                "row — write one row per outcome the step "
                f"can return ({', '.join(step_outcomes(step))})"
            )
            continue
        rows: dict[str, dict] = {}
        for outcome, raw_row in entry.items():
            outcome = str(outcome)
            if outcome not in step_outcomes(step):
                problems.append(
                    f"the stops table routes "
                    f"{name}/{outcome}, but step {name!r} "
                    f"cannot return outcome {outcome!r} — "
                    f"its outcomes are "
                    f"{', '.join(step_outcomes(step))} "
                    "(failed for every step; the verdict "
                    "outcomes belong to the prove step alone)"
                )
                continue
            row = _row(name, outcome, raw_row, by_name, positions, problems)
            if row is not None:
                rows[outcome] = row
        routes[name] = rows
    for step in steps:
        if not step["enabled"]:
            continue
        named = raw.get(step["name"]) if isinstance(raw, dict) else None
        named_outcomes = named if isinstance(named, dict) else {}
        for outcome in step_outcomes(step):
            if outcome not in named_outcomes:
                problems.append(
                    f"stop {step['name']}/{outcome} is "
                    "unrouted — the stops table carries no "
                    "row for it, and an unrouted stop is a "
                    "hang, not a disposition: add its row "
                    "(retry, re-enter naming an earlier "
                    "step, or park with its question, "
                    "recommendation, default and deadline)"
                )
    return routes, problems


def _row_word(row: dict) -> str:
    """One row's disposition in words, for the read's face."""
    if row["route"] == "retry":
        return "retry once"
    if row["route"] == "re-enter":
        return f"re-enter {row['step']}"
    return (
        f"park — question: {row['question']} "
        f"(recommendation: {row['recommendation']}; "
        f"default: {row['default']}; deadline: {row['deadline']})"
    )


def route_lines(routes: dict, steps: list[dict]) -> list[str]:
    """The standing table rendered: every row beside the
    stop it routes, in declaration order, and the built-in
    recurrence row named last — the same stop twice parks,
    and no declaration writes that row."""
    lines = [
        "stops: the routing table stands — every stop the "
        "enabled steps can return is routed:"
    ]
    for step in steps:
        rows = routes.get(step["name"]) or {}
        for outcome in step_outcomes(step):
            row = rows.get(outcome)
            if row is not None:
                lines.append(
                    f"  {step['name']}/{outcome} — {_row_word(row)}"
                )
    lines.append(
        "  and a stop that returns after its row's "
        "disposition is spent parks — the same stop twice "
        "parks; that row is built into the table, and no "
        "declaration writes it."
    )
    return lines


def absence_lines() -> list[str]:
    """The read's face for a declaration with no table: the
    absence is named, never passed over — the stops route
    by no table until one is declared."""
    return [
        "stops: no routing table declared — the declaration "
        "carries no stop half, so the stops its steps return "
        "route by no table. Declare stops: beside steps: to "
        "route them; in a declared table, an unrouted stop "
        "is a defect this check names."
    ]
