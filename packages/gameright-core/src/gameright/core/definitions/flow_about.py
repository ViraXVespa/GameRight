"""Core's flow command definitions, from ``flow about`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down

from .about import register_about


def register_flow_about(registry: Registry) -> None:
    register_about(registry, "flow")
    registry.register(
        Command(
            name="check",
            group="flow",
            help="Read the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) and judge its coherence before anything runs: PASS with the assembled plan — each step's owner, kind, language, and every need beside its source, skipped steps named as recorded absences — or a plain-words refusal naming every defect. No declaration is unverified, never a pass. An experiment descriptor (--experiment PATH) may select step-language variants over the declaration without editing it. The check runs no step and writes nothing.",
            handler="gameright.core.flowcheck:flow_check",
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
                    help="An experiment descriptor to read with the declaration: a file naming variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The read names every selection it applied.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="steps",
            group="flow",
            help="Render the tree's declared GUIP pipeline (design/flow.yaml, or --config PATH) as the pipeline view: every step in declaration order with its owner, kind, language, needs with their sources, and produces — skipped steps shown as skipped. The same coherence read as flow check; a defective declaration renders its defects instead. An experiment descriptor (--experiment PATH) may select step-language variants over the declaration without editing it.",
            handler="gameright.core.flowcheck:flow_steps",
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
                    help="An experiment descriptor to read with the declaration: a file naming variants: {step: variant}, selecting step-language variants over the declaration's own — the benchmark arm's data form. The read names every selection it applied.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="gather",
            group="flow",
            help="Run the declared pipeline's gather step once, under its selected arm, and write the run record (flow-runs/<run-id>/): the assembly arm derives its targets from the task and assembles the packet deterministically; the agent arm assigns the step's language and completes when the session's packet is deposited (--packet FILE) at the contracted path. A disabled gather is recorded as skipped; an arm that cannot complete records a failed step — never a fabricated packet. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowrun:flow_gather",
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
                    help="An experiment descriptor to read with the declaration: variants: {step: variant} and arms: {gather: assembly|agent}, selecting the step's language variant and the gather arm over the declaration's own — the benchmark arm's data form. The run names every selection it applied.",
                ),
                Arg(
                    "task",
                    help="The task the run exists for — the run's seed, in words: the gather derives its targets from it. A continuing run (--run) may omit it: the record carries its task.",
                ),
                Arg(
                    "task-file",
                    help="A file holding the task text, read instead of --task.",
                ),
                Arg(
                    "run",
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting agent gather is completed by naming its run with --packet), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "packet",
                    help="Agent arm only: the packet file the agent session produced, deposited as the run's packet artefact and validated against the step's contract (present at the contracted path, non-empty).",
                ),
            ),
            access="write",
            posture=stand_down(
        "The flow gather surface", "its step execution and run record"
    ),
        )
    )
    registry.register(
        Command(
            name="understand",
            group="flow",
            help="Run the declared pipeline's understand step once and write the run record (flow-runs/<run-id>/): the step is an agent step — the first invocation records the assignment (the task, the step's language text, its resolved inputs: the gather's packet standing in the record, or the recorded absence with gather off) with the step awaiting; the completing invocation deposits the session's approach (--approach FILE) at the contracted path, validated against the contract (present, non-empty) and sealed into the record. An input that does not stand refuses in plain words; a disabled understand is recorded as skipped. Local only: it executes a step and writes the record, and MCP refuses it.",
            handler="gameright.core.flowsteps:flow_understand",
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
                    help="The run's id: the run stands under flow-runs/<id>/ — continue that run (an awaiting understand is completed by naming its run with --approach), or start a new run under the id. Default: a fresh id from the instant.",
                ),
                Arg(
                    "approach",
                    help="The approach file the agent session produced, deposited as the run's approach artefact and validated against the step's contract (present at the contracted path, non-empty).",
                ),
            ),
            access="write",
            posture=stand_down(
        "The flow understand surface", "its step execution"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_flow_about
