from __future__ import annotations
from ..flowstops import absence_lines, route_lines, stops_read
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from .doc_1 import ARTEFACTS, SEEDS, TOP_KEYS, _VARIANT_RE
from .duplicate_step_names import _duplicate_step_names
from .step import _step


def parse_declaration(
    text: str,
) -> tuple[list[dict] | None, list[str], tuple[str, ...]]:
    """(steps, problems, seeds) for one declaration's text:
    each step a dict in declaration order, every shape problem
    in plain words, and the run's seed artefacts (the standing
    seeds plus any the declaration's inputs: names). steps is
    None when the text cannot be read as a declaration at all."""
    scan = _subset_scan_problem(text, "flow", lambda line: _clip(line, 80))
    if scan:
        return None, [f"the declaration is not readable: {scan}"], ()
    problems: list[str] = []
    for name in _duplicate_step_names(text):
        problems.append(
            f"step {name!r} is declared more than once — each "
            "step may be declared once (the later declaration "
            "would silently replace the first)"
        )
    data = parse_routes(text)
    for key in data:
        if key not in TOP_KEYS:
            problems.append(
                f"the declaration names unknown key {key!r} — a "
                "flow declaration declares steps (and optionally "
                "inputs, its extra seed artefacts, and stops, "
                "its stop-routing table)"
            )
    seeds: list[str] = list(SEEDS)
    if "inputs" in data:
        raw_inputs = data["inputs"]
        if not isinstance(raw_inputs, list) or not all(
            isinstance(item, str) and item.strip() for item in raw_inputs
        ):
            problems.append(
                f"inputs is {raw_inputs!r} — write a list of "
                f"artefact names the run is seeded with (any "
                f"of: {', '.join(ARTEFACTS)})"
            )
        else:
            for item in raw_inputs:
                word = item.strip()
                if word not in ARTEFACTS:
                    problems.append(
                        f"inputs names artefact {word!r}, which "
                        f"is not one of the artefacts "
                        f"({', '.join(ARTEFACTS)})"
                    )
                elif word not in seeds:
                    seeds.append(word)
    raw_steps = data.get("steps")
    if raw_steps is None:
        problems.append(
            "the declaration declares no steps — a flow "
            "declaration names at least one step under steps:"
        )
        return None, problems, tuple(seeds)
    if not isinstance(raw_steps, dict):
        problems.append(
            f"steps is {raw_steps!r}, not a mapping of step "
            "name to its settings"
        )
        return None, problems, tuple(seeds)
    if not raw_steps:
        problems.append(
            "the declaration's steps: mapping is empty — a "
            "flow with no steps is not a flow; declare at "
            "least one step"
        )
        return None, problems, tuple(seeds)
    steps: list[dict] = []
    for name, spec in raw_steps.items():
        step = _step(str(name), spec, problems)
        if step is not None:
            steps.append(step)
    if not problems:
        # The stop half, judged with the steps it routes
        # (issue #749): a declared table's shape, drift and
        # coverage problems are the declaration's own.
        _routes, stop_problems = stops_read(text, steps)
        problems.extend(stop_problems)
    if problems:
        return None, problems, tuple(seeds)
    return steps, [], tuple(seeds)


def parse_experiment(text: str) -> tuple[dict | None, list[str]]:
    """(overrides, problems) for one experiment descriptor's
    text: {step name: variant name} in declaration order, or
    None with every shape problem in plain words."""
    scan = _subset_scan_problem(text, "experiment", lambda line: _clip(line, 80))
    if scan:
        return None, [f"the experiment descriptor is not readable: {scan}"]
    problems: list[str] = []
    data = parse_routes(text)
    for key in data:
        if key not in ("variants", "arms"):
            problems.append(
                f"the experiment descriptor names unknown key "
                f"{key!r} — an experiment descriptor names "
                "variants (its per-step variant selections) "
                "and arms (the gather step's implementation "
                "selections), and nothing else"
            )
    raw = data.get("variants")
    if raw is None and "arms" not in data:
        problems.append(
            "the experiment descriptor names no variants — "
            "write variants: with one line per step it "
            "re-words (step: variant), or arms: with the "
            "gather step's implementation it selects"
        )
        return None, problems
    if raw is not None and (not isinstance(raw, dict) or not raw):
        problems.append(
            f"variants is {raw!r}, not a mapping of step "
            "name to variant name — write one line per step, "
            "e.g. understand: terse"
        )
        return None, problems
    overrides: dict[str, str] = {}
    for name, variant in (raw or {}).items():
        if not isinstance(variant, str) or not _VARIANT_RE.match(variant.strip()):
            problems.append(
                f"the experiment selects variant {variant!r} "
                f"for step {name!r} — write a plain variant "
                "name (lowercase letters, digits, dashes), "
                "e.g. terse; the shipped variant is named shipped"
            )
        else:
            overrides[str(name)] = variant.strip()
    if problems:
        return None, problems
    return overrides, []


def parse_experiment_arms(text: str) -> tuple[dict, list[str]]:
    """(arms, problems) for one experiment descriptor's
    ``arms:`` mapping: {step name: arm name}, shape only —
    which steps carry arms and which arms the core ships is
    _apply_arms' judgement, over the parsed declaration. A
    descriptor with no arms: mapping selects no arm and is
    not a problem."""
    scan = _subset_scan_problem(text, "experiment", lambda line: _clip(line, 80))
    if scan:
        return {}, [f"the experiment descriptor is not readable: {scan}"]
    data = parse_routes(text)
    raw = data.get("arms")
    if raw is None:
        return {}, []
    if not isinstance(raw, dict) or not raw:
        return {}, [
            f"arms is {raw!r}, not a mapping of step name "
            "to arm name — write one line per step it "
            "re-implements, e.g. gather: agent"
        ]
    arms: dict[str, str] = {}
    problems: list[str] = []
    for name, arm in raw.items():
        if not isinstance(arm, str) or not _VARIANT_RE.match(arm.strip()):
            problems.append(
                f"the experiment selects arm {arm!r} for "
                f"step {name!r} — write a plain arm name "
                "(lowercase letters, digits, dashes), e.g. "
                "assembly or agent"
            )
        else:
            arms[str(name)] = arm.strip()
    return arms, problems
