# GameRight

[![PyPI version](https://img.shields.io/pypi/v/gameright.svg)](https://pypi.org/project/gameright/)
[![Python versions](https://img.shields.io/pypi/pyversions/gameright.svg)](https://pypi.org/project/gameright/)

[What is it?](docs/what-is-gameright.md) · [How it works](docs/how-it-works.md)

A portable **agent coding harness for game development**,
built to be token-efficient — a claim this project tests in
the open, negative results included. Its centre is one
discipline, and its tools are that discipline's printings:
a session works from a maintained index of what the project
knows — seeded from the project's map, changed only
through the tool, every change kept in a delta log —
and its context packet is built from the index, small
because the index is stingy. The design-doc system —
routes, code map, roadmap, tunables, kept in the project
— is the discipline's largest surface.

The tools around that centre share its visible half:
bounded commands, summaries instead of dumps, one RESULT
line per run; refusals that name their reason
rather than improvise a fallback; bypasses recorded as
labelled confessions — a baseline raise carrying its reason
and issue, a failed check its failure classes — never a
quiet pass. Their jobs are the ones an agent doing much of a
game's work needs: lookup, proof and evidence, design
documentation.

GameRight is organized so people can pick and choose:
subpackages split into **generic** tooling — useful to any
project — and **Godot-specific** tooling,
behind one CLI: `gameright` (short alias `gr`). The six
generic toolsets are the portable path: the harness works
on a Unity, Unreal, Godot, or custom-engine project — the
portable claim is proven once, its seams on the record ([docs/non-godot.md](https://github.com/ViraXVespa/GameRight/blob/main/docs/non-godot.md)).
The Godot toolsets are first-class packages, but they are
optional — they are not the identity. The MCP surface is
served, not just generated: `gameright doc mcp` runs an MCP
server over stdio — every command as a tool, dispatched
through the same handlers as the CLI — read-only by
default, with `--write` allowing the write commands.

A focused harness, not a framework or an IDE — the
narrowness is deliberate: every tool exists because a
need arose building a game with agents, and a new
one earns its place by being needed, not by completing a
taxonomy.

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

## Topic pages

| Page | What it answers |
| --- | --- |
| [where-it-came-from.md](https://github.com/ViraXVespa/GameRight/blob/main/README/where-it-came-from.md) | Where it came from |
| [the-toolsets.md](https://github.com/ViraXVespa/GameRight/blob/main/README/the-toolsets.md) | The toolsets |
| [how-the-tools-behave.md](https://github.com/ViraXVespa/GameRight/blob/main/README/how-the-tools-behave.md) | How the tools behave |
| [setup.md](https://github.com/ViraXVespa/GameRight/blob/main/README/setup.md) | Setup |
| [using-gameright-with-a-project.md](https://github.com/ViraXVespa/GameRight/blob/main/README/using-gameright-with-a-project.md) | Using GameRight with a project |
| [try-it-in-your-game.md](https://github.com/ViraXVespa/GameRight/blob/main/README/try-it-in-your-game.md) | Try it in your game |
| [token-efficiency-the-evidence-as-it-stands.md](https://github.com/ViraXVespa/GameRight/blob/main/README/token-efficiency-the-evidence-as-it-stands.md) | Token efficiency — the evidence, as it stands |
| [the-family.md](https://github.com/ViraXVespa/GameRight/blob/main/README/the-family.md) | The family |
| [documentation.md](https://github.com/ViraXVespa/GameRight/blob/main/README/documentation.md) | Documentation |

## Roadmap

The plan lives in [`design/roadmap.yaml`](https://github.com/ViraXVespa/GameRight/blob/main/design/roadmap.yaml), the
single source of truth; the block below is generated from it by
`gameright doc roadmap render`, and the full roadmap is
[ROADMAP.md](https://github.com/ViraXVespa/GameRight/blob/main/ROADMAP.md).

![roadmap](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/ViraXVespa/GameRight/main/roadmap-badge.json)

<!-- roadmap:begin -->
**128 of 139 pieces done (92%), and 0 in the holding pen (8 done), and 3 stretch items beyond the plan.**

█████████░ 92%

- P1 — The harness: 12 of 13 done (In Progress)
- P2 — Portability in practice: 3 of 3 done (Done)
- P3 — Reach and discovery: 0 of 0 done (Stretch)
- P4 — The completion programme: 35 of 40 done (In Progress)
- P5 — Signaling: 65 of 69 done (In Progress)
- P6 — The ground-up reassessment: 13 of 14 done (In Progress)
- Holding pen — 0 open (8 done), not yet assigned to a pillar

Full roadmap: [ROADMAP.md](ROADMAP.md)
<!-- roadmap:end -->
