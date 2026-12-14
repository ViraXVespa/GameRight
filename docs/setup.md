# Setup — external deps are required, not optional

Part of [GameRight](../README.md). Machine setup is the other
half of [installing](install.md): the packages come from PyPI
— into the project's own environment, per install.md's
environment rule — and the programs they shell out to do not
come from PyPI at all.

The tools shell out to external programs, and those programs are part
of the setup, on the same footing as checking out the repo: without
them you get silent test skips and confusing failures instead of
working tools. They are declared per toolset — each toolset's own
`deps.toml`, bundled inside its package, with
[`deps.toml`](../deps.toml) at the repo root carrying core's manifest
and the field reference — what each one is, which commands need it,
how it is found, and how to get it. `gameright prove deps` aggregates
the manifests of the toolsets actually installed and judges that
install, so the list below is the full install's; a partial install
is only ever asked for its own toolsets' deps. The required ones on a
full install:

- **Python 3.11+** and **git** — the CLI itself, `look changed`, and
  the changelog checks.
- **ffmpeg** and **ffprobe** — `gameright media clip`; the media tests skip
  without them.
- **Godot 4** — the prove gates, `shot capture`/`flow`, and
  `ship export`. Found via `--godot`, `$GODOT_BIN`, PATH, or a pinned
  install under `~/.local/share/godot/`.
- **Tesseract OCR** — `gameright shot ocr` reads shot text with it and
  rates the read; a missing Tesseract fails the command in plain
  words, never a silent skip.

Optional deps (only the named commands degrade): **xvfb-run** for
display-mode runs on headless Linux, **fc-match** (fontconfig) for
caption font lookup, **Pillow** for `media clip mark`, and a desktop
**viewer** (xdg-open / open) for `shot show`.

Setup is finished when the check says so:

```
gameright prove deps
```

## Starting a project: `setup starter`

