"""Core's status command definitions, from ``status receipts-draft`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry


def register_status_receipts_draft(registry: Registry) -> None:
    registry.register(
        Command(
            name="receipts-draft",
            group="status",
            help="Draft the receipts batch's skeleton for the window (--window to --until) from the named board(s): one block per landing (PR, merge sha, issue, branch standing, the final head's check counts), outcome lines left as slots. Reads only.",
            handler="gameright.core.statusreceiptsdraft:receipts_draft",
            args=(
                Arg(
                    "repo",
                    many=True,
                    help="The board whose window the draft answers for (owner/name); repeatable.",
                ),
                Arg(
                    "window",
                    help="The window's opening instant (ISO; a landing at exactly this instant is in the window). A desk's receipts cron passes its last successful send.",
                ),
                Arg(
                    "until",
                    help="The window's closing instant (ISO, inclusive; default: the run's instant).",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="gates-check",
            group="status",
            help="Verify the Author's approval-gates registry: the registry (--registry, the gates: path, or gates.md) read fresh. Every entry must carry its held work, its gate and a state; a RELEASED gate must cite its releasing event. An unread registry is unverified. Reads only.",
            handler="gameright.core.statusgates:gates_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path wins over the top-level one. Unused when --registry names the registry directly.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry to verify, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="gate-check",
            group="status",
            help="The dispatch-time consultation of the approval-gates registry (issue #1043): read the registry (--registry, the gates: path, or gates.md) fresh and judge one act, stated in stated scope terms (--term, repeatable; --act names it for the record), against it. A standing gate whose Scope field's terms meet the act's blocks, named with its release condition; a gate whose coverage the terms cannot settle stands in the residue, named for a person's call (INFO, state=residue — neither blocked nor cleared); a released gate over the act's ground is named as a fact. An act stating no terms is refused, and an unread registry is unverified, never a clearance. The check releases nothing, edits nothing, and dispatches nothing. Reads only.",
            handler="gameright.core.statusgatecheck:gate_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path wins over the top-level one. Unused when --registry names the registry directly.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry to consult, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.",
                ),
                Arg(
                    "act",
                    help="The act about to be dispatched, named in one line for the record (its scope is stated by --term; this line states nothing).",
                ),
                Arg(
                    "term",
                    many=True,
                    help="One stated scope term of the act (repeatable): matched exactly — case-folded, whitespace squeezed — against each gate's Scope field terms. At least one term is required; an act stating no terms cannot be checked.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="figures-check",
            group="status",
            help="Verify a filing's claimed counts against the record files they claim about: the counts the sources (--source PATH, repeatable) actually contain — a registry's entries and totals, a table's rows and column sums, a verdict line's labelled count — each with its file and line, the claimed figures (--claims PATH) beside them, disagreements flagged. An unread or figureless source is unverified. Reads only.",
            handler="gameright.core.statusfigures:figures_check",
            args=(
                Arg(
                    "source",
                    many=True,
                    help="A source record file whose figures the run extracts: a JSON registry or a markdown record (tables, verdict lines); repeatable.",
                ),
                Arg(
                    "claims",
                    help="The filing's claimed figures, one per line as '<name> = <figure>' (or '<file> :: <name> = <figure>' naming the figure in one source): each is printed beside the extracted figure it names, and disagreements are flagged. Without it, the run prints the extracted figures alone.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="source-check",
            group="status",
            help="Verify a decision document's checkable factual claims against their live sources: the claims (--claims PATH), one per line in their stated forms — a PyPI package's existence and version (and the family under its stem), a domain's registration state read by RDAP, a GitHub handle's existence, a count re-run under the method the claim itself states, a quotation read at its source — each reported verified, refuted (with the deciding read), or unverifiable (with its reason). Reads only.",
            handler="gameright.core.statussource:source_check",
            args=(
                Arg(
                    "claims",
                    help="The document's checkable claims, one per line in their stated forms ('pypi: package = <name>, version = <v>', 'domain: name = <domain>, state = registered', 'count: value = <n>, roots = <path> ...', 'quote: source = <path>, text = <span>', and the rest of the classes docs/status.md states). A line in no stated form is a malformed claim, named with its line.",
                ),
                Arg(
                    "document",
                    help="The decision document the claims were drawn from: named in the run's provenance, not itself read for claims.",
                ),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_receipts_draft
