from __future__ import annotations


# Phase groups, in display order: (name, one-line purpose). From the tools
# audit's reorganization sketch — group by workflow phase, not by audience.
GROUPS: tuple[tuple[str, str], ...] = (
    ("look", "Find things: lookups, summaries, route cards (read-only)."),
    ("prove", "Verify changes: gates, checks, smokes."),
    ("bench", "Performance machinery: declared bench subjects — frame, web, desktop, hitch, load and bars forms — run and reduced the same way on any Godot tree."),
    ("lint", "Code hygiene writers: split, move, requal, blanks — they rewrite GDScript."),
    ("shot", "Produce evidence: screenshots, flow captures, bake checks."),
    ("media", "Media utilities: ffmpeg clip edits, placeholder SFX."),
    ("img", "Image operations on the imglib package: chroma keying, matte checks, image diffs."),
    ("ship", "Release: exports and publishing."),
    ("doc", "Docs and numbers: documentation, tunables, catalogs."),
    ("setup", "Set up a tree: generated wiring that puts the tools' checks to work."),
    ("status", "Report progress from watched-repo packets, and the Maintenance's worklist."),
    ("flow", "The declared job cycle: GUIP steps as data — declare, toggle, and check the pipeline before it runs."),
    ("watch", "The PR watcher: register a PR and receive one event when its CI settles green or red, instead of polling."),
    ("sweep", "Sweep a repo's public surfaces for a banned text class: enumerate the hits, excise the blocks that stand alone, queue the rest for judgement."),
    ("signal", "Movement signaling: the domain layer over the systems of record — its append-only record of movement, its adapters, router, reconciler and measures. An excludable module — adopted per repo, never required by core."),
    ("slice", "The worker protocol: a slice's session-plan card seeded from the carried map, its tool-maintained context index, and the packet built from the index."),
)


GROUP_NAMES: tuple[str, ...] = tuple(name for name, _ in GROUPS)


#: Which distributions provide each phase group, in install-suggestion
#: order: the first entry is the distribution the CLI names when a
#: group has no installed commands (a partial install — pick-and-choose
#: is a supported configuration, so an absent group must say what
#: would add it, in plain words). The table is core's one declaration
#: of the federation's shape; the federation tests pin it against
#: entry-point discovery (each provider is loaded alone and the
#: groups it registers must name its distribution here), so a toolset
#: that starts or stops serving a group fails a test rather than
#: quietly drifting the hint. Deriving the table from that discovery
#: was evaluated (issue #298) and refused: discovery sees only
#: *installed* distributions, and the table exists for the opposite
#: case — naming what to install for a group a partial install does
#: not carry, where a derived table would have no entry at all; and
#: the order is a preference judgement discovery cannot express
#: (gameright-look and gameright-godot both serve "look"; which one
#: the CLI recommends is a choice, not a fact). Hand-kept, then, with
#: the two-direction pin as the accepted guard.
GROUP_PROVIDERS: dict[str, tuple[str, ...]] = {
    "look": ("gameright-look", "gameright-godot"),
    "prove": ("gameright-core", "gameright-prove", "gameright-godot"),
    "bench": ("gameright-godot",),
    "lint": ("gameright-godot",),
    "shot": ("gameright-godot-shot",),
    "media": ("gameright-media",),
    "img": ("gameright-img",),
    "ship": ("gameright-godot",),
    "doc": ("gameright-core", "gameright-doc"),
    "setup": ("gameright-core",),
    "status": ("gameright-core", "gameright-prove"),
    "flow": ("gameright-core",),
    "watch": ("gameright-core",),
    "sweep": ("gameright-core",),
    "signal": ("gameright-signal",),
    "slice": ("gameright-core",),
}


def group_provider(group: str) -> str:
    """The distribution to install for a group with no commands."""
    return GROUP_PROVIDERS[group][0]
