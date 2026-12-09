# Roadmaps: a worker's guide

You have landed in a project that tracks its plan with
`gameright doc roadmap`. This guide is everything you need to
work with that roadmap — what it is, how to read it, how to
change it — written for someone arriving cold. For the
flag-by-flag reference, see [doc.md](doc.md#gameright-doc-roadmap-initpillarmilestoneaddsetlistshowrendercheckissuessync);
this guide is the concepts and the everyday loop.

## What a roadmap is here

One file, `design/roadmap.yaml`, is the single source of truth
for the project's plan. Everything else — the progress block in
the README, the full `ROADMAP.md`, the badge — is **generated
from that file**. Never edit a generated output to change the
plan; edit the source (through the commands below) and
re-render. The commands are the same ones a human runs; there
is no separate agent API to learn, though the MCP path at the
end of this guide reaches the same handler.

The plan is made of **items** — one per piece of work — and
**groups** that items belong to. An item's state is what you
record; a group's state is **derived** from its items, never
written down: a group with no items is *planned*, with items
none of which has started is *audited*, with some pieces
started or done is *in progress*, and with every piece done is
*done*. (The *audited* step — splitting a planned group into
separate, planned, independently tackleable items — is
recommended but optional; nothing forces a group to pause
there. And *pending-verification* — built, confirmation
outstanding — never counts as done.)

Items that belong to no group yet sit in the **holding pen**:
the landing spot for new findings and ideas before anyone
decides where they belong. Pen items count in no group's
progress; surfaces count them separately — and the count a
surface headlines is the pen's *unfinished* items, with any
finished pen work noted beside it (like "1 in the holding pen
(4 done)"), so done work never reads as still outstanding.

## The first decision: the mode

A roadmap is one of two shapes, declared by its `mode:` line
(absent means milestones). **Choose before you start** — the
shapes do not layer, and converting later means regrouping
every item by hand.

- **Milestone mode** (`mode: milestones`) — the groups are
  milestones, worked primarily in sequence: M1, then M2, then
  M3, toward the final milestone by the end of the roadmap
  period. Choose it when the work is a *path*: stages that
  unlock each other, a deadline at the end. Items name their
  group with `milestone:`.
- **Pillar mode** (`mode: pillars`) — the groups are pillars,
  worked across simultaneously; completing all of them by the
  end of the period is the goal. Choose it when the work is a
  *front*: parallel themes with no real sequence between them.
  Items name their group with `pillar:`; there is no milestone
  layer.

If a roadmap you inherit declares neither, it is milestone
mode. If it carries the retired layered shape — milestones
with a `pillar:` field — the tool refuses it in plain words
naming the conversion; that refusal is your cue to pick the
one honest shape and regroup.

## Starting from nothing

```bash
gameright doc roadmap init                     # milestone mode (the default)
gameright doc roadmap init --mode pillars      # pillar mode
```

`init` writes a starter `design/roadmap.yaml` (declaring the
mode, so the choice is on the record). It refuses, writing
nothing, when a roadmap already exists. The README progress
markers are yours to place: put the pair
`<!-- roadmap:begin -->` / `<!-- roadmap:end -->` where the
rendered block should live in your README (before the first
`##` heading, or at the end, are the usual spots) before the
first `render` — `render` refuses in plain words while they
are absent and writes nothing.

Then declare the groups and the first items:

```bash
gameright doc roadmap milestone --id M1 --title "Core harness"
gameright doc roadmap pillar --id P1 --title "Foundations"        # pillar mode
gameright doc roadmap add --id first-piece --title "First piece" --milestone M1
gameright doc roadmap add --id side-quest --title "Side quest" --pillar P1   # pillar mode
gameright doc roadmap add --id new-idea --title "New idea"        # no group: the holding pen
gameright doc roadmap render
```

`render` generates the README block, `ROADMAP.md`, and
`roadmap-badge.json` (a shields.io endpoint badge carrying the
derived counts; embed it with the one-liner in
[doc.md](doc.md)). Commit the source and the renders together.

## The everyday loop

Read before you write:

```bash
gameright doc roadmap list          # the whole plan, groups and items
gameright doc roadmap show --id first-piece   # one item or group, in full
gameright doc roadmap show          # the roadmap itself: mode, counts, pace
gameright doc roadmap check         # source valid? renders current?
```

Record work as it happens — through `set`, never by editing a
render:

```bash
gameright doc roadmap set --id first-piece --status in-progress
gameright doc roadmap set --id first-piece --status done
gameright doc roadmap set --id new-idea --milestone M2     # out of the pen
gameright doc roadmap set --id first-piece --issue 123     # tie to a GitHub issue
gameright doc roadmap render        # refresh every surface
gameright doc roadmap check         # prove nothing drifted
```

Useful `set` facts: an empty `--issue ""`, `--needs ""`,
`--subgroup ""`, or `--want ""` clears that field; an empty
group flag (`--milestone ""`) moves the item back to the
holding pen; `--stretch false` clears a stretch mark. Edits
are surgical — comments and unrelated lines in the source
survive. Run `check` in CI: it fails when a render is stale,
which is how a hand-edited README block gets caught.

Two more item fields worth knowing: `needs:` records what an
item waits on (the CPU/GPU split is the motivating case), and
`group:` names a finer subgroup. In the what-remains lists,
a group's open work renders grouped by subgroup **only when**
its items actually split across more than one key — otherwise
it renders flat.

## The automated loop: tag → sync → render

The loop above is the manual one — you flip each status
yourself. Once a roadmap is tied to GitHub (items carrying
`issue:`, group labels — `milestone:<id>` or `pillar:<id>` —
applied to the repo's issues), GitHub can drive it instead:

```bash
# on GitHub: label new work with its group label; close issues as work lands
gameright doc roadmap sync          # pull that state into the source
gameright doc roadmap render        # refresh every surface
gameright doc roadmap check         # prove nothing drifted
```

`sync` reads the labelled issues and the issues your items
name, through the `gh` CLI, and writes only the source:

- a linked issue that has **closed** pulls its item to
  `done` — no more remembering to flip statuses by hand;
- a labelled issue **no item claims** is imported into the
  holding pen (title and `issue:` from the issue, status
  from its state), with its group label reported as the
  suggested assignment. Sync never assigns a group itself —
  the pen is the honest place for unassigned work, and
  assigning it is still your `set` call;
- an **open issue under a done item** is reported as a
  conflict for a human. Sync never flips a done item back.

Run `sync --dry-run` first whenever you want to see the pull
before it lands — it prints exactly what would change and
writes nothing. Sync is idempotent (a second run over
unchanged GitHub state changes nothing and says so), and a
degraded sync — no `gh`, no network, no inferable repo —
reports a plain-words INFO and writes nothing. `render` and
`check` never touch the network: sync is the deliberate act
that pulls GitHub in, and the drift read (`issues`) stays
the read-only way to see disagreements without acting on
them.

## Stretch work and deadlines

**Stretch** is the bonus beyond the plan. Mark a group or an
item `stretch: true` (an item is stretch when it or its group
is):

```bash
gameright doc roadmap milestone --id M4 --title "Bonus round" --stretch true
gameright doc roadmap set --id side-quest --stretch true
```

While any non-stretch item is open, stretch work is **excluded
from every total, percentage and the badge**, and shown
separately — "beyond the plan". When the last non-stretch item
completes, the roadmap enters its **stretch phase**: stretch
work joins the counts and the summaries say so. In milestone
mode this is the set-milestone-plus-bonus shape; in pillar
mode, stretch pillars track side work to pick up
opportunistically or after the normal pillars clear.

**Deadlines**: give the roadmap a period with top-level dates
in the source:

```yaml
mode: milestones
start: 2026-01-01
deadline: 2026-03-31
```

(Per-group `by: YYYY-MM-DD` dates exist too, but they are
display-only targets.) With both dates set, `list`, `show`
with no `--id`, and `ROADMAP.md` carry a **pace read**, always
labelled an estimate: expected progress by now against actual
— ahead / on pace / behind by ~N items — plus an estimated
completion date from the current burn rate. Deadline only:
days remaining, items remaining, and the rate needed, with no
verdict. Nothing completed yet: "no pace yet", no invented
date. Treat the read as what it says it is — a fussy
estimation that counts pieces, not difficulty. The pace
section of `ROADMAP.md` is a dated snapshot and is exempt from
the staleness check; re-render to refresh it.

## If the source is lost

The renders are generated *from* the source, but they are not
useless without it. What survives in `ROADMAP.md` and the
README block:

- every item's id, title, and `want` text, grouped by group;
- which items are done (the Completed section) and which are
  open (What remains), and each pen item;
- stretch items (their own section, or folded into the counts
  in the stretch phase), and the group titles and states;
- linked issue numbers, shown as `#123` beside items.

What does **not** survive: statuses finer than done/open
(in-progress vs planned vs pending-verification), `needs:` and
subgroup keys, stretch marks on groups whose items are all
done, the mode line itself (though pillar-mode renders say
"pillar" throughout), and the start/deadline dates (the pace
snapshot shows the read as of its date, not the inputs).

To recreate: write a fresh `design/roadmap.yaml` in the
documented block style — mode first, groups, then items with
the fields the renders preserved — set statuses as best the
renders support, then `render` and `check`. The recreated
source will not reproduce the old renders byte-for-byte where
detail was lost; that gap is the honest cost, and `check`
passing on the new source is the bar.

## The MCP path

The same command is exposed over MCP as the tool
**`gameright_doc_roadmap`** — one tool per command, arguments
matching the CLI's flags, dispatching to the very same handler,
so MCP and CLI output cannot disagree.

The server is **read-only by default**. Actions are classified
in the server's access table:

- **Reads** (allowed read-only): `list`, `show`, `check`,
  `issues` — and `sync` with `dry_run` set, which only reads.
- **Writes** (refused read-only, in plain words — "this server
  is read-only… start it with --write to allow changes"):
  `init`, `pillar`, `milestone`, `add`, `set`, `render`, and
  `sync` without `dry_run` (it writes the source based on
  GitHub state).

Start the server with `--write` (`gameright mcp --write`) only
when you mean the caller to change roadmaps. A worked example —
creating a pillar-mode roadmap and its first pillar through
MCP-shaped calls, on a write-enabled server:

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
  "name": "gameright_doc_roadmap",
  "arguments": {"action": "init", "mode": "pillars", "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
  "name": "gameright_doc_roadmap",
  "arguments": {"action": "pillar", "id": "P1", "title": "Foundations",
                "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
  "name": "gameright_doc_roadmap",
  "arguments": {"action": "add", "id": "first-piece", "title": "First piece",
                "pillar": "P1", "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
  "name": "gameright_doc_roadmap",
  "arguments": {"action": "render", "root": "/path/to/tree"}}}
```

Each reply carries the command's own output text — the same
lines the CLI prints, `RESULT` line included. On a read-only
server the first call comes back with the refusal above and
nothing is written; the read actions still work, which is the
posture to use for status checks and reporting.
