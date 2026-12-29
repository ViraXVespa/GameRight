"""Core's slice command definitions, from ``slice about`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down

from .about import register_about


def register_slice_about(registry: Registry) -> None:
    register_about(registry, "slice")
    registry.register(
        Command(
            name="open",
            group="slice",
            help="Open a worktree for one door.job and seed its session-plan card from the carried map (design/routes.yaml + the code map's rows) before any work begins: git worktree add on the slice's branch (slice/<area>, or --branch), the card seeded in the new worktree, the packet written beside it (session-context.md), and both names recorded in the repo's .git/info/exclude — no tracked file edited, no week model, no agent config touched. The address is judged against the map before anything is created; a gather halt standing in the source tree (_logs/gather/halt) refuses the launch, naming its reason. Local only: it creates a worktree and writes files, and MCP refuses it.",
            handler="gameright.core.sliceopen:open_slice",
            args=(
                Arg("area", kind="positional", help="The slice's area label: it names the worktree folder and the branch."),
                Arg("root", help="The source tree to open the worktree from (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands."),
                Arg("branch", help="Branch to create for the worktree (default: slice/<area>)."),
                Arg("path", help="Where the worktree stands (default: the sibling folder <tree>-<area>)."),
                Arg("prompt-file", help="A file carried whole as the new session's first message (the survey handoff's launcher form: `slice open <area> --door D --prompt-file <handoff>`). A missing file refuses the opening before anything is created."),
                Arg("run", help="A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source."),
                Arg("no-decides", kind="flag", help="Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet."),
            ),
            access="write",
            posture=stand_down(
        "The slice open surface", "its worktree creation and card writes"
    ),
        )
    )
    registry.register(
        Command(
            name="start",
            group="slice",
            help="The door card that opens a slice inside a worktree: seed session-plan.md from the carried map when it is missing (the same seed as slice plan); when a card already stands, print the card's standing law (its header block) and its identity and write nothing — the standing card is the session's state, and resuming reads it, it is not re-seeded over.",
            handler="gameright.core.sliceplan:start",
            args=(
                Arg("root", help="Tree to seed the card in (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands."),
                Arg("area", help="Area label stored in the card (default: the job, else the door)."),
                Arg("mode", help="Mode label stored in the card's identity."),
                Arg("run", help="A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source."),
                Arg("no-decides", kind="flag", help="Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet."),
                Arg("failed", kind="flag", help="Print actual failed runs from _logs/ as Did not work lines."),
                Arg("handoff", kind="flag", help="Create or validate a survey handoff skeleton and print the owner launch command."),
                Arg("from-task", help="Resume from a saved handoff task ID without repeating the survey."),
                Arg("from-handoff", help="Resume from a saved handoff file path without repeating the survey."),
                Arg("unit-done", kind="flag", help="Advance units:/done: progress in the named task file."),
                Arg("unit", help="Specific unit name to mark done with --unit-done (defaults to next remaining unit)."),
            ),
            access="write",
            posture=stand_down("The slice start surface", "its card writes"),
        )
    )
    registry.register(
        Command(
            name="handoff",
            group="slice",
            help="The survey handoff as its own instrument (issue #1371), kept apart from the session plan on purpose: the first run writes the handoff skeleton for a door (or door.job) — a committed task file with its Ledger built in (Decisions that were the User's, Assumptions carried, Also changed); the second run validates the filled skeleton and refuses an unfilled or malformed one naming each missing or unfilled Ledger section, stashes the survey session's edits for the fresh session (the run states what it did with them), and prints the launcher — `gameright slice open <area> --door D --prompt-file <handoff>`, the handoff file as the new session's first message — and the survey session's stop, stated by the tool. --from-handoff resumes from a saved handoff file without repeating the survey. The same machinery `slice start --handoff` carries.",
            handler="gameright.core.sliceplan:handoff",
            args=(
                Arg("root", help="Tree to write or validate the handoff in (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id naming the handoff's task file (design/tasks/<id>.md); without one the handoff stands under _logs/handoff/ by door."),
                Arg("from-handoff", help="Resume from a saved handoff file path without repeating the survey."),
            ),
            access="write",
            posture=stand_down("The slice handoff surface", "its task-file writes and its survey-edit stash"),
        )
    )
    registry.register(
        Command(
            name="plan",
            group="slice",
            help="The mechanical seed: write session-plan.md for a named door or door.job from the carried map — identity, the job doc and the door's key files as core, the door doc and the files the job doc names as candidates with their conditions, and the route card. The seed is an index, never a paste. The address is resolved against the map before writing and the written card is read back and judged against it: an undeclared door, a job the door does not carry, a system the code-map does not, or a missing door/job doc refuses the seed, naming each miss. --refresh re-seeds the index and replays the logged adjustments (_logs/gather/delta.jsonl); --clean drops them instead. The kept heads above the marker are never dropped.",
            handler="gameright.core.sliceplan:plan",
            args=(
                Arg("root", help="Tree to seed the card in (default: the project tree the working directory is in)."),
                Arg("door", help="Door name from the tree's routes.yaml."),
                Arg("job", help="Job id, door.job, from the tree's routes.yaml."),
                Arg("task", help="Task id stored in the card's identity; its task file (design/tasks/<id>.md) joins the seed's core when it stands."),
                Arg("area", help="Area label stored in the card (default: the job, else the door)."),
                Arg("mode", help="Mode label stored in the card's identity."),
                Arg("run", help="A flow run id to name in the card's identity; expand then cites that run record's step states as the Latest results' source."),
                Arg("no-decides", kind="flag", help="Seed the card with decides: no — this slice decides nothing, so its Approach needs no weighing. The opt-out stands in the identity, in every packet."),
                Arg("refresh", kind="flag", help="Re-seed the index and replay the logged adjustments. Keeps the sections above the marker."),
                Arg("clean", kind="flag", help="With --refresh: drop the logged adjustments instead of replaying them."),
                Arg("dry-run", kind="flag", help="Render the seed and report its size; write nothing."),
            ),
            access="write",
            posture=stand_down("The slice plan surface", "its card writes"),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_slice_about
