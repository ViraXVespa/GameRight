"""Core's flow command definitions, from ``flow implement`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_flow_implement(registry: Registry) -> None:
    registry.register(
        Command(
            name="implement",
            group="flow",
            help="Run the declared pipeline's implement step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the understand's approach standing in the record, or — with understand off — the recorded absence, with the task and the packet as the whole brief) with the step awaiting; the completing invocation deposits the session's diff (--diff FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. An input that does not stand refuses in plain words; a disabled implement is recorded as skipped. One exception to the terminal-state rule: when the run's prove step stands done with a FAIL verdict over a diff that stood, this command opens the run's one corrective edit — the implement step's re-entry as attempt 2 under the same run, the failed verdicts among its inputs, the correction its own act in the record; a second failure is terminal. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowsteps:flow_implement",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting implement is completed by naming its run with --diff), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "diff",
                    help="The diff file the agent session produced, deposited as the run's diff artefact and validated against the step's contract (present at the contracted path, non-empty).",
                ),
            ),
            access="write",
            posture=stand_down(
        "The flow implement surface", "its step execution"
    ),
        )
    )
    registry.register(
        Command(
            name="prove",
            group="flow",
            help="Run the declared pipeline's prove step once and write the run record (flow-runs/<run-id>/): the step is a harness step binding directly to the prove-cases machinery — selection by the change read out of the run's diff artefact (a baseline capture over every live case when the diff stands as a recorded absence), the selected cases run through the shipped runner, and the verdicts artefact (verdicts.md) is read back from the tree's verdict ledger with the coverage read's four zeros, sealed into the record with the outcome (PASS, FAIL with its failure classes, or UNPROVED). The interim prove-umbrella binding runs the prove umbrella over the working tree. Verdicts the runner cannot record record a failed step instead; a disabled prove is recorded as skipped and the run ends unproved. After a corrective re-entry (the implement step's attempt 2, opened by a FAIL verdict), this command runs the rerun as prove attempt 2 over the corrected diff, its verdicts at verdicts.2.md; a second FAIL is terminal for the run. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowprove:flow_prove",
            args=(
                Arg(
                    "root",
                    help="The tree whose pipeline is declared (default: the project tree the working directory is in).",
                ),
                Arg(
                    "config",
                    help="The flow declaration to read, named directly: overrides the design/flow.yaml default.",
                ),
                Arg(
                    "experiment",
                    help="An experiment descriptor to read with the declaration: variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (its gather, understand and implement steps stand in its record), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "timeout",
                    type="int",
                    default=120,
                    help="Seconds allowed per prove case (default 120).",
                ),
            ),
            access="write",
            posture=stand_down(
        "The flow prove surface", "its step execution and verdict records"
    ),
        )
    )
    registry.register(
        Command(
            name="review",
            group="flow",
            help="Seat the review of a run's built diff under the opposite-route rule (issue #746): the reviewer is chosen from the profiles the tree declares under boot.profiles in design/routes.yaml by route distance from the builder (--builder, a declared profile) — the farthest seat wins, the seat and its reason are stated on the run's record, and a roster naming no profile but the builder seats the builder under the named same-engine disposition, never a silent fallback. The review runs under the assignment-and-deposit contract the steps run under: the first invocation seats the reviewer and records the assignment (the verdict at flow-runs/<id>/review.md); the completing invocation (--verdict FILE) deposits the review, read under the verdict grammar — APPROVE on the first line, or a patch. Writes the run record.",
            handler="gameright.core.flowreview:flow_review",
            args=(
                Arg(
                    "root",
                    help="The tree whose run is reviewed (default: the project tree the working directory is in).",
                ),
                Arg(
                    "task",
                    help="The task the run exists for. Optional: a named task must match the run's recorded task, or the review is refused — a run is one task's run.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id (required): the run stands under flow-runs/<id>/, its implement step's sealed diff the review's input. A review never starts a run.",
                ),
                Arg(
                    "builder",
                    help="The declared profile that built the run's diff: the seat is chosen against its declared route. Seating names it; a completing invocation may omit it when the seat already stands.",
                ),
                Arg(
                    "verdict",
                    help="The review file the reviewer session produced: deposited at the contracted path (flow-runs/<id>/review.md) and read under the verdict grammar — APPROVE on the first line, or a patch.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The flow review surface", "its step execution and run record"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_flow_implement
