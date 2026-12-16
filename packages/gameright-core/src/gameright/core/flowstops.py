"""The flow declaration's stop half: the routing table
(issue #749).

The declaration (the flow check's module) names the steps;
this module names what happens when a step stops. A run
stops when a step returns an outcome the pipeline cannot
simply proceed past, and before this build the routing of
those stops lived in prose and in one hand-built loop: the
corrective re-entry (issue #611) is exactly one row of the
table this module makes data — prove's FAIL verdict routes
to one re-entry of implement — built by hand inside the
runner because the table did not exist.

The table stands beside the steps in the same declaration,
a top-level stops mapping of step name to outcome rows:

    stops:
      gather:
        failed: retry
      prove:
        fail:
          route: re-enter
          step: implement
        unproved:
          route: park
          question: ...
          recommendation: ...
          default: ...
          deadline: ...

**The outcome vocabulary is the run record's.** Every step
can return ``failed`` — the step could not complete, and
its product does not stand. The prove step (the step named
prove carrying a prove implementation, the one the prove
binding runs) can additionally return a verdict: ``fail``
(the step stands done and its verdict is FAIL — a harness
state is not a verdict, and the table keeps the two words
distinct) and ``unproved`` (done, and nothing was judged).
The remaining record states are not stops: done proceeds,
a prove PASS proceeds, skipped is a recorded absence the
plan already accounts for, and awaiting is the assignment
state mid-contract, completed by the same command's
deposit — none of them routes anywhere.

**The dispositions are three.** ``retry`` — run the step
once more; it carries no payload, because its bound is its
meaning. ``re-enter`` — re-enter a named step, declared
earlier than the row's own step (re-entry enters a step
that has already run; the corrective edit's row is prove
routing to implement). ``park`` — stop the run and put the
stop to a person, carrying all four of its parts: a
question, a recommendation, a default, and a deadline. A
park missing any part is not a park but a hang with better
manners, and the read refuses it.

**One row is built in and no declaration writes it: the
same stop twice parks.** A stop that returns after its
row's disposition is spent — the retry used, the re-entry
answered and the verdict still FAIL — parks, with the
stop itself as the question. The scar reading from the
prior art is heeded whole: a model never loops on its own
mistake.

**Coverage is the check's, and it is total over a declared
table.** When a declaration carries a table, every outcome
every enabled step can return must carry a row — an
unrouted stop is a defect the flow check names, not a hang
a run discovers. Rows drift the other way too, and drift
is named the same way: a row for a step the declaration
does not declare, or for an outcome the step cannot
return, refuses. A disabled step owes no rows (it returns
its recorded absence, not a stop); rows written for one
stand ready for its return. A declaration with no table
stands as it always has — the check names the absence on
its face, and the stops route by no table.

Prior art: Atlas ADE's conductor routes every stop its
board walk returns through a route file, rows matched
most-specific first, and its land and graph checks refuse
a route that has drifted from the stops the driver can
return. GameRight's improvements on the form: the rows
name steps and outcomes from the declaration's own
vocabulary rather than command strings, the coverage is
proved against the outcomes the steps can return by
construction, and the recurrence rule is a stated row of
the table rather than a property of the walker. ADE is
thanked in the credits page.

MCP classification: no command of its own — the table is
read by the flow check and the flow steps view, both
already classified read.
"""
from __future__ import annotations

from .found import _content_line, _yaml_scalar, parse_routes

# The dispositions a row may name, in the order the refusal
# lists them.
DISPOSITIONS = ("retry", "re-enter", "park")

# The outcome every step can return: the step could not
# complete, and its product does not stand.
STEP_OUTCOME = "failed"

# The verdict outcomes: the prove step stands done and its
# verdict is the outcome. FAIL routes (the corrective edit
# answers it); UNPROVED routes (nothing was judged).
VERDICT_OUTCOMES = ("fail", "unproved")

# The implementations whose step returns verdicts: the
# prove binding runs the step named prove carrying one of
# these, and no other step's entry carries an outcome.
VERDICT_IMPLS = ("prove-cases", "prove-umbrella")
VERDICT_STEP = "prove"

# A park's four parts, all owed: the question put to the
# person, the recommendation that travels with it, the
# default that stands if no answer comes, and the deadline
# the answer is owed by.
PARK_KEYS = ("question", "recommendation", "default", "deadline")

# The keys each disposition's row may carry beside route:.
_ROUTE_KEYS = {
    "retry": (),
    "re-enter": ("step",),
    "park": PARK_KEYS,
}


def step_outcomes(step: dict) -> tuple[str, ...]:
    """The stop outcomes one declared step can return: the
    failure outcome for every step, plus the verdict
    outcomes for the prove step — the step named prove
    carrying a prove implementation, the one the prove
    binding runs."""
    outcomes = [STEP_OUTCOME]
    if step["name"] == VERDICT_STEP and step["impl"] in VERDICT_IMPLS:
        outcomes.extend(VERDICT_OUTCOMES)
    return tuple(outcomes)


