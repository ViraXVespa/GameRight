# Installing GameRight

Part of [GameRight](../README.md). GameRight is nine
distributions on one unified version line, all live on PyPI:
the `gameright` metapackage plus eight toolset packages.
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
  `gameright-godot-shot`. The ship group ships inside
  `gameright-godot` (see [godot-ship.md](godot-ship.md)).
  One feature crosses toolsets: `shot movie`'s encode runs
  through gameright-media, declared as gameright-godot-shot's
  optional extra — `pip install "gameright-godot-shot[movie]"`
  completes it; a plain gameright-godot-shot install works
  without it, and only a movie encode asks for more.

Installing only gameright-core gives a working `gameright` CLI
(alias `gr`) carrying core's own six commands (`gameright doc
changelog`, `gameright prove deps`, `gameright doc mcp`,
`gameright setup ci`, `gameright setup starter`,
`gameright status packet`) plus its groups' `about` commands;
each installed toolset adds its groups.

A group whose toolset is not installed is not hidden: the
bare `gameright` menu lists it marked "not installed",
naming the distribution that adds it, and invoking the
group — with or without a command under it — answers in
plain words with the same install command instead of an
error. What you can run is exactly what you installed; what
you cannot run yet says how to get it.

## Generic only — the portable path

The six generic toolsets are the engine-free harness, for a
project on any engine (or none):

```
pip install gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
```

`gameright-core` comes with any of them. What that install
gets you, what it leaves behind, and the seams to know about
are on their own page: [non-godot.md](non-godot.md).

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
required dep is missing. The gate judges the install that is
actually running: it aggregates the per-toolset manifests of
the toolsets you installed, so on the generic-only path Godot
is never in its universe.
