"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry

from . import roadmap_labels

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="prune",
            group="doc",
            help="Prune old run logs under _logs/ to a total-size budget. Dry-run unless --apply.",
            handler="gameright.doc.prune:prune",
            args=(
                root_arg,
                Arg("max-mb", type="int", default=100, help="Total-size budget for _logs/ in MB (default 100)."),
                Arg("apply", kind="flag", help="Actually delete. Without it, prune only reports what it would delete."),
            ),
        )
    )
    registry.register(
        Command(
            name="drift",
            group="doc",
            help="Restated-fact drift guard: judge the facts the tree declares in design/drift.toml — a value, a set, a byte-identical copy, or relative links, each restated in more than one home — and fail naming both statements and their homes when the restatements disagree.",
            handler="gameright.doc.drift:drift",
            args=(
                root_arg,
                Arg("file", help="Declarations file, relative to the root (default: design/drift.toml)."),
            ),
        )
    )
    registry.register(
        Command(
            name="patch",
            group="doc",
            help="Bounded, idempotent doc edits: replace, ensure-line, set-read-when, write, replace-file, apply, check.",
            handler="gameright.doc.patch:patch",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="The edit to make.",
                    choices=("replace", "ensure-line", "set-read-when", "write", "replace-file", "apply", "check"),
                ),
                root_arg,
                Arg("file", help="File to edit, relative to the root (replace/ensure-line/set-read-when/write/replace-file)."),
                Arg("old", help="Text to find, first occurrence (replace). A literal \\n stands for a newline."),
                Arg("old-file", help="File holding the text to find (replace, multi-line)."),
                Arg("new", help="Replacement text (replace). A literal \\n stands for a newline."),
                Arg("new-file", help="File holding the replacement text (replace, multi-line)."),
                Arg("line", help="The line to add if it is missing (ensure-line)."),
                Arg("after", help="Anchor text: insert after the first line containing it (ensure-line; default: end of file)."),
                Arg("value", help="New text after `Read when:` (set-read-when)."),
                Arg("text", help="File body (write/replace-file). A literal \\n stands for a newline."),
                Arg("text-file", help="File holding the body (write/replace-file)."),
                Arg("b64", help="Body as base64 instead of --text/--text-file (write/replace-file)."),
                Arg("plan", help="JSON plan file for apply: a list of ops, or an object with an \"ops\" list."),
                Arg("bom", kind="flag", help="Write a UTF-8 BOM (write; default: keep the file's own)."),
                Arg("append", kind="flag", help="Append the body instead of replacing the file (write)."),
                Arg("dry-run", kind="flag", help="Validate and report what would change; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="new",
            group="doc",
            help="Scaffold one design or protocol doc in one command: the doc file with its prescribed header, its door (design) or gate (protocol) entry in design/routes.yaml, and its row in the folder index — refusing in plain words before writing anything when the name is taken or the kind/lifecycle is outside the vocabulary the tree's own index declares, and finishing by running prove load-graph over the result.",
            handler="gameright.doc.scaffold:new",
            args=(
                Arg("name", kind="positional", help="The doc's name: a lowercase kebab slug naming <folder>/<name>.md, its routes entry and its index row."),
                root_arg,
                Arg("folder", help="Which folder the doc belongs to: design (what the project is) or protocol (how work is done).", choices=("design", "protocol"), default="design"),
                Arg("kind", help="Design: the doc's kind, written in its Status header — one of the kinds the design index's status key declares (default: 'current plan' when the tree declares it). Protocol: the doc's kind, stated at the head of its index Covers line."),
                Arg("lifecycle", help="The doc's lifecycle: protocol docs carry it in the Status line and the index row; a design doc records it when its index row is a Doc | Covers | Status row. One of the lifecycles the folder index's status key declares (default: 'open' when the tree declares it)."),
                Arg("read-when", help="The trigger phrases for reading the doc: the door's read_when and the design index row (design), slugified into the gate's when (protocol). Default: a stated placeholder the owner replaces."),
                Arg("covers", help="Protocol: the index row's Covers text. Design: the Covers cell when the row lands in a Doc | Covers | Status table. Default: the read-when phrases, or a stated placeholder."),
                Arg("title", help="The doc's title (default: the name, titleized)."),
                Arg("dry-run", kind="flag", help="Compose and report the three legs; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="task",
            group="doc",
            help="Shared task files in design/tasks/: list, show, new, update, done, compact, index, check.",
            handler="gameright.doc.tasks:task",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do with the tree's task files.",
                    choices=("list", "show", "new", "update", "done", "compact", "index", "check"),
                ),
                root_arg,
                Arg("id", help="Task id (file name without .md): show/new/update/done/compact."),
                Arg("owner", help="Task owner (new), or the owner to list (list). Any lowercase kebab name; a tree can declare its owners as task_owners in design/routes.yaml."),
                Arg("title", help="One-line title (new)."),
                Arg("status", help="New status (update).", choices=("open", "active", "blocked")),
                Arg("needs", help="Comma-separated task ids this waits on (new/update; 'none' clears)."),
                Arg("done-when", help="The check that proves the task is finished (new)."),
                Arg("resume", help="How a fresh session picks the task up (new)."),
                Arg("section", help="Section title to replace, e.g. 'Open questions' (update; added when missing)."),
                Arg("body", help="Body markdown (new), or the section's new body (update with --section)."),
                Arg("body-file", help="File holding the body markdown (new/update)."),
                Arg("changelog", help="With done: a markdown file to append the '- Finished task ...' bullet to."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing (new/update/done/index)."),
            ),
        )
    )
    registry.register(
        Command(
            name="tunable",
            group="doc",
            help="The numbers layer in design/tunables*.md: get, set, add, list, diff, range single rows.",
            handler="gameright.doc.tunables:tunable",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do with the tunables rows.",
                    choices=("get", "set", "add", "list", "diff", "range"),
                ),
                root_arg,
                Arg("key", help="Tunable key or alias (get/set/add), or a key fragment to filter by (list)."),
                Arg("set", help="The new Live cell text (set), or the new row's Live cell (add)."),
                Arg("after", help="Existing key: the new row goes below its row (add)."),
                Arg("system", help="Read only this system's file (default: every design/tunables*.md file). The vocabulary is the tree's own files: design/tunables.md is 'main', design/tunables-<name>.md is '<name>'."),
                Arg("verbose", kind="flag", help="With get: every matching row with all its fields."),
                Arg("min", help="Range minimum (range)."),
                Arg("max", help="Range maximum (range)."),
                Arg("step", help="Range step, optional (range)."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing (set/add/range)."),
            ),
        )
    )
    registry.register(
        Command(
            name="code-map",
            group="doc",
            help="The design/code-map.md table: check coverage, print a row, patch a row, sync the map with the tree, sweep a system.",
            handler="gameright.doc.codemap:code_map",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: diff live scripts against the map (check; a stale map is named as the landing sync's input, not a failure — a duplicate still fails), print one row (row), patch one row (patch), reconcile the map's ticks with the live tree mechanically (sync; the landing regeneration — a missing tick is removed, an unmapped file joins its folder's owner row, duplicates and ownerless files stand named for a decision), or print a coverage checklist (sweep).",
                    choices=("check", "row", "patch", "sync", "sweep"),
                ),
                root_arg,
                Arg("path", help="Row only: a script path or a system name to print the row for."),
                Arg("system", help="Patch/sweep: the system row name (exact, else unique prefix or substring)."),
                Arg("add", help="Patch: comma-separated live paths to add to the row (the demo's repeatable --add, respelled)."),
                Arg("remove", help="Patch: comma-separated listed paths to remove from the row."),
                Arg("rename", help="Patch: comma-separated old=new path renames within the row."),
                Arg("dry-run", kind="flag", help="Patch/sync: print what would change; write nothing."),
            ),
        )
    )

    registry.register(
        Command(
            name="roadmap",
            group="doc",
            help="The design/roadmap.yaml single source of truth: init, pillar, milestone, add, set, list, show, render, check, diagnose, issues, sync, batch, milestones, capture.",
            handler="gameright.doc.roadmap:roadmap",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: scaffold the source (init; --mode picks the roadmap's shape), add a group (pillar/milestone) or item (add; no group flag lands in the holding pen), record progress (set), read it back (list/show), regenerate the README block, ROADMAP.md and badge (render; a render that publishes derived states diverging from the stored statuses names each one, and --sync-stored brings the stored statuses along in the same render), validate the source (check; a rendered surface behind the source is named as a regeneration note stated on the sitting judge's own basis, never a failure — the landing regeneration refreshes it), diagnose the surfaces' state (diagnose; the check run under both judges — the board-reading one and the board-blind one — with each surface's freshness and cause named on each judge's basis, and the stored-vs-derived divergence listed as the one failure a render cannot settle; --fix applies the remedies the command performs and re-runs both judges), reconcile the roadmap with the repo's GitHub issues, read-only (issues; its drift lines include the native milestone field's agreement), pull GitHub state into the source (sync; --dry-run shows what would change and writes nothing), assemble one code-map row's door-batch packet (batch; --row names the row), adopt the roadmap's groups as the repo's native GitHub milestones (milestones; creates the milestones the roadmap names, renames stale claimants to the derived titles, and assigns each open issue to the milestone its roadmap tie names — the one action that writes to GitHub; --dry-run shows the acts and writes nothing), or capture the board read itself as a snapshot and render nothing (capture; --board-records-out names the file): the whole gather the derivation stands on — group spans, cited records and evidence, the closing-PR map — taken in one scoped request when the board fits its scope (issue #1717), the standing many-request read serving when it does not, and the answer stating which form served and its span.",
                    choices=("init", "pillar", "milestone", "add", "set", "list", "show", "render", "check", "diagnose", "issues", "sync", "batch", "milestones", "capture"),
                ),
                root_arg,
                Arg("mode", help="Init only: the roadmap's shape — milestones (sequential groups) or pillars (parallel groups).", choices=("milestones", "pillars")),
                Arg("id", help="Group id (pillar/milestone), new item id (add), or the item/group id to show or set (show/set)."),
                Arg("title", help="Group title (pillar/milestone), or the item's title (add/set)."),
                Arg("milestone", help="The item's milestone id (add/set, milestone mode; empty on set moves the item to the holding pen)."),
                Arg("pillar", help="The item's pillar id (add/set, pillar mode; empty on set moves the item to the holding pen)."),
                Arg("status", help="New item status (set).", choices=("planned", "in-progress", "done", "pending-verification")),
                Arg("issue", help="The GitHub issue(s) the item tracks — one number or a comma-separated list (add/set; empty clears it on set). A cited item's state derives from its issues at generation time."),
                Arg("manual", help="Mark the item as kept by hand, with the reason (add/set; empty clears it on set). An item citing no issue must carry this mark — check fails an item with neither, since its state would have no source of truth."),
                Arg("ahead", help="State a cited item's stored status as standing ahead of the state its issues derive, with the evidence it rests on (add/set; empty clears it on set). While the stored status stands ahead (and is not done — done is the board's word alone), derivation honors it as the item's state and names the stated form on its output; check fails an ahead mark with no text, and one on an item citing no issue."),
                Arg("repo", help="The GitHub repo as owner/name for board reads — derivation in list/show/render/check, plus issues, sync and milestones (default: inferred from the tree's git origin)."),
                Arg("triage", help="List only: group every item by one triage axis instead of by milestone/pillar — a label family read off its cited issues (the label layer's declared families, roadmap_labels.FAMILIES), row, the derived system row from the tree's code-map, or door, the derived door from the tree's routes file (a doc-shaped item's own door, or the door the declared row→door join gives its row). Gated items name their gate (the item's `needs:` field); lines name each item's row and door kinds (measured or predicted), its join doors, and its resource markers (the cited issues' `needs:` labels — a different object from the item's `needs:` field); disputed families list separately.", choices=roadmap_labels.FAMILIES + ("row", "door")),
                Arg("row", help="Batch only: the code-map system row (its name or slug) whose door-batch packet to assemble — the row, the door card of the door(s) the declared join in design/routes.yaml gives it, and the row's queue from the derivation. A row with no join decision refuses in plain words: a batch is never silently doorless."),
                Arg("dry-run", kind="flag", help="Sync/milestones only: print what would change; write nothing."),
                Arg("sync-stored", kind="flag", help="Render only: write the board's derived statuses into the source (design/roadmap.yaml) in the same render, each change named on the output — the source both judges read (a live derivation, and the offline/CI judge that compares against stored statuses) then stores the states the surfaces carry. Without it a divergent render names the items it leaves behind and writes no stored status."),
                Arg("board-records", help="Derivation only: read the board's issue records from this JSON snapshot file — one earlier live read, captured with --board-records-out — instead of reading GitHub live, so every derivation in the run stands on the one board the snapshot holds. A cited issue the snapshot carries no record for degrades the derivation like a partial live read: named, never silently filled."),
                Arg("board-records-out", help="Derivation only: after a live board read, write the records it read (the repo, and each issue's state, labels, title and milestone) as JSON to this file, so a later read can stand on the same board through --board-records. The auto-render captures one snapshot per run this way: its second pass renders against the board its first pass read, so a board that moves mid-run is the next run's news, not a render that cannot settle."),
                Arg("fix", kind="flag", help="Diagnose only: apply the remedies the diagnosis names that this command performs — the render for a staled or missing surface, render --sync-stored for a stored-vs-derived divergence — then re-run both judges over the fixed tree and report their verdicts. The board-movement remedy is never applied: it starts with merging the base branch in, a git act the command does not perform, and the report names it as outstanding instead."),
                Arg("needs", help="The item's needs note (add/set; empty clears it on set)."),
                Arg("subgroup", help="The item's subgroup label, stored as its `group:` field (add/set; empty clears it on set). `--group` itself is the CLI's phase-group selector, so the flag is spelled --subgroup."),
                Arg("stretch", help="Mark the group (pillar/milestone, no --title) or item (add/set) as stretch work beyond the plan: true sets it, false or empty clears it."),
                Arg("by", help="A group's display-only target date, YYYY-MM-DD (pillar/milestone, no --title; empty clears it)."),
                Arg("want", help="The item's want text (add/set; empty clears it on set)."),
            ),
        )
    )

    register_about(registry, "doc")
