from __future__ import annotations
from ..found import _content_line, _yaml_scalar, parse_routes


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
