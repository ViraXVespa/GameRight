## The orientation bundle: `gameright status orient`

A worker briefed onto a tree it has never seen grounds
itself the same way every time: what version is this,
what must the next changelog entry be named against,
which checks gate a landing here, and which prove
rules are in force. Left to explore, it spends its
first stretch of the run on `head`/`ls`/`cat` chains
re-deriving facts the tree already declares — and the
flow family's measurement (issue #552) is that a
packet-fed agent runs zero exploratory reads beyond
its packet. `gameright status orient` is the read that
serves those facts as one bundle, derived fresh at
brief time from the tree's own declared sources, each
fact naming the source it stands on — the status
packet's provenance discipline applied to the tree
itself. The bundle is a read, never a file: it is
derived at the run that asks, so it cannot freeze the
way a hand-maintained copy does.

The bundle carries four sections, each in one of
three states. A section is **read** when its declared
source stands and parses; **undeclared** when the
tree declares no such source — a named absence, never
an invented fact and never a failure on its own; and
**unreadable** when a source the tree does declare
cannot be read or parsed, its problems named. The
run's own state follows: **served** (at least one
section read, none unreadable) passes; **defective**
(any declared source unreadable) fails; and a tree
declaring none of the four sources is **refused**
outright — there is no orientation to serve, and an
empty bundle never passes vacuously.

- **The version line and changelog state**, from the
  changelog toolset's own machinery over the tree's
  declared changelog: the current version (the newest
  tag the changelog's base derivation accepts), the
  declared mode (pooled or sequential), the pending
  pool's count, and the label the pool derives —
  which is the label the next entry must be named
  against. The derivation's scope line prints with
  it, so a label derived over fewer entries than the
  pool holds says so on its face. Entry problems, or
  a mode line that does not parse, withhold the
  derived label: no derivation is served over a
  partial pool.
- **The landing declaration's check set**, resolved
  exactly as `landing-check` resolves it — a
  `--config` path first, then the `landing:` path in
  `design/status.yaml`, then `design/landing.yaml` —
  and parsed by the gate's own declaration parser.
  The bundle serves each check's name and declared
  command, in declaration order; the checks' fix
  text is the gate's business, not the bundle's.
  GameRight's own tree declares no landing set, so
  its bundle names that absence rather than
  inventing one.
- **The prove rules in force**, from
  `design/prove_rules.yaml` read by the prove
  family's own ruleset reader: the declared checks
  in declaration order, each with its enabled state
  and classes; the docs-size limit and its per-kind
  tiers; and the two standing baselines'
  banked-entry counts — `design/file-cap-baseline.json`
  (under the file cap the found module declares) and
  `design/docs-baseline.json` — plus the declared
  prove cases' count from `design/prove_cases.yaml`
  when it stands. A tree with no declared ruleset
  names the built-in defaults' home instead: the
  rules in force are the prove package's own, cited
  to their module, never copied into the bundle —
  a copy would drift from the rules it cites.
- **The rulings governing the point of work**, from
  the tree's decision record at
  `design/rulings.jsonl` (issue #743): one JSON
  record per ruling, each stated with its text,
  its author, the date it was recorded and the
  source it was recorded at, standing in a lifecycle
  — standing, proposed, retired (with its why kept),
  or superseded (by the chain the records name).
  Records scope by path glob and by surface
  (`issue:<n>`, `command:<words>`, `skill:<name>`).
  The section serves the standing rulings governing
  the paths and surfaces the caller names with
  `--path` / `--surface` — the whole tree's governing
  set when it names none — ranked most specific
  scope first, newest first within a tie (the one
  straight borrow from Atlas ADE, whose hook briefing
  proved the order). There is no count cap: a
  briefing budget in bytes holds what the ranking
  puts first, and the overflow is named by id, never
  silently cut. Proposed, retired and superseded
  rulings govern nothing and are counted, not served
  as rules. A ruling due for review is named beside
  the set: due when its governed files have moved
  since its last review (read from the tree's git
  history at the run) or when a review date it
  carries has passed — and where git cannot be read,
  the movement read is named unavailable rather than
  read as stillness.

`--json` prints the bundle itself as JSON instead of
the prose rendering, for a brief or a packet to carry
verbatim. The command is classified **read** in the
MCP access table: it executes nothing the tree
declares, writes nothing anywhere, and is safe to
serve to any briefed worker.

```
gameright status orient --root ~/workspace/GameRight
```
