# Lantern Hollow — a GameRight sample project

**The two-minute tour.** This is a tiny fictional game project —
a two-room puzzle adventure that does not exist — whose paperwork
is kept the GameRight way, so you can watch the tools work on a
real (if small) tree instead of reading claims about them.

You need Python 3.11+ and GameRight installed:

```bash
pip install --upgrade gameright
cd examples/sample-project
```

Then run the three commands:

```bash
gameright prove contracts
gameright prove load-graph --root .
gameright doc roadmap check
```

What each one proves is written up under
[What just happened](#what-just-happened) below, with the real
output from the run that produced this page's roadmap.

## The project

Lantern Hollow is a puzzle adventure about carrying a lit
lantern through a garden of mechanical gates: light opens some
paths and closes others. Two rooms, one lantern, no combat.
Its design lives in [design/](design/) — an
[overview](design/overview.md) and a
[controls sketch](design/controls.md) — and its plan lives in
[design/roadmap.yaml](design/roadmap.yaml), the single source
of truth the roadmap block below is generated from.

<!-- roadmap:begin -->
**1 of 4 pieces done (25%), and 1 in the holding pen.**

███░░░░░░░ 25%

- M1 — First playable: 1 of 2 done (In Progress)
- M2 — Polish and release: 0 of 2 done (Audited)
- Holding pen — 1 not yet assigned to a milestone

Full roadmap: [ROADMAP.md](ROADMAP.md)
<!-- roadmap:end -->

## What just happened

Real output, from running the three commands in this folder
(GameRight 0.2.3):

**1. The tool checks itself.**

```text
$ gameright prove contracts
contracts: 84 commands checked
every handler resolves, every command is in the CLI parser, MCP tool names are unique
RESULT PASS commands=84 problems=0
```

Every registered command resolves to a real
handler and is present in the CLI parser — the catalogue cannot
claim a command the tool does not have. (84 commands in the
0.2.3 run captured above; the count is the registry's size at
the version you run, and grows as commands are added — a
higher count on a newer install is the tool growing, not a
wrong install.)

**2. The project's paperwork checks itself.**

```text
$ gameright prove load-graph --root .
load-graph: 3 doors, 0 jobs, 0 gates, 3 design docs, 0 routes buckets declared
load-graph: design/README.md declares no kind vocabulary in a status key — the design docs' Status headers are not judged
index design/README.md: 3 rows, 2 docs
every routed doc exists and every design doc is routed
every index row resolves and every indexed folder's docs carry a row
RESULT PASS doors=3 jobs=0 docs=3 buckets=0 untruthful=0 problems=0 indexes=1 index_rows=3
```

`design/routes.yaml` routes every design doc to a door, and
this gate enforces it both ways: a routed file must exist, and
every design doc must be routed. Try breaking it — add a stray
`design/unrouted.md` and run the command again:

```text
load-graph: 3 doors, 0 jobs, 0 gates, 4 design docs, 0 routes buckets declared
load-graph: design/README.md declares no kind vocabulary in a status key — the design docs' Status headers are not judged
index design/README.md: 3 rows, 3 docs
FAIL	design doc not routed in routes.yaml: design/unrouted.md
FAIL	doc carries no row in design/README.md: design/unrouted.md
RESULT FAIL doors=3 jobs=0 docs=4 buckets=0 untruthful=0 problems=2 indexes=1 index_rows=3
```

That plain-words failure is the point: the index cannot
silently drift away from the documents it indexes.

**3. The plan checks itself.**

```text
$ gameright doc roadmap check
roadmap ok: 2 milestone(s), 4 item(s), 1 done, 1 in the holding pen
RESULT PASS action=check milestones=2 items=4 done=1 pen=1 pen_done=0 problems=0
```

`design/roadmap.yaml` is the plan's single source of truth;
the roadmap block in this README, `ROADMAP.md`, and
`roadmap-badge.json` are all generated from it. Edit an item's
status by hand in a generated file and this check fails —
change it through `gameright doc roadmap set` and
`gameright doc roadmap render` instead. The full loop is in
the [roadmaps guide](../../docs/roadmaps.md).

**Upkeep:** the outputs on this page are release-stamped
captures, pasted from an actual run of the release named at
the top of this section. Any change to what a command prints —
or to how many commands the registry holds — makes them
stale, so they are recaptured, never hand-corrected, as part
of the release sweep that refreshes the repo's other stamped
surfaces.

## Where to go next

- Adopt the system in your own project: the
  [adoption worksheet](../../docs/adopting.md) walks it surface
  by surface, or `gameright setup starter` lays the whole
  system down in one run.
- Browse what else the tool does: the
  [generated catalogue](../../generated/catalog.md) lists every
  command, and the [showcase issue](https://github.com/ViraXVespa/GameRight/issues/145)
  tracks the browsable showroom being built from it.
