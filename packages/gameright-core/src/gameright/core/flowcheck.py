"""The flow declaration and its coherence read (issue #552, S1).

The GUIP job cycle (docs/job-cycle.md, #544) began as prose an
agent reads. This programme makes its steps data (the Author's
design, adopted 2026-12-14): a tree declares its pipeline in
``design/flow.yaml`` — each step's identity, kind, language and
artefact contract — and ``gameright flow check`` reads the
declaration and refuses an incoherent one in plain words BEFORE
anything runs. ``gameright flow steps`` renders the same read
as the pipeline view. Slice S1 declares and checks; it runs no
step (the language store is S2, the G arms S3, the U/I runners
S4, the P binding S5).

The declaration is written in the routes subset (no YAML
library enters core), a sibling of design/landing.yaml and
design/prove_rules.yaml in the same grammar and refusal
dialect. One top-level mapping, ``steps:``, in declaration
order — that order is the run order:

    steps:
      gather:
        kind: harness          # harness | agent | command
        impl: assembly         # harness only: the registered
                               # implementation
        language: flow/gather-assembly   # optional for harness
      understand:
        kind: agent
        language: flow/understand        # required for agent
        needs: [packet, task]
        produces: [approach]
      implement:
        kind: agent
        language: flow/implement
        needs: [task, approach]
        produces: [diff]
      prove:
        kind: harness
        impl: prove-cases
        needs: [diff]
        produces: [verdicts]

A step entry names exactly: **kind** (``harness`` — a
registered implementation; ``agent`` — an agent session driven
by its language; ``command`` — a declared command line, its
``run:``, admitted as data the way landing-check admits its
entries), **impl** (harness steps only, required there: one of
REGISTERED_IMPLS — a harness step needs a registered
implementation, and that asymmetry stands on the declaration's
face), **language** (a reference into the language store:
required for agent steps, optional for harness steps, never
for command steps), **variant** (only beside a language: names
the variant file, §2 of the design — ``terse`` resolves
``flow/understand-terse``; the un-suffixed file is the shipped
variant, and ``variant: shipped`` names it), **owner**
(``harness`` | ``project`` — whose step this is; see below),
**needs** / **produces** (the artefact contract with the
step's neighbours, over the closed vocabulary ARTEFACTS),
**enabled** (false = the step does not run, and the read says
so by name — a skipped step is a recorded fact, never a silent
absence), and **why** (free text: the place a toggle's reason
lives).

**Project steps are first-class** (the Author's direction,
2026-12-14): a project routes its own steps into the pipeline
beside the harness's — DepthDriver's issue triage, a repo's
PR closing policies, today prose disciplines — as ordinary
data in the same declaration, under the same contract and the
same coherence rules. Ownership is visible, not structural:
a step declares ``owner: project`` (or ``harness``); undeclared,
ownership derives from the name — the four shipped steps
(gather, understand, implement, prove) are the harness's,
every other name is the project's — and the read names each
step's owner on its line, so a pipeline's provenance is legible
at a glance. DepthDriver's declaration is the named first
consumer.

Two standing seeds open every run: ``task`` (the work the run
exists for) and ``record`` (the kept record the harness itself
maintains as facts land). A declaration may seed more with a
top-level ``inputs:`` list. A harness step whose impl carries
a default contract (assembly produces the packet; the prove
implementations take the diff and produce the verdicts) may
omit the matching needs/produces — a declared value replaces
the default; steps of any other kind declare their whole
contract.

Coherence, checked before anything runs (design §1): every
artefact has at most one producer among the declared steps,
and every enabled step's needs are satisfied by the seeds
plus the produces of enabled earlier steps. One refinement
carries the design's named legal combinations: the shipped
steps' contracts tolerate a recorded absence for their context
artefact — understand may take ``packet`` as none when gather
is off (its input is then the task alone), implement may take
``approach`` as none when understand is off, prove may take
``diff`` as none when implement is off (a baseline capture
over an unchanged tree). The read records each such absence
by name (``packet: none (gather off)``). A step outside the
shipped four holds no registered tolerance: its needs must be
met by seeds or enabled producers, so a custom step needing
``approach`` with understand off and no seeded approach is
refused, naming the step, the artefact, and what would
satisfy it. Declaration order is run order, so a need only a
later step produces is refused the same way.

A step's language reference resolves in two homes, in order:
the tree's own ``design/<ref>.md`` (the declaration's home —
the store the design's S2 fallback names), then the bundled
skills store in core's package data (``data/skills/<ref>.md``
— the #543 store). A reference that resolves in neither is
refused, naming the reference and both homes.

S2 (this slice) makes the bundled home real for the shipped
steps: their languages stand in the store as skills —
``flow-gather-assembly``, ``flow-gather-agent``,
``flow-understand``, ``flow-implement``, ``flow-prove``, plus
the terse variants the design names
(``flow-understand-terse``, ``flow-gather-agent-terse``) — so
the shipped pipeline's declaration resolves against a bare
tree. The store is flat (one file per skill, its name the
file's stem — ``oversized-files`` is the shape), so the
bundled step languages carry the flat form ``flow-<step>``;
the design's ``flow/<step>`` wording names the same citizens
in the tree's design home, where a project's own file may
stand at ``design/<ref>.md`` under either shape of name. A
language file states wording only: the contract (kind,
needs, produces) lives in the declaration, and nothing in a
language file's text can move it — that separation is what
makes a variant delta a measurement rather than a rewiring.

An **experiment descriptor** (``--experiment PATH``) selects
variants per step without editing the declaration — the
design §2/§5 selection rule, and the benchmark arm's data
form. The descriptor is a routes-subset file whose mapping
``variants:`` names a variant per step; the descriptor wins
over a step's declared variant, the read names every
selection it applied, and a descriptor naming an unknown
step, a step with no language, or a malformed variant
refuses in plain words before anything is judged. S3 adds
the descriptor's second mapping, ``arms:``: the gather
step's implementation selected per experiment (``assembly``
or ``agent`` — the two core G arms), applied over the
declaration's own form of the step before the variant
selections, and named on the read the same way. The arm
flip changes the step's driver, never its contract: needs
and produces stand as declared (the assembly default the
step may have leaned on is already material in the parsed
step), and a step carrying its own gather language keeps it
— the shipped language is supplied only where the step
carried one of the shipped gather languages or none. The
local gather-pick arm is named and refused: a stretch item,
designed for, not built in the core.

The declaration's stop half (issue #749) stands beside the
steps as data: an optional top-level ``stops:`` routing
table mapping each (step, outcome) to a disposition —
retry once, re-enter an earlier step, or park with a
question carrying a recommendation, a default and a
deadline. Its vocabulary, validation, coverage judgement
and rendering live in the flowstops module beside this
one; the parse judges a declared table with the steps
(shape, drift, and total coverage over the enabled steps —
an unrouted stop is a defect of the declaration, not a
hang a run discovers), and the read renders the standing
table, or names its absence. The one hand-built row the
table now expresses is the corrective re-entry (issue
#611): prove's FAIL verdict routes to implement's
re-entry, bounded to one, and a stop that returns after
its disposition is spent parks — the table's built-in
row, which no declaration writes.

The read's state is one of ``coherent`` (PASS), ``defective``
(shape or coherence problems, all named → FAIL; nothing runs
over a defective declaration), and ``unverified`` (no
declaration anywhere, or one that cannot be read → FAIL in
plain words) — never a vacuous PASS over a pipeline the read
did not read. Provenance rides on the verdict's face: the
declaration's path, the tree, the read instant. The read
writes nothing and runs no step.

MCP classification (see ``gameright.core.mcp.ACCESS``): both
flow commands are **read** — they read one declaration file
and execute nothing.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from .flowstops import absence_lines, route_lines, stops_read
from .found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from .statuspacket import _iso
from .doclayout import tree_path

FLOW_REL = "design/flow.yaml"

STEP_KINDS = ("harness", "agent", "command")
ARTEFACTS = ("task", "packet", "approach", "diff", "verdicts", "record")
STEP_KEYS = (
    "kind", "impl", "language", "variant", "owner", "run",
    "needs", "produces", "enabled", "why",
)
TOP_KEYS = ("steps", "inputs", "stops")
OWNERS = ("harness", "project")

# The steps the harness itself ships: their names carry the
# harness's ownership by default, and their contracts carry
# the registered none-tolerances below.
SHIPPED_STEPS = ("gather", "understand", "implement", "prove")

# The registered harness implementations a declaration may
# name at S1: assembly (the deterministic G, S3 binds it),
# prove-cases (#545's runner) and prove-umbrella (its interim
# binding) for P (S5 binds both). Registration is the one
# asymmetry the declaration carries on its face: agent and
# command steps are addable by declaration alone, a harness
# step needs its implementation registered here first.
REGISTERED_IMPLS = ("assembly", "prove-cases", "prove-umbrella")

# Default contracts for the registered implementations: the
# artefact flow its name already promises. A step declaring
# its own needs/produces replaces the matching half.
IMPL_CONTRACTS: dict[str, dict[str, tuple[str, ...]]] = {
    "assembly": {"produces": ("packet",)},
    "prove-cases": {"needs": ("diff",), "produces": ("verdicts",)},
    "prove-umbrella": {"needs": ("diff",), "produces": ("verdicts",)},
}

# The shipped steps' registered none-tolerances (design §1's
# named legal combinations): step -> the artefacts it may
# take as a recorded none when their producer is disabled.
NONE_TOLERANCES: dict[str, tuple[str, ...]] = {
    "understand": ("packet",),
    "implement": ("approach",),
    "prove": ("diff",),
}

# The standing seeds every run opens with.
SEEDS = ("task", "record")

# The gather step's core implementations (design §3): the
# arms an experiment descriptor may select. The contract
# admits a third — the local gather-pick — as a stretch
# item, designed for and unbuilt; _apply_arms names it.
GATHER_ARMS = ("assembly", "agent")
_ARM_LANGUAGES = {
    "assembly": "flow-gather-assembly",
    "agent": "flow-gather-agent",
}
# The shipped gather languages, in both homes' shapes (the
# bundled store's flat flow-<step> and the design's
# flow/<step>): an arm flip replaces one of these with the
# selected arm's shipped language, and leaves a step's own
# language standing.
GATHER_LANGUAGES = (
    "flow-gather-assembly", "flow/gather-assembly",
    "flow-gather-agent", "flow/gather-agent",
)

_VARIANT_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")


# ---------------------------------------------------------------------------
# the parse — pure over the declaration's text.
# ---------------------------------------------------------------------------


def _duplicate_step_names(text: str) -> list[str]:
    """Step names declared twice under ``steps:``, or [].

    parse_routes builds a mapping, so a repeated step name
    silently overwrites its first declaration — the one shape
    the parser cannot report (found._duplicate_file_type_names
    is the same scan for routes' file_types). The step names
    are the keys at the section's shallowest indent."""
    names: list[str] = []
    in_section = False
    section_indent = 0
    step_indent: int | None = None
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
            if indent == 0 and _yaml_scalar(key) == "steps":
                in_section = True
                section_indent = indent
            continue
        if indent <= section_indent:
            break
        if step_indent is None:
            step_indent = indent
        if indent == step_indent:
            names.append(_yaml_scalar(key))
    seen: set[str] = set()
    dupes: list[str] = []
    for name in names:
        if name in seen and name not in dupes:
            dupes.append(name)
        seen.add(name)
    return dupes


def _artefact_list(
    name: str, key: str, spec: dict, problems: list[str]
) -> tuple[str, ...]:
    """One step's needs/produces list, validated against the
    closed artefact vocabulary; problems appended in words."""
    if key not in spec:
        return ()
    raw = spec[key]
    if not isinstance(raw, list) or not all(
        isinstance(item, str) and item.strip() for item in raw
    ):
        problems.append(
            f"step {name!r} sets {key} to {raw!r} — write a list "
            f"of artefact names (any of: {', '.join(ARTEFACTS)}), "
            f"e.g. {key}: [task]"
        )
        return ()
    items: list[str] = []
    for item in raw:
        word = item.strip()
        if word not in ARTEFACTS:
            problems.append(
                f"step {name!r} names artefact {word!r} in its "
                f"{key}, which is not one of the artefacts "
                f"({', '.join(ARTEFACTS)})"
            )
        elif word in items:
            problems.append(
                f"step {name!r} names artefact {word!r} twice "
                f"in its {key} — name each artefact once"
            )
        else:
            items.append(word)
    return tuple(items)


def _step(name: str, spec: object, problems: list[str]) -> dict | None:
    """One step's entry, validated, or None (problems named)."""
    if not isinstance(spec, dict):
        problems.append(
            f"step {name!r} is {spec!r}, not a mapping of "
            "settings — write it as a mapping naming at least "
            "its kind (kind, and its kind's settings: impl / "
            "language / run, needs, produces)"
        )
        return None
    for key in spec:
        if key not in STEP_KEYS:
            problems.append(
                f"step {name!r} declares {key!r}, which is not "
                f"a flow setting (the settings are "
                f"{', '.join(STEP_KEYS)})"
            )
    kind = spec.get("kind")
    if kind is None:
        problems.append(
            f"step {name!r} names no kind — write kind: "
            f"{' | '.join(STEP_KINDS)} (harness runs a "
            "registered implementation, agent runs a session "
            "driven by its language, command runs a declared "
            "command line)"
        )
        return None
    if kind not in STEP_KINDS:
        problems.append(
            f"step {name!r} sets kind to {kind!r}, which is "
            f"not a step kind (the kinds are "
            f"{', '.join(STEP_KINDS)})"
        )
        return None
    step: dict = {
        "name": name, "kind": kind, "impl": None, "language": None,
        "variant": None, "owner": None, "run": None, "needs": (),
        "produces": (), "enabled": True, "why": None,
    }
    owner = spec.get("owner")
    if owner is not None and owner not in OWNERS:
        problems.append(
            f"step {name!r} sets owner to {owner!r}, which is "
            f"not an owner (the owners are {', '.join(OWNERS)}: "
            "harness for the harness's own steps, project for "
            "the project's steps routed into the pipeline)"
        )
    step["owner"] = (
        owner if owner in OWNERS
        else "harness" if name in SHIPPED_STEPS
        else "project"
    )
    impl = spec.get("impl")
    if kind == "harness":
        if impl is None:
            problems.append(
                f"step {name!r} is a harness step but names no "
                "impl — a harness step runs a registered "
                f"implementation (one of: "
                f"{', '.join(REGISTERED_IMPLS)})"
            )
        elif impl not in REGISTERED_IMPLS:
            problems.append(
                f"step {name!r} names impl {impl!r}, which is "
                f"not a registered implementation (the "
                f"registered implementations are "
                f"{', '.join(REGISTERED_IMPLS)}); a harness "
                "step is addable only once its implementation "
                "is registered"
            )
        step["impl"] = impl
    elif impl is not None:
        problems.append(
            f"step {name!r} is a {kind} step but declares "
            f"impl {impl!r} — impl names a harness "
            "implementation; a step of this kind carries no impl"
        )
    language = spec.get("language")
    if kind == "agent" and language is None:
        problems.append(
            f"step {name!r} is an agent step but names no "
            "language — an agent step is driven by its "
            "language: write language: flow/<step> (its file "
            "in the language store)"
        )
    if kind == "command" and language is not None:
        problems.append(
            f"step {name!r} is a command step but declares "
            f"language {language!r} — a command step's "
            "behaviour is its run: line; language belongs to "
            "agent and harness steps"
        )
    if language is not None:
        if not isinstance(language, str) or not language.strip():
            problems.append(
                f"step {name!r} sets language to {language!r} "
                "— write the reference as one name, e.g. "
                "language: flow/understand"
            )
            language = None
        step["language"] = (
            language.strip() if isinstance(language, str) else None
        )
    variant = spec.get("variant")
    if variant is not None:
        if language is None:
            problems.append(
                f"step {name!r} declares variant {variant!r} "
                "but no language — a variant selects among a "
                "language's files; name the language first"
            )
        elif not isinstance(variant, str) or not _VARIANT_RE.match(variant.strip()):
            problems.append(
                f"step {name!r} sets variant to {variant!r} — "
                "write a plain variant name (lowercase letters, "
                "digits, dashes), e.g. variant: terse; the "
                "shipped variant is named shipped"
            )
        step["variant"] = (
            variant.strip() if isinstance(variant, str) else None
        )
    run = spec.get("run")
    if kind == "command":
        if not isinstance(run, str) or not run.strip():
            problems.append(
                f"step {name!r} is a command step but names "
                "no run: line — write the command line it "
                "runs, e.g. run: gameright status landing-check"
            )
        step["run"] = run.strip() if isinstance(run, str) else None
    elif run is not None:
        problems.append(
            f"step {name!r} is a {kind} step but declares "
            f"run: {run!r} — run: belongs to command steps"
        )
    if "enabled" in spec:
        raw_enabled = str(spec["enabled"]).strip().lower()
        if raw_enabled not in ("true", "false"):
            problems.append(
                f"step {name!r} sets enabled to "
                f"{spec['enabled']!r} — write true or false"
            )
        step["enabled"] = raw_enabled == "true"
    if "why" in spec:
        if not isinstance(spec["why"], str):
            problems.append(
                f"step {name!r} sets why to {spec['why']!r} — "
                "write the reason as plain text"
            )
        step["why"] = spec["why"] if isinstance(spec["why"], str) else None
    needs = _artefact_list(name, "needs", spec, problems)
    produces = _artefact_list(name, "produces", spec, problems)
    defaults = IMPL_CONTRACTS.get(step["impl"] or "", {})
    step["needs"] = needs if "needs" in spec else tuple(defaults.get("needs", ()))
    step["produces"] = (
        produces if "produces" in spec else tuple(defaults.get("produces", ()))
    )
    return step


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


def _apply_experiment(
    steps: list[dict], overrides: dict
) -> tuple[list[str], list[str]]:
    """(problems, applied lines) for an experiment descriptor's
    variant selections applied over a parsed declaration: the
    descriptor wins over a step's declared variant (selection
    without editing the declaration is its whole purpose), and
    each applied selection is recorded as a line for the
    read's face."""
    problems: list[str] = []
    lines: list[str] = []
    by_name = {step["name"]: step for step in steps}
    for name, variant in overrides.items():
        step = by_name.get(name)
        if step is None:
            problems.append(
                f"the experiment selects variant {variant!r} "
                f"for step {name!r}, which the declaration "
                "does not declare — an experiment re-words "
                "the steps a declaration names; declare the "
                "step, or drop the selection"
            )
            continue
        if not step["language"]:
            problems.append(
                f"the experiment selects variant {variant!r} "
                f"for step {name!r}, which carries no "
                "language — a variant selects among a "
                "language's files; give the step a language, "
                "or drop the selection"
            )
            continue
        declared = step["variant"]
        step["variant"] = variant
        lines.append(
            f"  {name}: variant {variant!r} (the declaration "
            f"named {declared!r})" if declared else
            f"  {name}: variant {variant!r} (the declaration "
            "named none)"
        )
    return problems, lines


def _step_form(step: dict) -> str:
    """One step's driver in words, for the arm read: what the
    declaration itself made of the step."""
    if step["kind"] == "harness":
        return f"harness step, impl {step['impl']}"
    if step["kind"] == "agent":
        return "agent step"
    return "command step"


def _apply_arms(
    steps: list[dict], arms: dict
) -> tuple[list[str], list[str]]:
    """(problems, applied lines) for an experiment
    descriptor's arm selections: the gather step's
    implementation flipped to the selected core arm. The
    flip rewrites the step's driver (kind, impl, and the
    shipped language where the step carried a shipped gather
    language or none) and nothing else — the contract the
    declaration wrote stands, which is what makes an arm
    delta a measurement rather than a rewiring."""
    problems: list[str] = []
    lines: list[str] = []
    by_name = {step["name"]: step for step in steps}
    for name, arm in arms.items():
        if name != "gather":
            problems.append(
                f"the experiment selects arm {arm!r} for "
                f"step {name!r} — arms belong to the gather "
                "step alone: the G step's implementations "
                "are the experiment's arm dimension, and no "
                "other step has arms to select"
            )
            continue
        step = by_name.get("gather")
        if step is None:
            problems.append(
                f"the experiment selects arm {arm!r} for "
                "step 'gather', which the declaration does "
                "not declare — an experiment re-implements "
                "the steps a declaration names; declare the "
                "gather step, or drop the selection"
            )
            continue
        if arm == "pick":
            problems.append(
                "the experiment selects arm 'pick' for step "
                "'gather' — the local gather-pick arm is a "
                "stretch item, designed for but not built "
                "in the core; the core ships two G arms "
                "(assembly, agent), and a descriptor cannot "
                "select what the core does not ship"
            )
            continue
        if arm not in GATHER_ARMS:
            problems.append(
                f"the experiment selects arm {arm!r} for "
                "step 'gather', which is not a G arm (the "
                "core's G arms are assembly and agent)"
            )
            continue
        form = _step_form(step)
        if arm == "assembly":
            step["kind"] = "harness"
            step["impl"] = "assembly"
        else:
            step["kind"] = "agent"
            step["impl"] = None
        if step["language"] and step["language"] not in GATHER_LANGUAGES:
            lines.append(
                f"  gather: arm {arm!r} (the declaration's "
                f"form: {form}; the step's own language "
                f"{step['language']!r} stands)"
            )
        else:
            step["language"] = _ARM_LANGUAGES[arm]
            lines.append(
                f"  gather: arm {arm!r} (the declaration's "
                f"form: {form})"
            )
    return problems, lines


# ---------------------------------------------------------------------------
# language resolution and coherence — the reads over the parse.
# ---------------------------------------------------------------------------


def _language_homes(root: Path, ref: str) -> list[Path]:
    """The files a language reference resolves against, in
    order: the tree's own design home, then core's bundled
    skills store (the #543 store, once it lands)."""
    return [
        tree_path(root, 'design') / f"{ref}.md",
        Path(__file__).parent / "data" / "skills" / f"{ref}.md",
    ]


def language_ref(step: dict) -> str | None:
    """The file reference a step's language + variant names,
    or None when the step carries no language. The shipped
    variant is the un-suffixed file; any other variant is the
    suffixed sibling (design §2)."""
    language = step["language"]
    if not language:
        return None
    variant = step["variant"]
    if variant and variant != "shipped":
        return f"{language}-{variant}"
    return language


def _language_problems(root: Path, steps: list[dict]) -> list[str]:
    problems: list[str] = []
    for step in steps:
        ref = language_ref(step)
        if ref is None:
            continue
        homes = _language_homes(root, ref)
        if not any(home.is_file() for home in homes):
            variant_note = (
                f" (variant {step['variant']!r})" if step["variant"] else ""
            )
            problems.append(
                f"step {step['name']!r} names language "
                f"{step['language']!r}{variant_note}, which "
                f"resolves in neither home: no design/{ref}.md "
                "in this tree and no "
                f"{ref}.md in the bundled skills store — write "
                "the language file, or name the language the "
                "step actually carries"
            )
    return problems


def _coherence(
    steps: list[dict], seeds: tuple[str, ...]
) -> tuple[list[str], list[dict]]:
    """(problems, plan) for a parsed declaration: every
    coherence problem in plain words, and the assembled plan —
    one entry per step, in order: {step, sources} for enabled
    steps (each need beside its source: a seed, an earlier
    step, or a recorded none), {step, skipped} for disabled
    ones. Ownership plays no part here: harness and project
    steps are judged by the one contract."""
    problems: list[str] = []
    producers: dict[str, str] = {}
    for step in steps:
        for artefact in step["produces"]:
            if artefact in producers:
                problems.append(
                    f"artefact {artefact!r} has two producers: "
                    f"steps {producers[artefact]!r} and "
                    f"{step['name']!r} both produce it — every "
                    "artefact has at most one producer; give "
                    "one step the artefact, or rename what the "
                    "other produces"
                )
            else:
                producers[artefact] = step["name"]
    available: dict[str, str] = {seed: "seed" for seed in seeds}
    plan: list[dict] = []
    positions = {step["name"]: i for i, step in enumerate(steps)}
    for i, step in enumerate(steps):
        if not step["enabled"]:
            plan.append({"step": step, "skipped": True, "sources": {}})
            continue
        sources: dict[str, str] = {}
        for artefact in step["needs"]:
            if artefact in available:
                sources[artefact] = available[artefact]
                continue
            producer = producers.get(artefact)
            if producer is not None and positions[producer] < i:
                # The producer is declared earlier but disabled.
                if artefact in NONE_TOLERANCES.get(step["name"], ()):
                    sources[artefact] = f"none ({producer} off)"
                    continue
                problems.append(
                    f"step {step['name']!r} needs artefact "
                    f"{artefact!r}, which only the disabled "
                    f"step {producer!r} produces — enable "
                    f"{producer!r}, seed {artefact!r} under "
                    "inputs:, or drop the need"
                )
                continue
            if producer is not None:
                problems.append(
                    f"step {step['name']!r} needs artefact "
                    f"{artefact!r}, which step {producer!r} "
                    "produces only later in the declaration — "
                    "declaration order is run order: declare "
                    f"{producer!r} above {step['name']!r}, seed "
                    f"{artefact!r} under inputs:, or drop the need"
                )
                continue
            problems.append(
                f"step {step['name']!r} needs artefact "
                f"{artefact!r}, which no step produces and "
                "the run is not seeded with — declare a step "
                "that produces it, seed it under inputs:, "
                "or drop the need"
            )
        plan.append({"step": step, "skipped": False, "sources": sources})
        for artefact in step["produces"]:
            available[artefact] = step["name"]
    return problems, plan


# ---------------------------------------------------------------------------
# the read — one declaration, rendered two ways.
# ---------------------------------------------------------------------------


def _step_word(step: dict) -> str:
    """One step's identity phrase: its owner and its driver —
    ownership on every line, so a pipeline's provenance (which
    steps are the harness's, which the project's) is legible
    at a glance."""
    if step["kind"] == "harness":
        driver = f"impl {step['impl']}"
    elif step["kind"] == "agent":
        driver = "agent"
    else:
        driver = f"run: {step['run']}"
    word = f"{step['owner']} step, {driver}"
    if step["language"]:
        word += f", language {language_ref(step)}"
    return word


def _text_form(
    root: Path, step: dict, toggle_values: dict, binding_values: dict
) -> str | None:
    """The served-text form a step's plan line names, or
    None: for a step whose language resolves to the
    bundled store and carries flow toggle passages
    (issue #1442), the form this declaration's toggle
    combination serves — its ``gather-off form``, in
    words — so the served set is read from the
    declaration, not inferred from the texts. A text
    the prove binding governs (issue #1443) names its
    binding's form the same way — its
    ``prove-umbrella form``. A language the tree's own
    design home carries is the tree's own text, served
    as written, and names no form; a text no flow
    setting governs names none either. A text whose
    setting blocks cannot be read names none here:
    the store's load judges that law, and the check's
    business is the declaration."""
    ref = language_ref(step)
    if ref is None:
        return None
    homes = _language_homes(root, ref)
    if homes[0].is_file() or not homes[1].is_file():
        return None
    try:
        text = homes[1].read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    if "gameright-setting:" not in text:
        return None
    from . import skillsettings

    try:
        blocks = skillsettings.setting_blocks(text, ref)
    except skillsettings.SettingError:
        return None
    forms: list[str] = []
    for block in blocks:
        if block.name in skillsettings.FLOW_TOGGLES:
            form = (
                f"{skillsettings.FLOW_TOGGLES[block.name]}"
                f"-{toggle_values[block.name]}"
            )
        elif block.name in skillsettings.FLOW_BINDINGS:
            form = binding_values[block.name].replace("_", "-")
        else:
            continue
        if form not in forms:
            forms.append(form)
    if not forms:
        return None
    return f"its {', '.join(forms)} form"


def _plan_lines(plan: list[dict]) -> list[str]:
    lines: list[str] = []
    for entry in plan:
        step = entry["step"]
        if entry["skipped"]:
            line = f"  {step['name']} — SKIPPED (enabled: false): does not run"
            if step["why"]:
                line += f" — why: {step['why']}"
            if step["produces"]:
                line += (
                    f"; its produces ({', '.join(step['produces'])}) "
                    "stand as recorded absences for the steps that need them"
                )
            lines.append(line)
            continue
        needs = (
            ", ".join(
                f"{artefact} ({source})"
                for artefact, source in entry["sources"].items()
            )
            if entry["sources"]
            else "nothing"
        )
        produces = ", ".join(step["produces"]) if step["produces"] else "nothing"
        line = (
            f"  {step['name']} — {_step_word(step)} — needs: {needs} "
            f"— produces: {produces}"
        )
        if entry.get("text_form"):
            line += f" — text served: {entry['text_form']}"
        lines.append(line)
    return lines


def _stops_lines(routes: dict | None, steps: list[dict]) -> list[str]:
    """The stop half rendered for the read's face: the
    standing table's rows when a table stands, the named
    absence when none does."""
    if routes is None:
        return absence_lines()
    return route_lines(routes, steps)


def _stops_count(routes: dict | None) -> int:
    """The standing table's row count (0 when no table
    stands or none is verified)."""
    if not routes:
        return 0
    return sum(len(rows) for rows in routes.values())


def read_flow(
    declaration: Path,
    root: Path,
    moment: datetime | None = None,
    experiment: tuple[str, dict] | None = None,
) -> tuple[Found, dict]:
    """(found, detail) for one flow declaration: the coherence
    read both flow commands render. detail carries the parsed
    steps, the plan, and every problem, for the tests and the
    second view. ``experiment`` is (shown path, variant
    overrides, arm selections) from a parsed experiment
    descriptor — the arm selections may ride as a third
    element or be absent — applied over the declaration
    before the language and coherence reads."""
    moment = moment or datetime.now(timezone.utc)
    shown = _clip(str(declaration), 160)
    try:
        text = declaration.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        lines = [
            f"flow check refused — the declaration at {shown} "
            "could not be read as UTF-8 text, so no pipeline "
            "stands verified on this run."
        ]
        fields = {
            "state": "unverified", "steps": 0, "enabled": 0,
            "skipped": 0, "project": 0, "stops": 0,
            "declaration": shown,
            "error": "declaration-unreadable",
        }
        return Found(lines=lines, status="FAIL", fields=fields), {
            "steps": [], "plan": [], "problems": ["the declaration cannot be read"],
            "experiment": [], "routes": None,
        }
    steps, problems, seeds = parse_declaration(text)
    plan: list[dict] = []
    exp_lines: list[str] = []
    routes: dict | None = None
    if steps is not None:
        if experiment is not None:
            arms = experiment[2] if len(experiment) > 2 else {}
            arm_problems, arm_lines = _apply_arms(steps, arms)
            exp_problems, applied = _apply_experiment(steps, experiment[1])
            problems = problems + arm_problems + exp_problems
            applied = arm_lines + applied
            if applied and not arm_problems and not exp_problems:
                exp_lines = [
                    f"experiment: {experiment[0]} — "
                    "selections applied over the declaration:",
                    *applied,
                ]
        problems = problems + _language_problems(root, steps)
        coherence_problems, plan = _coherence(steps, seeds)
        problems = problems + coherence_problems
        # The standing table, read back for the render: the
        # parse already judged it over the declared steps,
        # and an experiment selection cannot change a step's
        # outcomes, so this read carries the same table.
        routes, _table_problems = stops_read(text, steps)
    if problems:
        lines = [
            "flow check refused — the declaration at "
            f"{shown} is defective, and a defective declaration "
            "runs nothing:"
        ]
        lines.extend(f"- {problem}" for problem in problems)
        fields = {
            "state": "defective", "steps": len(steps or []),
            "enabled": 0, "skipped": 0, "project": 0, "stops": 0,
            "declaration": shown, "error": "defective-declaration",
        }
        if experiment is not None:
            fields["experiment"] = experiment[0]
            fields["arms"] = len(experiment[2]) if len(experiment) > 2 else 0
        return Found(lines=lines, status="FAIL", fields=fields), {
            "steps": steps or [], "plan": plan, "problems": problems,
            "experiment": exp_lines, "routes": routes,
        }
    from . import skillsettings

    toggle_values = skillsettings.flow_toggle_values(steps or [])
    binding_values = skillsettings.flow_binding_values(steps or [])
    for entry in plan:
        if not entry["skipped"]:
            entry["text_form"] = _text_form(
                root, entry["step"], toggle_values, binding_values)
    enabled = sum(1 for entry in plan if not entry["skipped"])
    skipped = len(plan) - enabled
    project = sum(1 for step in steps or [] if step["owner"] == "project")
    lines = [
        f"flow check: PASS — {len(plan)} step(s) declared "
        f"({len(plan) - project} harness, {project} project), "
        f"{enabled} enabled, {skipped} skipped "
        f"(declaration {shown}, tree {root})",
        *_plan_lines(plan),
        *_stops_lines(routes, steps or []),
        *exp_lines,
        "provenance: the declaration read fresh from "
        f"{shown} at {_iso(moment)}; the check ran no step "
        "and wrote nothing.",
    ]
    fields = {
        "state": "coherent", "steps": len(plan), "enabled": enabled,
        "skipped": skipped, "project": project,
        "stops": _stops_count(routes), "declaration": shown,
    }
    if experiment is not None:
        fields["experiment"] = experiment[0]
        fields["variants"] = len(experiment[1])
        fields["arms"] = len(experiment[2]) if len(experiment) > 2 else 0
    return Found(lines=lines, status="PASS", fields=fields), {
        "steps": steps, "plan": plan, "problems": [],
        "experiment": exp_lines, "routes": routes,
    }


# ---------------------------------------------------------------------------
# the handlers.
# ---------------------------------------------------------------------------


def _declaration_path(ctx) -> tuple[Path | None, Path]:
    """(declaration, root) for a flow handler: the --config
    path named directly, else the tree's design/flow.yaml;
    (None, root) when no declaration stands anywhere."""
    root = _root(ctx)
    config_arg = str(getattr(ctx.args, "config", "") or "")
    if config_arg:
        return Path(config_arg).expanduser(), root
    declared = tree_path(root, FLOW_REL)
    if declared.is_file():
        return declared, root
    return None, root


def _experiment(ctx) -> tuple[str | None, dict | None, dict | None, list[str]]:
    """(shown, overrides, arms, problems) for the
    --experiment argument: (None, None, None, []) when no
    descriptor was named; otherwise the descriptor's path as
    shown, its parsed variant selections and arm selections,
    and any problems (why it selects nothing)."""
    arg = str(getattr(ctx.args, "experiment", "") or "")
    if not arg:
        return None, None, None, []
    path = Path(arg).expanduser()
    shown = _clip(str(path), 160)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return shown, None, None, [
            "the descriptor could not be read as UTF-8 text, "
            "so it selects nothing"
        ]
    overrides, problems = parse_experiment(text)
    arms, arm_problems = parse_experiment_arms(text)
    return shown, overrides, arms, problems + arm_problems


def _refuse_experiment(ctx, verb: str, shown: str, problems: list[str]):
    """Render a defective experiment descriptor's refusal:
    the descriptor is the defective input, so the read renders
    no verdict over the pipeline at all."""
    ctx.out.line(
        f"{verb} refused — the experiment descriptor at "
        f"{shown} is defective, and a defective descriptor "
        "selects nothing:"
    )
    ctx.out.extend(f"- {problem}" for problem in problems)
    return "FAIL", {
        "error": "defective-experiment", "state": "defective",
        "steps": 0, "enabled": 0, "skipped": 0, "project": 0,
        "experiment": shown,
    }


def flow_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow check``."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow check: no flow is declared for this tree — "
            "no --config named a declaration, and "
            f"{FLOW_REL} does not stand in {root}. The read "
            "renders no verdict over a pipeline it did not "
            f"read. Declare the tree's pipeline in {FLOW_REL}: "
            "one steps: entry per step, each with its kind "
            "and its needs/produces contract."
        )
        return "FAIL", {
            "error": "no-declaration", "state": "unverified",
            "steps": 0, "enabled": 0, "skipped": 0, "project": 0,
        }
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow check", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    found, _detail = read_flow(declaration, root, experiment=experiment)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def flow_steps(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow steps``: the pipeline as a
    rendered view — the same read as flow check, rendered as
    the steps themselves rather than a verdict."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow steps: no flow is declared for this tree — "
            f"{FLOW_REL} does not stand in {root} and no "
            "--config named one. There is no pipeline to render."
        )
        return "FAIL", {
            "error": "no-declaration", "state": "unverified",
            "steps": 0, "enabled": 0, "skipped": 0, "project": 0,
        }
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow steps", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    found, detail = read_flow(declaration, root, experiment=experiment)
    if found.status == "FAIL":
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    plan = detail["plan"]
    enabled = sum(1 for entry in plan if not entry["skipped"])
    lines = [
        f"flow steps — {len(plan)} declared, {enabled} enabled, "
        f"{len(plan) - enabled} skipped (declaration "
        f"{found.fields['declaration']}, tree {root}):",
        *_plan_lines(plan),
        *_stops_lines(detail.get("routes"), detail["steps"]),
        *detail["experiment"],
    ]
    ctx.out.extend(lines)
    return "INFO", dict(found.fields)