Machine setup is half of it; a new project also needs the
design/protocol system the tools read. `gameright setup
starter` lays that system down in one run instead of a
hand-authoring exercise: the minimal core — the slim
`AGENTS.md` router section, the design index and first design
docs, the `design/routes.yaml` skeleton, the code map and
tunables starter surfaces, the core protocol docs, the
Refactorer constitution (`protocol/refactorer.md` — the
chartered cutter role and its job table of goal statements),
and `design/prove_rules.yaml`, the prove umbrella's default
selection declared as the tree's own data — plus
whichever opt-in modules (`--module`) the project names; an
unselected module leaves no trace. Generated surfaces come
from their owning commands (`doc roadmap`, `doc task`,
`setup ci`), never static starter text, and the run finishes
by passing the laid-down tree's own checks. The full
description is in [core.md](core.md#gameright-setup-starter-the-designprotocol-system-laid-down);
[adopting.md](adopting.md)'s step 4 walks the lay-down.

The starter's surfaces include the size caps — the file
types and limits `prove file-cap` enforces, and the
docs-size limit declared in `design/prove_rules.yaml`.
Those numbers exist so an agent can always read a file
whole: they are a floor to work down toward, not a
ceiling to renegotiate, and when a file outgrows its cap
the answer is to cut the file, never to raise the number
or the baseline standing behind it. [prove.md](prove.md)
states the caps' doctrine in full.

```
gameright setup starter                       # the minimal core
gameright setup starter --module graph --module worker --language python
```

The starter's prerequisites are few, and they are all of
them: the target directory exists (an empty directory is the
clean case; run in it, or name it with `--root` — the same
run either way), and nothing else — no git repo, no engine
project, no prior GameRight state. Files already present that
differ from the starter's own are refused in plain words,
never overwritten (`--force` replaces deliberately, and
never reaches the create-once files); a tree that already
carries a design/protocol corpus is refused toward
`--classify`, the worksheet that precedes any move on such a
tree.

## Scenario profiles: a setup carries what its scenario needs

Setup is guided by the project's usage scenario — the
installation a repo needs depends on who works in it, and
a setup carries only what its scenario needs. Two
profiles name the shapes; a project declares its profile
at setup and records it (with the omissions, and their
reasons) in `SETUP_NOTES.md`, in the "deliberately
skipped" section — a profile's omissions are decisions,
not holes.

**Shared multi-agent repo** — several people and agents
work in the repo at the same time (the shape of a project
whose tracker carries agent issue triage and claims).
It carries the coordination machinery: the full tier;
the `status` family in working use — packets a
coordinator turns into status reports, claims and
decisions verification, gates; the starter's
coordination modules (`sessions`, `worker`,
`automation`) as the project takes them up; and the full
closing-check set wired into CI, so simultaneous work is
checked the same way whoever lands it.

**Solo-operator repo** — one operator works in the repo
(the shape of a single-author game project). It carries
the working core: the design/protocol system, the checks
either tier defines, and a bug-report route for the
project's users that needs no agent machinery behind it.
It omits the coordination layer: no status-packet
discipline, no claims or decisions registers, no
multi-session coordination modules — recorded as
deliberate skips, so a later session reads the absence
as the decision it was.

The profiles today are an adoption shape: the docs and
the starter's module choices are how a setup takes its
profile's shape, and the closing checks and proof record
work the same under either. A guided setup that asks the
scenario and adjusts the installation itself is named
follow-up work (issue #556), not a behaviour this page
claims.

## Which agents: routes

Scenario selects a setup's machinery; routes select its
agent-facing files — the two compose, and neither implies
the other. A project declares *which kinds of agent* work
in it: GameRight classifies an agent by capability — where
it runs, what it may do to the code, whether it runs the
tools itself, what persists between its sessions — into
the Local, Cloud and Web routes (or a custom vector), and
a project declares its routes and its agents' profiles
under the boot section of the same `design/routes.yaml`
the starter lays down. The model, the classification
questions and the declaration grammar are [routes.md](routes.md);
`gameright doc routes` renders a tree's declaration and
classifies a described agent against the presets.

## The checks in CI

Every check is a headless command with an exit code, so CI wiring
is one generated file on GitHub Actions:

```
gameright setup ci
```

It detects the check surfaces the tree carries and writes
`.github/workflows/gameright.yml` with one job per wired surface
(see [core.md](core.md)). The workflow tracks the surfaces
the tree carries, so it goes stale as the project grows: add
the first `project.godot` or the first scripts and
`gameright setup ci --check` reports the generated workflow
out of date — regenerate it with `gameright setup ci
--force`. That staleness is the expected consequence of the
tree growing, not a defect in the lay-down. Other CI systems get no generator — the
workflow is a thin shell over these raw commands, run from the
repo root on each pull request, and any CI can run them as-is
(install the latest `gameright` first — `pip install gameright`;
a project that has chosen to pin pins its CI the same way, as
its own choice):

```
# the changelog entry check — the one job with plumbing: it needs
# the change set diffed against the PR's base ref
git diff --name-status "origin/<base>...HEAD" > change.diff
gameright doc changelog check --root . --diff change.diff --base-ref "origin/<base>"

gameright doc roadmap check --root .    # when design/roadmap.yaml exists
gameright doc code-map check --root .   # when design/code-map.md exists
gameright prove contracts               # when design/routes.yaml declares doors
gameright prove load-graph --root .     # when design/routes.yaml declares doors
gameright doc task check --root .       # when design/tasks/ exists
gameright prove file-cap --root .       # when the code roots hold code
gameright prove script-cap --root .     # when the tree carries .gd files

# the diff-driven umbrella — the changelog job's shape: pull
# requests only, the base ref fetched and deepened to the
# diff's merge base, the range against the base
gameright prove prove --root . --range "origin/<base>...HEAD"
                                        # when design/prove_rules.yaml exists
```

`gameright prove deps` is deliberately not among them, on any CI
system: it proves a machine is set up for the tools — the
external programs the dependency manifests declare, actually
installed — and a stock CI runner is never that machine, so
wiring it would ship a job that is red from its first run
without saying anything about the tree (issue #361). The
generated workflow carries a comment saying so where the job
would have stood. Run the check on a set-up machine instead —
it is the setup gate this page opened with.

### Keeping generated surfaces fresh: the auto-render

The checks catch a stale generated surface on a pull request —
but detection alone leaves a window: merge a change to
`design/roadmap.yaml` without rendering, and the default branch
sits stale (ROADMAP.md, the README roadmap block and
roadmap-badge.json out of step with their source) until someone
renders by hand. Stale generated files are also merge-conflict
bait: two branches carrying different renders of the same source
collide on files neither author really edited.

`gameright setup ci --auto-render` closes the window. Beside the
checks workflow it generates a second, separate workflow,
`.github/workflows/gameright-autorender.yml` — separate so the
checks workflow stays read-only and the one workflow that writes
is small, carries `contents: write` alone, and can be deleted
without touching the checks. On every push to the default branch
it runs the runner:

```
python3 -m gameright.core.cisetup autorender --root . --branch <branch>
```

The runner re-renders the tree's generated surfaces (today: the
roadmap render), and if rendering changed anything it commits
the regenerated files back — `Regenerate surfaces (gameright
setup ci)` — and pushes. If the tree was already fresh it no-ops,
which is the loop guard: the workflow's own push re-triggers it,
the re-run finds nothing to commit, and the chain stops. It
refuses, in plain words, over a tree with uncommitted changes of
its own: its commit holds regenerated files and nothing else.

So the pair divides the work: **the PR checks catch staleness
before it merges; the auto-render means the default branch is
never stale after it merges**, and generated files stop being a
standing conflict source. One case remains, and it is a
thirty-second fix: two live branches that both change the source
and render can still conflict on the generated files when they
merge. Resolve it the way the stale check already tells you —
after merging the source, run the render once
(`gameright doc roadmap render`) and commit the result; the
conflict was never in the generated files, only in which render
of the merged source is current.

Other CI systems: the runner is one command (above). Run it from
a job that fires on pushes to the default branch, in a checkout
with push credentials, and the same freshness holds.

It prints one line per declared dep — found (with version and where)
or MISSING with how to get it — and **fails** while any required dep
is absent. Run it after installing, and run it first when a tool
misbehaves on a new machine. CI installs the declared deps it can
(ffmpeg, xvfb, fontconfig, tesseract-ocr, Pillow) before running the test suite, so
dep-backed tests actually run there instead of skipping. CI also
installs the gameright-img package from `packages/gameright-img`
— the imglib library's deps
(numpy, OpenCV, Pillow) stay declared in that package's own
pyproject, per the deps.toml boundary — and runs the package's own
suite, so the OpenCV-backed tests run in CI too.
