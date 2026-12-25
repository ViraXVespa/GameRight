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

## Topic pages

| Page | What it answers |
| --- | --- |
| [where-it-came-from.md](README/where-it-came-from.md) | Where it came from |
| [the-toolsets.md](README/the-toolsets.md) | The toolsets |
| [how-the-tools-behave.md](README/how-the-tools-behave.md) | How the tools behave |
| [install.md](README/install.md) | Install |
| [setup.md](README/setup.md) | Setup |
| [using-gameright-with-a-project.md](README/using-gameright-with-a-project.md) | Using GameRight with a project |
| [see-it-work-first.md](README/see-it-work-first.md) | See it work first |
| [try-it-in-your-game.md](README/try-it-in-your-game.md) | Try it in your game |
| [token-efficiency-the-evidence-as-it-stands.md](README/token-efficiency-the-evidence-as-it-stands.md) | Token efficiency — the evidence, as it stands |
| [roadmap.md](README/roadmap.md) | Roadmap |
| [the-family.md](README/the-family.md) | The family |
| [documentation.md](README/documentation.md) | Documentation |