def _duplicate_stop_rows(text: str) -> tuple[list[str], list[str]]:
    """(step names declared twice under the stops section,
    outcome names declared twice under one step), each once,
    in declaration order. The routes parser builds a
    mapping, so a repeated name silently overwrites its
    first row — the one shape the parser cannot report (the
    flow check's duplicate-step scan is the same scan for
    the steps section). Step names are the keys at the
    section's shallowest indent; outcome names are the keys
    at the next indent down within one step's block; a row's
    payload keys sit deeper and are not outcomes."""
    step_dupes: list[str] = []
    outcome_dupes: list[str] = []
    in_section = False
    section_indent = 0
    step_indent: int | None = None
    outcome_indent: int | None = None
    current_step: str | None = None
    seen_steps: set[str] = set()
    seen_outcomes: set[str] = set()
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if stripped == "-" or stripped.startswith("- "):
            continue
        key, sep, _value = stripped.partition(":")
        if not sep:
            continue
        if not in_section:
            if indent == 0 and _yaml_scalar(key) == "stops":
                in_section = True
                section_indent = indent
            continue
        if indent <= section_indent:
            break
        if step_indent is None:
            step_indent = indent
        if indent == step_indent:
            name = _yaml_scalar(key)
            if name in seen_steps and name not in step_dupes:
                step_dupes.append(name)
            seen_steps.add(name)
            current_step = name
            seen_outcomes = set()
            outcome_indent = None
            continue
        if outcome_indent is None:
            outcome_indent = indent
        if indent == outcome_indent and current_step is not None:
            outcome = _yaml_scalar(key)
            if outcome in seen_outcomes:
                pair = f"{current_step}/{outcome}"
                if pair not in outcome_dupes:
                    outcome_dupes.append(pair)
            seen_outcomes.add(outcome)
    return step_dupes, outcome_dupes


def _row(
    step_name: str,
    outcome: str,
    raw: object,
    by_name: dict[str, dict],
    positions: dict[str, int],
    problems: list[str],
) -> dict | None:
    """One row, validated, or None (problems named). A row
    is a bare disposition word (only a payload-free
    disposition can stand so) or a mapping naming its
    route and exactly its disposition's payload keys."""
    where = f"the stops row for {step_name}/{outcome}"
    if isinstance(raw, str):
        if not raw.strip():
            problems.append(
                f"{where} is empty — name its disposition "
                f"(one of: {', '.join(DISPOSITIONS)})"
            )
            return None
        spec: dict = {"route": raw.strip()}
    elif isinstance(raw, dict):
        spec = raw
    else:
        problems.append(
            f"{where} is {raw!r} — write the disposition as "
            "one word (retry) or as a mapping naming route: "
            "and the payload its disposition carries"
        )
        return None
    route = spec.get("route")
    if route is None:
        problems.append(
            f"{where} names no route — write route: "
            f"{' | '.join(DISPOSITIONS)} (retry runs the "
            "step once more, re-enter re-enters an earlier "
            "step, park puts the stop to a person)"
        )
        return None
    if not isinstance(route, str) or route.strip() not in DISPOSITIONS:
        problems.append(
            f"{where} sets route to {route!r}, which is not "
            f"a disposition (the dispositions are "
            f"{', '.join(DISPOSITIONS)})"
        )
        return None
    route = route.strip()
    extra = [str(key) for key in spec if key != "route" and key not in _ROUTE_KEYS[route]]
    if extra:
        problems.append(
            f"{where} routes to {route} but also sets "
            f"{', '.join(extra)} — a {route} row carries "
            + (
                "no payload: the disposition is the whole row"
                if route == "retry"
                else f"only {', '.join(_ROUTE_KEYS[route])} beside route:"
            )
        )
        return None
    if route == "retry":
        return {"route": "retry"}
    if route == "re-enter":
        target = spec.get("step")
        if target is None:
            problems.append(
                f"{where} routes to re-enter but names no "
                "step — write step: with the step the run "
                "re-enters (the corrective edit's row names "
                "implement)"
            )
            return None
        if not isinstance(target, str) or target.strip() not in by_name:
            problems.append(
                f"{where} re-enters step {target!r}, which "
                "the declaration does not declare — a "
                "re-entry enters one of the declared steps"
            )
            return None
        target = target.strip()
        if target == step_name:
            problems.append(
                f"{where} re-enters its own step — running "
                "the step again is retry's shape; route to "
                "retry, or name the earlier step the run "
                "re-enters"
            )
            return None
        if positions[target] >= positions[step_name]:
            problems.append(
                f"{where} re-enters step {target!r}, which "
                "the declaration names after "
                f"{step_name!r} — re-entry enters a step "
                "that has already run: name a step declared "
                "above this one"
            )
            return None
        return {"route": "re-enter", "step": target}
    row: dict = {"route": "park"}
    complete = True
    for key in PARK_KEYS:
        value = spec.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(
                f"{where} routes to park but names no "
                f"{key} — a park carries all four parts: a "
                "question (what the person is asked), a "
                "recommendation (what the table advises), a "
                "default (what stands if no answer comes) "
                "and a deadline (when the answer is owed "
                "by); a park missing a part is a hang with "
                "better manners"
            )
            complete = False
        else:
            row[key] = value.strip()
    return row if complete else None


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
