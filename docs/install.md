# Installing GameRight

Part of [GameRight](../README.md). GameRight is nine
distributions on one unified version line, all live on PyPI:
the `gameright` metapackage plus eight toolset packages.
Take all of it, or only the toolsets you need — every toolset
stands on `gameright-core`, and the CLI surface you get is
exactly the toolsets you installed.

## The environment it lives in

Install GameRight into a Python virtual environment that
belongs to the project — create it in the project, activate
it, and install there:

```
python3 -m venv .venv
source .venv/bin/activate      # Scripts\activate on Windows
pip install --upgrade gameright
```

The environment is the project's own: the install serves that
project and nothing else, and the version it carries is the
project's to report (`gameright --version`). A system-wide
install is not the expected shape — and on a growing number
of systems it is not available at all: an externally managed
system Python (PEP 668) refuses a bare `pip install` outright,
which is the refusal a venv answers. (`pipx install gameright`
is the machine-level alternative when one CLI for the machine,
rather than per project, is genuinely what is wanted.)

If an install fails with "No space left on device" while
unpacking, despite free space on the disk the project sits
on, the constraint is pip's temporary directory: point
`TMPDIR` at a roomier directory and retry.

**Which install for a project that does not exist yet:**
classify by what the project will be. A project that will be
a Godot game takes the full install even while it is still
empty; the generic-only path is for projects that will not be
Godot projects. An undecided project takes the full install —
the generic toolsets are a subset of it, nothing has to be
undone when the engine choice lands, and `prove deps` judges
only the toolsets actually installed either way.

## Everything

```
pip install --upgrade gameright
```

The metapackage pins the other nine at the exact version, so
the umbrella install is one tested combination; matched
versions are the supported configuration for partial installs
too.

Every install command on this page carries `--upgrade`, and
the word is load-bearing: a plain `pip install` of the
metapackage against an environment that already carries an
older GameRight reports the requirement already satisfied and
changes nothing — the install silently no-ops, and every
later version's stated form is read off the old install. (The
from-a-checkout forms below name local paths instead, and
pip reinstalls a direct reference outright, so they carry
no `--upgrade`.)

After installing, read the install back:
`gameright setup install-check` reads the installed
distributions and judges them against the expected version —
the latest published release, or the version a checkout at
`--root` carries, or one named with `--expect` — refusing a
stale distribution in plain words: the installed version,
the expected version, and the upgrade command that remedies
it. A distribution that is not installed is a stated fact,
not a failure: partial installs are the supported shape.
The read-back also exercises the registry in the
environment the install stands in: it reads every suite
distribution's standing records and loads the command
registry whole, so a doubled environment — two copies of
one distribution standing in different trees on one path
set, an install beside a coupled checkout's copy — is
refused at install time, naming both roots, instead of
dying as a duplicate command definition at a handed
invocation's last act. Two records rooted in the same
tree (an editable install's dist-info beside its own
tree's egg-info) are one package in two metadata forms
and are stated, not refused; a record rooted at a built
wheel file is an artifact standing in the environment,
stated likewise.

## Pick and choose

```
pip install --upgrade gameright-core      # the CLI and core's own commands
pip install --upgrade gameright-look      # …plus whichever toolsets you need
```

- Generic toolsets: `gameright-core`, `gameright-look`,
  `gameright-doc`, `gameright-prove`, `gameright-media`,
  `gameright-img`.
- Godot-specific toolsets: `gameright-godot`,
  `gameright-godot-shot`. The ship group ships inside
  `gameright-godot` (see [godot-ship.md](godot-ship.md)).
  One feature crosses toolsets: `shot movie`'s encode runs
  through gameright-media, declared as gameright-godot-shot's
  optional extra — `pip install --upgrade "gameright-godot-shot[movie]"`
  completes it; a plain gameright-godot-shot install works
  without it, and only a movie encode asks for more.

Installing only gameright-core gives a working `gameright` CLI
(alias `gr`) carrying core's own commands — [core.md](core.md)
documents them, and the generated catalog lists every one —
plus its groups' `about` commands; each installed toolset
adds its groups.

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
pip install --upgrade gameright-look gameright-prove gameright-doc \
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

The MCP server for that same checkout — `python -m gameright
doc mcp`, not the published package — is
[mcp-checkout.md](mcp-checkout.md).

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

A Muse machine's setup also stands the runtime hook
estate up: `gameright setup hook-estate` installs the
house's hook definitions, scripts, and archived records
into `~/hooks/` from the set carried in gameright-core,
and `gameright setup hook-estate --check` reads the
standing estate back against it. The estate and what each
surface kind carries of it stand in
[setup/hook-estate.md](setup/hook-estate.md).
