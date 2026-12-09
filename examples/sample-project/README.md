# Lantern Hollow — a GameRight sample project

**The two-minute tour.** This is a tiny fictional game project —
a two-room puzzle adventure that does not exist — whose paperwork
is kept the GameRight way, so you can watch the tools work on a
real (if small) tree instead of reading claims about them.

You need Python 3.11+ and GameRight installed:

```bash
pip install gameright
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
(GameRight 0.1.6):

**1. The tool checks itself.**

```text
$ gameright prove contracts
contracts: 80 commands checked
every handler resolves, every command is in the CLI parser, MCP tool names are unique
RESULT PASS commands=80 problems=0
```

Every one of the 79 registered commands resolves to a real
handler and is present in the CLI parser — the catalogue cannot
claim a command the tool does not have.

**2. The project's paperwork checks itself.**

```text
$ gameright prove load-graph --root .
load-graph: 3 doors, 0 jobs, 0 gates, 3 design docs
every routed doc exists and every design doc is routed
RESULT PASS doors=3 jobs=0 docs=3 problems=0
```

`design/routes.yaml` routes every design doc to a door, and
this gate enforces it both ways: a routed file must exist, and
every design doc must be routed. Try breaking it — add a stray
`design/unrouted.md` and run the command again:

```text
load-graph: 3 doors, 0 jobs, 0 gates, 4 design docs
FAIL	design doc not routed in routes.yaml: design/unrouted.md
RESULT FAIL doors=3 jobs=0 docs=4 problems=1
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

## Where to go next

- Adopt the system in your own project: the
  [adoption worksheet](../../docs/adopting.md) walks it surface
  by surface, or `gameright setup starter` lays the whole
  system down in one run.
- Browse what else the tool does: the
  [generated catalogue](../../generated/catalog.md) lists every
  command, and the [showcase issue](https://github.com/ViraXVespa/GameRight/issues/145)
  tracks the browsable showroom being built from it.
