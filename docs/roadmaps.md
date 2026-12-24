# Roadmaps: a worker's guide

You have landed in a project that tracks its plan with
`gameright doc roadmap`. This guide is everything you need to
work with that roadmap — what it is, how to read it, how to
change it — written for someone arriving cold. For the
flag-by-flag reference, see [doc.md](doc.md#gameright-doc-roadmap-initpillarmilestoneaddsetlistshowrendercheckissuessync);
this guide is the concepts and the everyday loop.

## What a roadmap is here

One file, `design/roadmap.yaml`, holds the plan itself — the
items, their prose, and the issues they cite. Everything else
— the progress block in the README, the full `ROADMAP.md`,
the badge — is **generated**: the plan from that file, and
each cited item's state derived live from the board (see the
next section). Never edit a generated output to change the
plan; edit the source (through the commands below) and
re-render. The commands are the same ones a human runs; there
is no separate agent API to learn, though the MCP path at the
end of this guide reaches the same handler.

The plan is made of **items** — one per piece of work — and
**groups** that items belong to. A group's state is **derived**
from its items, never written down: a group with no items is
*planned*, with items none of which has started is *audited*,
with some pieces started or done is *in progress*, and with
every piece done is *done*. (The *audited* step — splitting a
planned group into separate, planned, independently tackleable
items — is recommended but optional; nothing forces a group to
pause there. And *pending-verification* — built, confirmation
outstanding — never counts as done.)

An item's state **derives from the board**: an item cites the
GitHub issue(s) it tracks (`issue: 123`, or a list —
`issue: 123, 124`), and at generation time its state is
computed from those issues' live states — *done* when every
cited issue is closed, *in progress* when some are closed,
*planned* when none is. The board is the source of truth; the
roadmap is a view of it, and the `status:` stored in the
source is only the offline fallback. An item that cites no
issue must say why not: `manual:` carries the reason its state
is kept by hand, and its stored status is then its state by
declaration. `check` fails an item with neither — every
item's state needs a source of truth, the board or a stated
reason. (This is issue #260: a roadmap whose state is kept by
hand in the source freezes while work lands — the renders
agree with the source, and both disagree with reality.)

