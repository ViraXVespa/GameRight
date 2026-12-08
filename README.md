# GameRight

An organic, need-driven collection of tools for agentic game
development.

Every tool here exists because a real need arose while building a
game with AI agents doing much of the work: looking things up without
flooding a session's context, proving a change did what it claims,
taking screenshots as evidence, shipping a build, keeping docs and
changelogs honest. Nothing was designed up front as a suite — the
collection grew tool by tool as the needs appeared, and it is
expected to keep expanding the same way. A new tool earns its place
by being needed, not by completing a taxonomy.

The collection is organized so people can pick and choose which
toolsets they take: subpackages split into **generic** tooling —
useful to any project — and **Godot-specific** tooling, installable
one toolset at a time or all together, behind one CLI: `gameright`
(short alias `gr`). Every command is defined once, in its toolset;
the CLI parser, the MCP tool list, and the command catalog are all
generated from those definitions, and toolsets plug into
gameright-core's federated registry through the
`gameright.commands` entry point — a third-party toolset plugs in
the same way the built-in ones do.

## Where it came from

This repo began as WhatDwellsBelow-tools, the rebuilt tooling for
the game What Dwells Below. The game's demo grew its tools inside
its own repo (now
[WhatDwellsBelow-demo](https://github.com/ViraXVespa/WhatDwellsBelow-demo));
this repo rebuilt them — the same jobs: looking things up, proving
changes, taking shots, shipping builds, generating docs — as one
token-efficient command surface, each tool validated against the
frozen demo as the reference implementation. On 2026-12-07 the repo
was renamed to GameRight (the old name redirects here) and its
version line restarted at 0.1.0 — one unified line for the repo and
its packages alike. The reorganization that followed is complete:
every toolset below is its own package, and all nine distributions
are published on PyPI.

## The toolsets

| Distribution | Kind | What it's for | Docs |
|---|---|---|---|
| `gameright-core` | generic | The foundation: the CLI itself, the federated registry, the contract kit, generation, the deps and changelog machinery | [docs/core.md](docs/core.md) |
| `gameright-look` | generic | Context packets and the find batch: look things up without dumping files | [docs/look.md](docs/look.md) |
| `gameright-prove` | generic | The static checks and the diff-driven prove umbrella | [docs/prove.md](docs/prove.md) |
| `gameright-doc` | generic | The writing commands: patch, task, tunable, code-map, prune | [docs/doc.md](docs/doc.md) |
| `gameright-media` | generic | ffmpeg clip edits (with the compose layer) and placeholder SFX | [docs/media.md](docs/media.md) |
| `gameright-img` | generic | The image commands over the imglib library, folded into the same distribution | [docs/img.md](docs/img.md) |
| `gameright-godot` | Godot | The Godot halves of look and prove, the runtime gates, the lint writers, and the godot-qa kit, folded in | [docs/godot.md](docs/godot.md) |
| `gameright-godot-shot` | Godot | Screenshots and image evidence through the shot protocol | [docs/godot-shot.md](docs/godot-shot.md) |
| `gameright` (metapackage) | — | Installs every toolset at the unified version; also carries the ship group (web export) itself | [docs/godot-ship.md](docs/godot-ship.md) |

Installing only gameright-core gives a working CLI carrying core's
own commands; each installed toolset adds its groups, and every
group's `about` command describes the group and lists its commands
from the registry. The full generated reference is the
[command catalog](generated/catalog.md).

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

## Install

```
pip install gameright          # everything, at the unified version
pip install gameright-look     # …or only the toolsets you need
```

All nine distributions are live on PyPI at 0.1.0, on the one
unified version line; the metapackage pins the other eight at the
exact version, so the umbrella install is one tested combination.
From a checkout, and for the pick-and-choose details:
[docs/install.md](docs/install.md).

## Setup

The tools shell out to external programs — Godot, ffmpeg,
Tesseract, and friends — and those programs are part of the setup,
not optional extras. They are declared once in
[deps.toml](deps.toml); setup is finished when the gate says so:

```
gameright prove deps
```

It prints one line per declared dep — found, or MISSING with how
to get it — and fails while any required dep is absent. The full
story is [docs/setup.md](docs/setup.md).

## Using GameRight with a game project

GameRight is installed tooling, not vendored code: a game repo
adopts the changelog discipline, the `design/` and `tools/data/`
surfaces the commands read, and — for Godot games — the shot
protocol its driver must implement.
[docs/game-setup.md](docs/game-setup.md) walks through it,
including where DepthDriver's remit begins. For a game repo
that already exists — its own layout, changelog, and history —
[docs/adopting.md](docs/adopting.md) is the incremental path.

## Try it in your game

Paste this prompt to the agent that works in your game repo.
It installs GameRight, follows the adoption guide's simple
setup (no restructuring), and reports back — the full setup
that restructures a repo into GameRight's layout happens only
if you say so.

<!-- try-it-prompt:start -->
```text
Set up GameRight in this game repo.

1. Install it: `pip install gameright` (all toolsets). If this
   project is not a Godot project, install only the generic
   toolsets instead: `pip install gameright-core gameright-look
   gameright-prove gameright-doc gameright-media gameright-img`.
2. Read GameRight's adoption guide and follow it:
   https://github.com/ViraXVespa/GameRight/blob/main/docs/adopting.md
   Do the SIMPLE setup: the minimum viable steps first, then its
   numbered steps in order. Pass `--root` pointing at this repo
   to every GameRight command. Do not restructure this repo,
   rename its layout, or reformat its existing changelog or docs.
3. FULL setup is opt-in only: if — and only if — I say "full",
   also do the guide's full-tier section, which restructures this
   repo into GameRight's layout. Without my explicit say-so, stop
   at simple.
4. Run the guide's closing checks and report back: what you set
   up, the check results, anything a step needs from me, and
   anything that did not work.
```
<!-- try-it-prompt:end -->

## Documentation

- [docs/](docs/README.md) — the usage documentation, one page
  per toolset.
- [generated/catalog.md](generated/catalog.md) — the full command
  catalog, generated from the registry (with
  `generated/mcp_tools.json`, the MCP tool list).
- [CHANGELOG.md](CHANGELOG.md) — the release record;
  [changelog/README.md](changelog/README.md) specifies the
  mechanics.
- [docs/publishing.md](docs/publishing.md) — how the nine
  distributions reach PyPI.
- [CONVENTIONS.md](CONVENTIONS.md) — the working conventions.
