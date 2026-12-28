"""Core's slice command definitions, from ``slice adjust`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_slice_adjust(registry: Registry) -> None:
    registry.register(
        Command(
            name="adjust",
            group="slice",
            help="Change the session-plan context index (below the gathered marker), logging every change in the same step (_logs/gather/delta.jsonl): add-func/add-file/add-doc/add-names, rem, promote, demote, set-condition, batch, report, and approach — the Approach head's only sanctioned writer. An Approach is refused when it is empty, over 4000 characters, or carries a ## heading; and while the card's identity carries decides: yes (the seed's default) an Approach without a --weighing (the far-side costs priced, the presumptions named, what would change the choice) is refused the same way. A candidate needs a condition (--when). Errors print in full, also under --dry-run, and a dry run writes no delta rows.",
            handler="gameright.core.sliceadjust:adjust",
            args=(
                Arg("op", kind="positional", many=True, help="The op, then its arguments: add-func|add-file|add-doc|add-names|rem|rem-func|rem-file|rem-doc|promote|demote|set-condition|batch|report|approach, followed by the op's own arguments (a path, an id, a condition's words). approach and report take no arguments — their text rides --text."),
                Arg("root", help="Tree whose card to adjust (default: the project tree the working directory is in)."),
                Arg("cand", kind="flag", help="Add as a candidate (needs --when)."),
                Arg("when", help="Candidate condition: read if / read when."),
                Arg("why", help="Core note: why it is in context."),
                Arg("lines", help="add-file / add-doc line range A-B."),
                Arg("reason", help="Optional reason, logged with the op."),
                Arg("text", help="report: the door/job judgment. approach: the edit, in the order to type it (max 4000 characters)."),
                Arg("weighing", help="approach: the weighing the Approach carries (far-side costs, presumptions, what would change the choice); required while the card carries decides: yes."),
                Arg("halt", help="report: halt reason; slice open then refuses to launch."),
                Arg("batch-op", many=True, help="batch: one op as a quoted string (repeatable); no stdin or file needed."),
                Arg("dry-run", kind="flag", help="Apply the ops in memory only: no card write, no delta rows."),
            ),
            access="write",
            posture=stand_down(
        "The slice adjust surface", "its card and delta-log writes"
    ),
        )
    )
    registry.register(
        Command(
            name="expand",
            group="slice",
            help="Build the context packet from the session-plan index: the kept heads first (Approach leading), then the identity, then core bodies pasted whole inside the budget, then the candidates listed with their conditions and the route card. Sources are declared — they are the index, nothing else is read in; bodies past --budget characters are listed with the --only that opens them, never silently dropped; an item that no longer resolves stands in the packet as UNRESOLVED and fails the run. --check resolves every item and writes nothing, FAIL listing the bad ones; --only ID opens named items (candidates too) on demand; --out FILE writes the packet to a file. Where the card's identity names a flow run, the packet cites that run record's step states as the Latest results' standing source.",
            handler="gameright.core.sliceexpand:expand",
            args=(
                Arg("root", help="Tree whose card to expand (default: the project tree the working directory is in)."),
                Arg("check", kind="flag", help="Resolve every item; write nothing; FAIL lists unresolved items."),
                Arg("out", help="Write the packet to this file (relative to the root), e.g. session-context.md."),
                Arg("only", help="Comma list of item ids or refs to expand (candidates too)."),
                Arg("budget", type="int", default=60000, help="Characters of core bodies before the rest are listed only (default 60000)."),
                Arg("all", kind="flag", help="Print the entire expanded packet whole to stdout without truncation."),
            ),
            access="write",
            posture=stand_down(
        "The slice expand surface", "its packet writes"
    ),
            whole_body=True,
        )
    )
    registry.register(
        Command(
            name="commit",
            group="slice",
            help="Commit staged slice work after verifying a passing gate newer than the edits (or recording --gate-skipped / --red-gate honestly). Refuses on main/master, refuses staged _logs/ or session cards, and never pushes.",
            handler="gameright.core.slicecommit:commit_slice",
            args=(
                Arg("root", help="Worktree root to commit in (default: current tree)."),
                Arg("message", help="Commit message text."),
                Arg("message-file", help="Path to a file containing the commit message."),
                Arg("gate-skipped", help="Honest reason why the prove gate was not run (recorded in commit trailer)."),
                Arg("red-gate", help="Log path of a red gate run (recorded in commit trailer)."),
            ),
            access="write",
            posture=stand_down(
        "The slice commit surface", "its git commit writes"
    ),
        )
    )
    registry.register(
        Command(
            name="py",
            group="slice",
            help="Run a staged one-off script (part of the pc-offload interface): a script under _logs/agent-py/ runs with this interpreter from the tree root and is deleted afterward unless --keep-script; a script elsewhere is never deleted, and --cleanup outside _logs/agent-py/ is refused. Output is kept short on stdout and written whole to _logs/agent-py/. Reusable work belongs under an owning command with a catalogue row.",
            handler="gameright.core.slicepy:slice_py",
            args=(
                Arg("root", help="Tree to run in (default: the project tree the working directory is in)."),
                Arg("script", help="Python source file to run, usually staged under _logs/agent-py/."),
                Arg("keep-script", kind="flag", help="Keep a staged script after the run."),
                Arg("cleanup", kind="flag", help="Delete the script after the run (only scripts under _logs/agent-py/)."),
                Arg("script-arg", many=True, help="Arguments passed to the script."),
            ),
            access="write",
            posture=stand_down(
        "The staged script runner", "its script runs and cleanup"
    ),
        )
    )
    registry.register(
        Command(
            name="gather-pick",
            group="slice",
            help="Ask the configured local model which functions to inline for this slice. The endpoint and model come from design/gather.json or --endpoint/--model. Fails closed: with no model, a reply that is not JSON, or nothing accepted, the mechanical seed stays and the exit is non-zero. A pick that passes records gather: agent and the accepted edits in the card and the adjust log.",
            handler="gameright.core.slicegatherpick:gather_pick",
            args=(
                Arg("root", help="Slice worktree whose card to refine (default: the project tree the working directory is in)."),
                Arg("task", help="Task id whose design/tasks/<id>.md text is given to the model."),
                Arg("model", help="Model tag (default: design/gather.json model, else gpt-oss:20b)."),
                Arg("endpoint", help="Model endpoint URL (default: design/gather.json endpoint, else a local server)."),
                Arg("dry-run", kind="flag", help="Print what would change; write nothing."),
            ),
            access="write",
            posture=stand_down(
        "The gather picker", "its card and delta-log writes"
    ),
        )
    )
    registry.register(
        Command(
            name="references",
            group="slice",
            help="Task-scoped visual reference grant: export, grant, status, revoke. A grant names exact image files under the project's reference roots (design/references.json roots; default assets/, design/refs/, _logs/references/) for one task, lasts two hours, pins file contents, and is recorded in _logs/reference-access.json. It changes no host permission and allows no shell image reader.",
            handler="gameright.core.slicereferences:slice_references",
            args=(
                Arg("action", kind="positional", optional=True, help="export, grant, status or revoke (default: status)."),
                Arg("root", help="Tree holding the grant (default: the project tree the working directory is in)."),
                Arg("task", help="Exact task id."),
                Arg("reason", help="Why this task needs direct reference access."),
                Arg("path", many=True, help="Exact image path to grant; repeat, no globs or directories."),
                Arg("manifest", help="Grant the exact images from this task's exported manifest."),
                Arg("source", many=True, help="export: image file or folder to copy (repeatable)."),
                Arg("out", help="export: fresh output folder under _logs/references/TASK."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing."),
            ),
            access="write",
            posture=stand_down(
        "The reference grant surface", "its grant and export writes"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_slice_adjust
