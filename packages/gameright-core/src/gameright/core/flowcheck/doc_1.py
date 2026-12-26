from __future__ import annotations
import re
from .doc_0 import DOC_0


DOC_1 = """A step's language reference resolves in two homes, in order:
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


DOC = DOC_0 + DOC_1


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
