"""The doc group's command definitions (the changelog command is core's own).

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core."""

from __future__ import annotations

from gameright.core.definitions import register_about
from gameright.core.registry import Arg, Command, Registry, STAND_DOWN, flag, handler_wired, value

from .. import roadmap_labels

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)


def register_roadmap(registry: Registry) -> None:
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
                Arg("all", kind="flag", help="List and issues only: serve the whole read in its standing form — every open item (list), every drift line (issues). The default serves the summary: the standing state in figures, with the scoped reads named."),
                Arg("needs", help="The item's needs note (add/set; empty clears it on set)."),
                Arg("subgroup", help="The item's subgroup label, stored as its `group:` field (add/set; empty clears it on set). `--group` itself is the CLI's phase-group selector, so the flag is spelled --subgroup."),
                Arg("stretch", help="Mark the group (pillar/milestone, no --title) or item (add/set) as stretch work beyond the plan: true sets it, false or empty clears it."),
                Arg("by", help="A group's display-only target date, YYYY-MM-DD (pillar/milestone, no --title; empty clears it)."),
                Arg("want", help="The item's want text (add/set; empty clears it on set)."),
            ),
            access=lambda a: value(a, "action")
    in ("init", "pillar", "milestone", "add", "set", "render")
    or (value(a, "action") == "sync" and not flag(a, "dry_run"))
    or (value(a, "action") == "milestones" and not flag(a, "dry_run"))
    or (value(a, "action") == "diagnose" and flag(a, "fix")),
            posture=handler_wired(STAND_DOWN),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_roadmap
