# GameRight

[![PyPI version](https://img.shields.io/pypi/v/gameright.svg)](https://pypi.org/project/gameright/)
[![Python versions](https://img.shields.io/pypi/pyversions/gameright.svg)](https://pypi.org/project/gameright/)

A portable **agent coding harness for game development**,
built to be token-efficient — a claim this project tests in
the open, negative results included: a modular CLI with a
generated MCP surface for
lookup, proof and evidence, and design documentation — the jobs
an AI agent doing much of the work on a game needs, behind one
short-output command surface that leaves verifiable evidence
instead of flooding a session's context.

GameRight is organized so people can pick and choose: subpackages
split into **generic** tooling — useful to any project, on any
engine — and **Godot-specific** tooling, installable one toolset
at a time or all together, behind one CLI: `gameright` (short
alias `gr`). The six generic toolsets are the portable path:
install only those and the harness is built to work on a
Unity, Unreal, Godot, or custom-engine project — the
portable claim is proven once, and the proof's seams are on
the record ([docs/non-godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/non-godot.md)). The
Godot toolsets are
first-class packages, but they are optional — they are not the
identity. Every command is defined once, in its toolset; the CLI
parser, the MCP tool list, and the command catalog are all
generated from those definitions, and toolsets plug into
gameright-core's federated registry through the
`gameright.commands` entry point — a third-party toolset plugs in
the same way the built-in ones do.

The MCP surface is served, not just generated:
`gameright doc mcp` runs an MCP server over stdio — every command
as a tool, dispatched through the same handlers as the CLI —
read-only by default, with `--write` allowing the write commands.

This is a focused harness, not a framework or an IDE —
that narrowness is deliberate. Nothing here was designed up
front as a suite: every tool exists because a real need arose
while building a game with agents, and a new tool earns its
place by being needed, not by completing a taxonomy.

## Where it came from

This repo began as the rebuilt tooling for one game,
[WhatDwellsBelow](https://github.com/ViraXVespa/WhatDwellsBelow) —
which remains the worked example throughout the docs: looking
things up, proving changes, taking shots, shipping builds,
generating docs, each tool validated against the game's frozen
demo as the reference implementation. On 2026-12-07 the repo
was renamed to GameRight (the old name redirects here) and its
version line restarted at 0.1.0 — one unified line for the repo
and its packages alike. The reorganization that followed is
complete: every toolset below is its own package, and all ten
distributions are published on PyPI.

## The toolsets

| Distribution | Kind | What it's for | Docs |
|---|---|---|---|
| `gameright-core` | generic | The foundation: the CLI itself, the federated registry, the contract kit, generation, the deps and changelog machinery, the MCP server, `setup ci`/`setup starter`, and the status packet | [docs/core.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/core.md) |
| `gameright-look` | generic | Context packets and the find batch: look things up without dumping files | [docs/look.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/look.md) |
| `gameright-prove` | generic | The static checks and the diff-driven prove umbrella (the Godot runtime gates live in `gameright-godot`) | [docs/prove.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/prove.md) |
| `gameright-doc` | generic | The writing commands: patch, task, tunable, code-map, roadmap, prune | [docs/doc.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/doc.md) |
| `gameright-media` | generic | ffmpeg clip edits (with the compose layer) and placeholder SFX | [docs/media.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/media.md) |
| `gameright-img` | generic | The image commands over the imglib library, folded into the same distribution | [docs/img.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/img.md) |
| `gameright-signal` | generic | The excludable movement-signaling module: an append-only journal of movement events over the systems of record, the router that turns movement into signals, and the reconciler that checks the journal against the sources | [docs/signal.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/signal.md) |
| `gameright-godot` | Godot | The Godot halves of look and prove, the runtime gates, the lint writers, the ship group (release exports: Pages and itch.io targets), and the godot-qa kit, folded in | [docs/godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/godot.md) |
| `gameright-godot-shot` | Godot | Screenshots and image evidence through the shot protocol | [docs/godot-shot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/godot-shot.md) |
| `gameright-signal` | generic | The excludable signaling module: an append-only journal of movement over the systems of record, the router that turns movement into signals, and the reconciler that checks the journal against the sources — adopt it per repo or leave it out entire; `gameright-core` never imports it | [docs/signal.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/signal.md) |
| `gameright` (metapackage) | — | Installs every toolset at the unified version; a pure metapackage — pins only, no code of its own | — |

Installing only gameright-core gives a working CLI carrying core's
own commands; each installed toolset adds its groups, and every
group's `about` command describes the group and lists its commands
from the registry. The full generated reference is the
[command catalog](https://github.com/ViraXVespa/GameRight/blob/main/generated/catalog.md).

**Textbook parts, an assembly we couldn't find.** Every piece of
GameRight's signaling module is a known pattern — an append-only
journal, event sourcing, webhooks with a polling reconciler,
actuators that notify instead of acting. The claim is only the
assembly: a journal of movement alone, with no state store of its
own — every display live-resolves from the source, and the source
wins — a standing census of waits that got lost, and actuators
promoted one by one, each on its own evidence, all of it in a
module you can leave out entirely. It has since kept every event
through six machine replacements (restoring itself inside two
minutes each time), a GitHub rate limit, and a tunnel that died
every five minutes — and it caught two of its own defects through
its own signals, both fixed the same night.

## How the tools behave

Commands are built for agent callers as much as for people: stdout
stays short by default, every command ends with a single
machine-readable `RESULT` line that maps to its exit code, and
detail goes to run logs under `_logs/` that a summary command
reads back in brief. A target that is missing or unknown degrades
to a plain-words result — never a stack trace — and a missing
external program fails in plain words naming what to install.
Token efficiency is a design requirement, not a nicety: a fresh
session should be able to boot, find, and prove without
assembling context from hundreds of KB of routing docs.
Whether the requirement is met is measured, not asserted —
the record is [Token efficiency — the evidence, as it
stands](#token-efficiency--the-evidence-as-it-stands) below.

## Install

```
pip install --upgrade gameright          # everything, incl. the Godot toolsets
pip install --upgrade gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
                               # generic toolsets only — the portable
                               # path, for any engine (core comes with them)
```

All ten distributions are live on
[PyPI](https://pypi.org/project/gameright/), on the one
unified version line (the badge at the top shows the current
release); the metapackage pins the other nine at the
exact version, so the umbrella install is one tested combination.
Install into a virtual environment that belongs to the
project — [docs/install.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/install.md) states the
environment rule and the pick-and-choose details. The generic path on a
non-Godot project has its own page:
[docs/non-godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/non-godot.md).

## Setup

The tools shell out to external programs — ffmpeg, Godot,
Tesseract, and friends — and those programs are part of the setup,
not optional extras. They are declared per toolset, in each
toolset's own `deps.toml` ([deps.toml](https://github.com/ViraXVespa/GameRight/blob/main/deps.toml) at the root is
core's manifest and the field reference); setup is finished when
the gate says so:

```
gameright prove deps
```

It aggregates the manifests of the toolsets actually installed and
prints one line per dep that install needs — found, or MISSING
with how to get it — and fails while any required dep is absent.
A generic-only install is never asked for Godot; a full install is
checked against everything. The full story is
[docs/setup.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/setup.md).

## Using GameRight with a project

GameRight is installed tooling, not vendored code: a project
adopts the changelog discipline, the `design/` and `tools/data/`
surfaces the commands read, and — for Godot games — the shot
protocol its driver must implement. There are two starting
points, by where the project stands:

- **A brand-new project** starts on
  [docs/game-setup.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/game-setup.md):
  its opening section is the ordered route from an empty
  directory, each step in order and each step's page named.
  That page also describes the end state the route produces,
  section by section, including where DepthDriver's remit
  begins; most of its surfaces are engine-free, and
  [docs/non-godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/non-godot.md) covers the portable path
  on other engines.
- **A game repo that already exists** — its own layout,
  changelog, and history — starts on
  [docs/adopting.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/adopting.md),
  the incremental path: GameRight added file by file, nothing
  restructured.

## See it work first

[examples/sample-project/](https://github.com/ViraXVespa/GameRight/tree/main/examples/sample-project/) is a tiny
fictional game project whose paperwork is kept the GameRight
way. Clone this repo, `pip install --upgrade gameright`, and run these
three commands in that folder:

```
gameright prove contracts
gameright prove load-graph --root .
gameright doc roadmap check
```

The tool checks itself, the project's routing checks itself,
and the plan checks itself — each ends in a plain
`RESULT PASS`. Two minutes, nothing of yours at risk.

## Try it in your game

This prompt is for a game repo that already exists. (A
brand-new project starts on
[docs/game-setup.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/game-setup.md)'s
route instead — it begins from an empty directory.) Paste it
to the agent that works in your game repo. It installs
GameRight, follows the adoption guide's simple setup (no
restructuring), and reports back — the full setup that
restructures a repo into GameRight's layout happens only if
you say so.

<!-- try-it-prompt:start -->
```text
Set up GameRight in this game repo.

1. Install it: `pip install --upgrade gameright` (all toolsets). If this
   project is not a Godot project, install only the generic
   toolsets instead: `pip install --upgrade gameright-look
   gameright-prove gameright-doc gameright-media gameright-img`
   (gameright-core comes with any of them).
   Install the latest published release: GameRight is
   latest-always, and a setup runs the current release — pin
   the version only if I ask for a pin; a pin is a project's
   own choice, never a requirement. Then run `gameright --version`
   and keep the version for your report: a setup that cannot
   name its tool version cannot be reproduced or compared.
2. Read GameRight's adoption guide and follow it:
   https://github.com/ViraXVespa/GameRight/blob/main/docs/adopting.md
   Do the SIMPLE setup: the minimum viable steps first, then its
   numbered steps in order. Pass `--root` pointing at this repo
   to the commands that work on this repo's tree (the guide's
   rule 1 says when); the MCP server in step 4 takes no
   `--root`. Do not restructure this repo,
   rename its layout, or reformat its existing changelog or docs.
3. FULL setup is opt-in only: if — and only if — I say "full",
   also do the guide's full-tier section, which restructures this
   repo into GameRight's layout. (If this project is not a Godot
   project, do the guide's non-Godot full-tier section instead:
   it defines full for a package layout, and moves no code.)
   Without my explicit say-so, stop at simple.
4. Register the MCP surface with your agent host: the server
   is `gameright doc mcp` (stdio; read-only by default — add
   `--write` only if I ask). Verify it answers a tools/list
   before you finish. If your host cannot attach MCP servers
   at all, say so in your report; do not skip this step
   silently.
5. Run the guide's closing checks and report back: what you set
   up, the GameRight version from step 1, the check results,
   anything a step needs from me, and anything that did not
   work.
```
<!-- try-it-prompt:end -->

## Token efficiency — the evidence, as it stands

"Token-efficient" above is a claim this project tests in the
open, negative results included — the full record, per run,
stands in the benchmark rows under `benchmarks/results/`,
under the protocol in
[`benchmarks/README.md`](https://github.com/ViraXVespa/GameRight/blob/main/benchmarks/README.md), which also
states the publication rule: a number is quotable only when its
cell has at least three runs per arm on a current version.
What the evidence supports today, in the audit's qualified
wording:

> In one benchmark — one real third-party Godot RPG, one job,
> three runs per arm, GameRight 0.1.1, CLI surface only — a
> fully configured project used ~16% fewer median tokens than
> no harness on a precisely-specified job (break-even ~12.5
> similar jobs). On a loosely-worded version of the same job,
> and with light configuration under either wording, the
> harness used more tokens.

A second subject (attrs, the generic path) is measured on the
current version line in the same record, and two of the cell
families once listed here as still owed have since landed in
that record: the full-tier trial under the current
full-configuration definition, and the setup-cost replication
(both at 0.1.6). The one cell family still owed is the
MCP-enabled with-arms, tracked on the repo's issue board
(#188); until it lands, the qualified wording above is the
claim.

## Roadmap

The plan lives in [`design/roadmap.yaml`](https://github.com/ViraXVespa/GameRight/blob/main/design/roadmap.yaml), the
single source of truth; the block below is generated from it by
`gameright doc roadmap render`, and the full roadmap is
[ROADMAP.md](https://github.com/ViraXVespa/GameRight/blob/main/ROADMAP.md).

![roadmap](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/ViraXVespa/GameRight/main/roadmap-badge.json)

<!-- roadmap:begin -->
**105 of 134 pieces done (78%), and 0 in the holding pen (8 done), and 3 stretch items beyond the plan.**

████████░░ 78%

- P1 — The harness: 10 of 13 done (In Progress)
- P2 — Portability in practice: 3 of 3 done (Done)
- P3 — Reach and discovery: 0 of 0 done (Stretch)
- P4 — The completion programme: 35 of 40 done (In Progress)
- P5 — Signaling: 46 of 64 done (In Progress)
- P6 — The ground-up reassessment: 11 of 14 done (In Progress)
- Holding pen — 0 open (8 done), not yet assigned to a pillar

Full roadmap: [ROADMAP.md](ROADMAP.md)
<!-- roadmap:end -->

## The family

GameRight is one of three projects developed in tandem, all of
them being built with AI agents, in the open:
[WhatDwellsBelow](https://github.com/ViraXVespa/WhatDwellsBelow),
the game GameRight grew out of and its worked example, and
[DepthDriver](https://github.com/ViraXVespa/DepthDriver), the
local content pipeline the game's art and data are made with.

## Documentation

- [docs/](https://github.com/ViraXVespa/GameRight/blob/main/docs/README.md) — the usage documentation, one page
  per toolset.
- [docs/job-cycle.md](docs/job-cycle.md) — the job cycle
  (Gather, Understand, Implement, Prove): how a piece of work
  is run in a GameRight tree.
- [generated/catalog.md](https://github.com/ViraXVespa/GameRight/blob/main/generated/catalog.md) — the full command
  catalog, generated from the registry (with
  `generated/mcp_tools.json`, the MCP tool list).
- [CHANGELOG.md](https://github.com/ViraXVespa/GameRight/blob/main/CHANGELOG.md) — the release record;
  [changelog/README.md](https://github.com/ViraXVespa/GameRight/blob/main/changelog/README.md) specifies the
  mechanics.
- [docs/publishing.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/publishing.md) — how the nine
  distributions reach PyPI.
- [CONVENTIONS.md](https://github.com/ViraXVespa/GameRight/blob/main/CONVENTIONS.md) — the working conventions.
