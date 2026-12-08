# GameRight

A portable, token-efficient **agent coding harness for game
development**: a modular CLI with a generated MCP surface for
lookup, proof and evidence, and design documentation — the jobs
an AI agent doing much of the work on a game needs, behind one
short-output command surface that leaves verifiable evidence
instead of flooding a session's context.

GameRight is organized so people can pick and choose: subpackages
split into **generic** tooling — useful to any project, on any
engine — and **Godot-specific** tooling, installable one toolset
at a time or all together, behind one CLI: `gameright` (short
alias `gr`). The six generic toolsets are the portable path:
install only those and the harness works on a Unity, Unreal,
Godot, or custom-engine project. The Godot toolsets are
first-class packages, but they are optional — they are not the
identity. Every command is defined once, in its toolset; the CLI
parser, the MCP tool list, and the command catalog are all
generated from those definitions, and toolsets plug into
gameright-core's federated registry through the
`gameright.commands` entry point — a third-party toolset plugs in
the same way the built-in ones do.

This is a focused harness at 0.1.x, not a framework or an IDE —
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
complete: every toolset below is its own package, and all nine
distributions are published on PyPI.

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
pip install gameright          # everything, incl. the Godot toolsets
pip install gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
                               # generic toolsets only — the portable
                               # path, for any engine (core comes with them)
```

All nine distributions are live on PyPI at 0.1.0, on the one
unified version line; the metapackage pins the other eight at the
exact version, so the umbrella install is one tested combination.
From a checkout, and for the pick-and-choose details:
[docs/install.md](docs/install.md). The generic path on a
non-Godot project has its own page:
[docs/non-godot.md](docs/non-godot.md).

## Setup

The tools shell out to external programs — ffmpeg, Godot,
Tesseract, and friends — and those programs are part of the setup,
not optional extras. They are declared once in
[deps.toml](deps.toml); setup is finished when the gate says so:

```
gameright prove deps
```

It prints one line per declared dep — found, or MISSING with how
to get it — and fails while any required dep is absent. One
honesty note: the manifest is a single repo-wide declaration
today, so the gate also checks for programs only some toolsets
need (Godot among them) — on the generic-only path, read it as a
full-machine checklist, as [docs/non-godot.md](docs/non-godot.md)
spells out. The full story is [docs/setup.md](docs/setup.md).

## Using GameRight with a project

GameRight is installed tooling, not vendored code: a project
adopts the changelog discipline, the `design/` and `tools/data/`
surfaces the commands read, and — for Godot games — the shot
protocol its driver must implement.
[docs/game-setup.md](docs/game-setup.md) walks through a game
project's adoption, including where DepthDriver's remit begins;
most of its surfaces are engine-free, and
[docs/non-godot.md](docs/non-godot.md) covers the portable path
on other engines.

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
