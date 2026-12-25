## The row axis and the door axis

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
