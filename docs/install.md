# Installing GameRight

Part of [GameRight](../README.md). GameRight is nine
distributions on one unified version line, all live on PyPI at
0.1.0: the `gameright` metapackage plus eight toolset packages.
Take all of it, or only the toolsets you need — every toolset
stands on `gameright-core`, and the CLI surface you get is
exactly the toolsets you installed.

## Everything

```
pip install gameright
```

The metapackage pins the other eight at the exact version, so
the umbrella install is one tested combination; matched
versions are the supported configuration for partial installs
too.

## Pick and choose

```
pip install gameright-core      # the CLI and core's own commands
pip install gameright-look      # …plus whichever toolsets you need
```

- Generic toolsets: `gameright-core`, `gameright-look`,
  `gameright-doc`, `gameright-prove`, `gameright-media`,
  `gameright-img`.
- Godot-specific toolsets: `gameright-godot`,
  `gameright-godot-shot` — plus the ship group, which ships in
  the `gameright` metapackage distribution itself (see
  [godot-ship.md](godot-ship.md)).

Installing only gameright-core gives a working `gameright` CLI
(alias `gr`) carrying core's own commands (`gameright doc
changelog`, `gameright prove deps`); each installed toolset
adds its groups.

## Generic only — the portable path

The six generic toolsets are the engine-free harness, for a
project on any engine (or none):

```
pip install gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
```

`gameright-core` comes with any of them. What that install
gets you, what it leaves behind, and the seams to know about
(the deps gate is one repo-wide manifest today) are on their
own page: [non-godot.md](non-godot.md).

## From a checkout

Working on GameRight itself, install from the repo — the core
package first, then the rest (the metapackage pulls them in):

```
pip install ./packages/gameright-core
pip install .            # or pip install -e . when hacking on it

gameright                # list the phase groups
gameright look about
gr prove contracts       # `gr` is the short alias
```

Tests (with the packages installed, as CI installs them):
`python3 -m unittest discover -s tests` plus each package's
own suite under `packages/*/tests`.

## After installing

The tools shell out to external programs (ffmpeg, Godot,
Tesseract, …) that pip cannot install for you. Setup is a
requirement, not an option — see [setup.md](setup.md), and
finish with `gameright prove deps`, which fails while any
required dep is missing. On the generic-only path, the gate
reads the one repo-wide manifest, Godot included — read the
seams note in [non-godot.md](non-godot.md) before treating
its verdict as your install's report card.