One stated exception runs the other way (issue #757): a
cited item whose work runs *ahead* of its issues — a
programme mid-flight whose single issue closes only at the
end — carries `ahead:` with the evidence its stored status
rests on. While the stored status stands ahead of the
derived state, derivation honors it as the item's state and
every surface names the stated form; the diagnosis carries
it as its own class, standing and named, apart from the
board-moved divergence. `done` stays the board's word
alone — no stated form makes an item done over an open
cited issue — and once the board catches up, the item
derives as usual and the mark states nothing.

**The label layer** (issue #465) rides on the same read. The
taxonomy labels a cited item's issues carry — the agreement
families `desk:<name>` and `state:<name>` — derive the
item's owner and workflow state at generation time, exactly
the way its progress derives from open/closed. `desk:` is
the *source* of ownership: the label says who owns the work,
and derivation renders it, never replaces it. A family
speaks when the cited issues carrying it agree on one value;
two values make the family *disputed* — the item carries no
value for it, and the drift read (`issues`) names the
disagreement rather than letting a value be picked
silently. A cited issue missing a family its siblings carry
does not block the agreement; the gap is reported as
labelling debt.

Two `needs:` live here, and they are different objects that
share a word — every mention in these docs says which one it
means. The item's **`needs:` field** (in the roadmap source)
names the item's gate: what the item waits on. The issues'
**`needs:` labels** (on GitHub; today only `needs:gpu`) are
resource markers: they say the work needs a serialized
resource. Resource markers follow a union rule, not the
agreement rule — an item carries the marker if *any* cited
issue carries it (if any part of the work needs the GPU, the
item's work queues on the GPU) — so partial marking is never
a dispute and never reported as one. Triage lines show an
item's markers, and a triage group's header derives the
batch qualifier from its members' markers: a batch is
GPU-serial iff any member item carries `needs:gpu`.

The agreed `state:` steers the item's *display* state — the
word `list` and `show` print — by a fixed precedence, first
match wins: **done** (every cited issue closed; the board
outranks every label, and a `state:` label still standing on
finished work is drift), then **gated** (the gate is named
by the item's `needs:` *field*), **standing**, **in-progress**
(agreed `state:in-flight`, or the board's own in-progress),
**buildable**, and finally the board's **planned**. Only the
display word follows this precedence: the progress state the
counts, percentages and badge stand on still derives from
the board alone, so nothing that mirrors progress can
disagree with it.

**The row axis** (issue #465, as re-keyed by the adoption
ruling of 2026-12-13) says where the work lives — and it is
*derived*, not labelled. (The labelled area axis it
replaces, `lane:`, is retired: the derivation does not read
it.) Each cited item's system row comes from this tree's
code-map (`design/code-map.md`) and its cited issues'
evidence, in two kinds, and every rendered triage line names
which kind it carries:

- **Measured** — a cited issue's closing PR exists: the PR
  diff's files map through the code-map; the row holding the
  majority of files is the issue's primary row, the rest are
  its satellites.
- **Predicted** — no closing PR yet: the row recorded on the
  issue itself, in the settled grammar: a record whose first
  line is `Row (predicted): <system-slug>`, followed by a
  `Satellites: <slugs>` line where the work is cross-row —
  or, instead of a row, an exception line: `Row: none —
  door:<name>` (doc/design-shaped work), `Row: none —
  programme`, or `Row: none — <the miss reason>`. The record
  stands in the issue *body* (issues born under the revised
  template) or in a single *migration derivation comment*;
  the wording is identical in both places. The `row:` label
  the filing/migration pass also applies is a filter *cache*
  only: it must agree with the record, and a disagreement is
  a derivation miss (below) — the label never outranks the
  record.

An item's row is the plurality of its cited issues' rows
(measured evidence breaks ties), with the other touched
rows as its satellites. `list --triage desk|state|row|door`
renders every item grouped by one axis — the view a backfill
or batching pass works from — and `show` names an item's
labels, gate, resource markers, row and door. The committed
renders (ROADMAP.md, the README block, the badge) stay at
summary granularity and carry none of this layer. When the
board cannot be read, no labels or rows derive either: the
same source-state, UNMEASURED note covers every axis, under
exactly the same contract (a partial read is no read). A
tree with no code-map degrades the *row axis alone*: the
output names it (`area axis UNMEASURED — rows not derived`),
and a merged-PR read that fails degrades measurement alone
the same way (`rows are predicted-only`), never silently.

The drift read reports both layers: disputed families,
partially labelled citations, `state:` labels the board
derivation contradicts (a gate label outliving closed work,
a gated item naming no gate — no `needs:` *field* —,
buildable work already in progress); the row axis's
*derivation misses* (a prediction a later measurement
contradicts, the `row:` cache label disagreeing with or
standing without its record, a recorded row the code-map
does not declare); and — from one unfiltered sweep read —
issues carrying only taxonomy labels that no item claims,
grouped by family: the holding-pen report a backfill pass
consumes. When the sweep cannot be read, the report says so
rather than passing over the gap silently.

The door axis (issue #469) is the row axis's twin for
doc-shaped work. An item whose cited issues touch no code
files derives its area from the tree's doors —
`design/routes.yaml`, one door per design doc, the same
file `prove load-graph` checks — with the same
predicted/measured discipline, from the same two reads (no
second board pass): **measured** from a closing PR's files
(the door whose design doc the diff amended), **predicted**
from the record's exception line, `Row: none — door:<name>`
— the population the row grammar already names as
door-keyed becomes a derived door, so `list --triage door`
groups it under its door instead of under "(none)". An
item with neither code files nor a design doc — programme
items, pure user-docs — derives no door: it renders its
area as the named exception class, `area: none — <the
record's reason>` (`programme`, say), never a guessed door.
A record naming a door the routes file does not declare is
a derivation miss, reported by the drift read like a row
miss. No routes file, or an unreadable one: the axis is
UNMEASURED and says so on the output, under the row axis's
own contract.

Rows and doors join through a declared table in the
adopting repo's design record: a door in
`design/routes.yaml` may carry a `systems:` list — the
code-map systems its doc governs — and a top-level
`doorless_systems:` list records the deliberate no-door
decisions. Where an item derives a row, the render also
names the row's governing door(s): the triage-by-row group
header carries them, and other lines name them as the
item's `(join)` door — the reading packet its batch
ingests. The join is checked like the code-map, but only
once a tree declares it (any `systems:` list, or the
`doorless_systems:` key): from then on, a row with no join
decision — no door declares it, and it is not declared
doorless — fails `check` in plain words, and a door naming
a system the code-map does not declare fails it too. A
tree that declares no join is judged on nothing here; its
renders say the join is not declared rather than imply one.

A door may also govern a coupled system's row — a system
whose code-map row stands in another tree's map by design
(issue #1376). A top-level `external_systems:` declaration
names each such system with the tree whose code map
carries its row (a mapping of system name to tree, or a
list of `system:` / `tree:` entries), and a door's join to
a system so declared is honoured: the judge records it as
an external join, naming the carrying tree. A join to a
system neither in the tree's own map nor so declared is
refused, and a system declared external while standing in
the tree's own map is a contradiction — the exception
stays a deliberate act stated as data, not prose on the
routes file's face.

`gameright doc roadmap batch --row <system>` assembles the
row-keyed batch packet — a batch owner's one ingestion: the
door card of the row's governing door(s) (name, doc,
`read_when`, and the design doc's own heading digest), the
code-map row, and the row's queue from the derivation —
every open item with its state, gate and resource markers
named, done items counted. Each line names the record it
was read from, and the packet closes with the derivation
notes, so a packet assembled from a degraded read says so
on its face. The packet refuses rather than assemble half
of itself: no `--row`, a row the code-map does not
declare, no readable routes file, a join declaration with
problems, or a row with no join decision — in a batch
context a row is never silently doorless. A row declared
doorless assembles without a door card, and says so.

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

Record work as it happens. For an item that cites issues,
the recording act is on GitHub — **close the issue**; the
item's state follows at the next generation, and there is no
status to remember to flip. Through `set` you maintain
everything else — the citation itself, the fallback status,
manual items' state — never by editing a render:

```bash
gameright doc roadmap set --id first-piece --issue 123     # tie to a GitHub issue
gameright doc roadmap set --id first-piece --issue 123,124 # or to several
gameright doc roadmap set --id new-idea --milestone M2     # out of the pen
gameright doc roadmap set --id hand-kept --manual "no board for this; reviewed weekly"
gameright doc roadmap set --id hand-kept --status done     # a manual item's state is its stored status
gameright doc roadmap render        # refresh every surface (derives live when it can)
gameright doc roadmap check         # prove nothing drifted
```

Useful `set` facts: an empty `--issue ""`, `--manual ""`,
`--ahead ""`, `--needs ""`, `--subgroup ""`, or `--want ""`
clears that field; an empty group flag (`--milestone ""`)
moves the item back to the holding pen; `--stretch false`
clears a stretch mark. Edits are surgical — comments and unrelated lines in
the source survive. Run `check` in CI: it fails on the
source's own defects — a malformed item, a broken citation,
a join that does not close — and on surfaces the landing
regeneration itself would refuse (the README markers gone
while the surfaces stand). A render that is merely *behind*
the source is not a failure: the surfaces are derived
content, and derived content pays no adjudication. The
check names each behind surface as a **regeneration note**
and passes; the auto-render workflow regenerates the
surfaces at landing and verifies the regeneration is
idempotent on the landed tree. You never owe a hand-render
inside a change to keep CI green — run `render` in a change
only when you want the refreshed surfaces reviewed as part
of it.

One subtlety the notes name for you: a note is stated
on the sitting judge's own basis. CI's `check` cannot read
the board (no signed-in `gh` there), so it judges the
surfaces against the source's **stored** statuses; a local
check with the board readable judges them against the
**derived** state. A surface can therefore read current
under one judge and behind under the other, and each note
says which basis it was read on and why the surface is
behind — the board moved since the render (the surfaces
still agree with the source as stored; the lag is the
stored statuses', and `render --sync-stored` is the bridge),
or your own source edits left it behind. A note is a report,
not a verdict: freshness never decides a check's outcome.

When you want the full reading — both judges at once —
`diagnose` performs it:

```bash
gameright doc roadmap diagnose        # both judges, causes named
gameright doc roadmap diagnose --fix  # apply the remedies it performs
```

It runs the check under both judges, names each surface's
freshness on each judge's basis with its cause, and lists
any stored-vs-derived divergence item by item with both
states. The divergence is the one failure diagnose still
names: a stored status the board has moved past is authored
source data the landing regeneration renders *from*, so no
regeneration settles it — `render --sync-stored` does, and
`--fix` applies it (and the plain render, when a surface is
behind on the stored basis) and re-runs both judges over
the fixed tree, so the report closes on the pair of
verdicts a fix must satisfy together. When the board cannot
be read, the diagnosis names no cause — the two cannot be
told apart offline — and reports the state UNMEASURED,
exactly as `check` degrades.

Two more item fields worth knowing: `needs:` records what an
item waits on (the CPU/GPU split is the motivating case), and
`group:` names a finer subgroup. In the what-remains lists,
a group's open work renders grouped by subgroup **only when**
its items actually split across more than one key — otherwise
it renders flat.

## The automated loop: tag → render

The loop above is the by-hand one. Once a roadmap is tied to
GitHub (items carrying `issue:`, group labels —
`milestone:<id>` or `pillar:<id>` — applied to the repo's
issues), GitHub drives the state itself:

```bash
# on GitHub: label new work with its group label; close issues as work lands
gameright doc roadmap render        # state derives live from the board
gameright doc roadmap check         # prove the surfaces carry the derived state
```

`list`, `show`, `render` and `check` read the board through
the `gh` CLI (the repo is `--repo owner/name`, or inferred
from the tree's git origin) and compute each cited item's
state on the spot; every output names the derivation — which
items' derived states differ from the stored fallback, or
that the board agrees. When the board cannot be read whole
(no `gh`, no inferable repo, no network, a cited issue that
does not answer), derivation degrades honestly: the surfaces
fall back to the stored statuses and the output **says so** —
"state NOT derived … source-state, UNMEASURED against the
board" — and `check` returns INFO for the derivation pass
instead of failing an offline run or silently passing it.
The stored statuses are the fallback, so keep them roughly
fresh: that is the one job `sync` still does on the status
side.

`sync` reads the same universe, through the same `gh`
discipline, and writes only the source:

- a linked issue that has **closed** pulls its item's stored
  status to `done` (for a multi-issue item, only when **all**
  its cited issues have closed) — the fallback stays fresh
  for offline reads;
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
reports a plain-words INFO and writes nothing. The drift
read (`issues`) stays the read-only way to see disagreements
— labels, citations, and board-vs-fallback state — without
acting on them.

## The native milestone field

The group tie has a second board surface beside the labels:
GitHub's native Milestone field. The adoption is a command,
built for any tree that carries a roadmap — a coupled
consumer adopts it against its own roadmap of record the
same way:

```bash
gameright doc roadmap milestones --dry-run   # show the acts; write nothing
gameright doc roadmap milestones             # perform them, verified by read-back
```

The roadmap stays the source; the milestones are its board
surface, derived from it. One milestone per declared group,
titled by the one derived form — `<group id>: <group
title>` (`P4: The completion programme`, `M1: Core
harness`) — the id riding in the title so the tie stays
programmatic, and a description on each adopted milestone
naming the derivation, so a reader on the board can tell it
is derived, and from what. A milestone that claims a group
under a stale title (the id's prefix, an old wording) is
renamed to the derived title; each **open** issue is
assigned to the milestone its roadmap tie names — the item
that cites it in its `issue:` field, and that item's group.
A closed issue's assignment is its history and is never
judged or touched.

What the derivation cannot settle, the adoption names for a
human and never resolves: a GitHub milestone no roadmap
group names, and an assignment with no tie behind it (the
issue is claimed by no item, or its item sits in the
holding pen). The act never deletes a milestone and never
clears an assignment. It is idempotent — a second run over
an adopted board changes nothing and says so — and its
verdict stands on a read-back of the board, not on the
writes' own say-so.

The drift read (`issues`) judges the field alongside
labels, citations and states: a group with no counterpart,
a milestone no group names, or an open issue whose
assignment differs from its tie is a named finding, so the
field cannot rot silently the way an unadopted tie does.
New issues take their milestone at filing — cite the issue
from its item, then run the adoption (or assign the derived
milestone by hand in the same form).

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
section of `ROADMAP.md` is a dated snapshot and never counts
as the document being behind; the landing regeneration
refreshes it with the rest.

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
the fields the renders preserved — restore each item's
`issue:` from the numbers the renders carried (the state then
derives again on its own), set the remaining statuses as best
the renders support, then `render` and `check`. The recreated
source will not reproduce the old renders byte-for-byte where
detail was lost; that gap is the honest cost, and `check`
passing on the new source is the bar.

## The MCP path

The same command is exposed over MCP through the **`gameright_doc`
root**: call the root with `op` set to `roadmap` and the command's
arguments beside it — the command's own `action` argument included,
unchanged — dispatching to the very same handler, so MCP and CLI
output cannot disagree. (The server's surface is roots×actions:
one root per command group, `op` naming the command. The
`gameright_server` root's `orient` op serves any op's full input
schema on demand.)

The server is **read-only by default**. Actions are classified
in the server's access table:

- **Reads** (allowed read-only): `list`, `show`, `check`,
  `issues` — and `sync` with `dry_run` set, which only reads.
- **Writes** (refused read-only, in plain words — the refusal
  names the command and how to start the server with `--write`):
  `init`, `pillar`, `milestone`, `add`, `set`, `render`, and
  `sync` without `dry_run` (it writes the source based on
  GitHub state).

Start the server with `--write` (`gameright doc mcp --write`)
only when you mean the caller to change roadmaps. A worked
example — creating a pillar-mode roadmap and its first pillar
through MCP-shaped calls, on a write-enabled server:

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "init", "mode": "pillars", "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "pillar", "id": "P1", "title": "Foundations",
                "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "add", "id": "first-piece", "title": "First piece",
                "pillar": "P1", "root": "/path/to/tree"}}}
{"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
  "name": "gameright_doc",
  "arguments": {"op": "roadmap", "action": "render", "root": "/path/to/tree"}}}
```

Each reply carries the command's own output text — the same
lines the CLI prints, `RESULT` line included. On a read-only
server the first call comes back with the refusal above and
nothing is written; the read actions still work, which is the
posture to use for status checks and reporting.
