# Setting up a game project to use GameRight

Part of [GameRight](../README.md). GameRight is the harness
around a game repo: looking things up, proving changes, taking
screenshots as evidence, keeping docs and changelogs honest,
shipping a web build. This page is what a game project does to
adopt it — from GameRight's side. (DepthDriver is the content
pipeline; where the two meet is drawn at the end.) A game repo
that already exists — its own layout, changelog, and history —
adopts incrementally instead: see
[adopting.md](adopting.md).

## A brand-new project: the route, in order

A project that does not exist yet takes this route — one
ordered path, each step's page named:

1. **Create the project directory.** An empty directory is
   the clean case. Git is not a prerequisite: nothing in this
   route needs a repo, and `git init` can happen whenever the
   project wants one.
2. **Install GameRight into the project's own environment**
   ([install.md](install.md) states the environment rule). A
   project that will be a Godot game takes the full install
   even while it is still empty (install.md's classification
   rule for not-yet-existing projects).
3. **Finish the machine setup:** `gameright prove deps`
   until it says `RESULT PASS` ([setup.md](setup.md)).
   The gate keeps failing while any required dep is missing,
   and by its measure the setup is not finished — but a
   missing dep blocks only the commands that name it (the
   gate's output says which dep each command needs, and each
   such command fails in plain words when run). A project
   that uses none of those commands records the absence in
   its setup record as a deliberate skip and proceeds;
   re-run the gate when the machine changes.
4. **Lay down the project's system:** `gameright setup
   starter`, run in the project directory (or with `--root`
   naming it — the same run either way). Its prerequisites
   are only that the directory exists; files already present
   that differ from the starter's are refused in plain words,
   never overwritten — the `.venv` step 2 created inside the
   project excepted: the starter excludes the project's own
   environment from that refusal, so a directory holding
   only `.venv` is still the clean case — and a tree already
   carrying a design/protocol corpus is refused toward `--classify`
   ([setup.md](setup.md)'s starter section states them).
5. **Register the MCP surface with your agent host** — the
   server is `gameright doc mcp` (stdio; read-only by
   default); [core.md](core.md) carries the registration
   example and the verification exchange. Verify it answers
   a `tools/list` before you finish. A setup that never
   connects the MCP server is a partial configuration of the
   tool as shipped (adopting.md states the discipline); a
   host that cannot attach MCP servers at all is a fact to
   record in the setup record, not a step to skip silently.
6. **Run the closing checks** — [closing-checks.md](../protocol/closing-checks.md)
   carries the set, self-contained, every expectation
   stated in place for a new tree and an existing repo
   alike. The expectations that surprise on a new tree:
   `gameright
   doc changelog next` FAILs `no base version` until the
   first release picks the anchor up (the tree's own
   `changelog/README.md`, laid down by the starter, states
   the pick-up) — on a pre-release tree that is the
   expected state, not a broken setup; the lookup
   examples answer INFO until the project has code of its
   own for them to find — xref with no hits, context as a
   packet naming the sources still missing; `gameright prove
   gd-load` degrades to INFO on a tree with no
   `project.godot` yet (§4 states the rule for the runtime
   gates); and `gameright doc code-map check` answers INFO
   while the tree's code roots hold no live code — never a
   PASS over an empty universe. Close the step by
   recording the proof — `gameright setup proof --record`
   writes the recorded steps' verdicts and input
   fingerprints into `SETUP_NOTES.md`, so the next session
   runs `gameright setup proof --check` first and re-runs
   only what changed (the page's proof-record section
   states the flow and the table — and which three steps
   stand outside the record).
7. **Then grow.** As the first code lands: the code map's
   first row is authored by hand (adopting.md's step 4), and
   `gameright setup ci --check` goes stale as new capped
   surfaces appear. The check's message names none of its
   three causes, but the cause is readable from the two
   texts it compares: a workflow header version behind the
   version the check's RESULT line names is the version
   cause; a job set differing from the RESULT line's
   surfaces is the surfaces cause; header and jobs matching
   while the content still differs is a hand edit.
   Re-run `gameright setup ci --force` to regenerate the
   workflow; that staleness is the expected consequence of
   the tree growing, not a failure of the lay-down.

The rest of this page describes the end state that route
produces, section by section.

## 1. Install the toolsets on the machines that do the work

GameRight is installed tooling, not vendored code: the game
repo does not carry a copy of it. Install the metapackage, or
the toolsets the project uses, per [install.md](install.md).
Install the latest published release: GameRight is
latest-always, and the default path installs the current
release and updates automatically. A project may pin the
version it uses as its own opt-in; pinning is never a
requirement. The version a machine runs is the
one its setup record reports (`gameright --version`).

Then finish the machine setup: the tools shell out to external
programs (Godot 4, ffmpeg, Tesseract, …) declared in
GameRight's `deps.toml`. [setup.md](setup.md) covers it; the
gate is `gameright prove deps`, which fails while any required
dep is missing.

## 2. What the game repo itself carries

The commands work on the game tree through `--root <tree>`;
what they read and write follows the layout the demo
established:

- **`design/`** — the doc surfaces: `design/routes.yaml` (the
  doors `gameright look route` reads and `gameright prove
  load-graph` checks against the design docs; its top-level
  `code_roots` list, when present, declares where the tree's
  own code lives for `doc code-map check`, `prove script-cap`,
  and the lint group — default `scripts/` and `tools/data/`),
  `design/code-map.md` (`gameright doc code-map`),
  `design/tunables*.md` (`gameright doc tunable`), and
  `design/tasks/` (`gameright doc task`). `gameright look
  context` assembles its packets from a tree's declared
  sources — routes, codemap, the catalog, README/CONVENTIONS,
  and the Markdown under `design/` — naming any source that is
  absent rather than erroring. The declaration is one line —
  `code_roots: [src]` — and the default roots hold whatever
  code the project puts there: `scripts/` holds Python
  modules as legitimately as GDScript.
- **`protocol/`** — the project's working rules: operating
  procedures, machine protocols, checklists, and standing
  discipline, with its own `README.md` index. (The
  `protocol/` prescription is carried in GameRight 0.1.6 and
  later; older releases prescribe `design/` only.) It is the second
  folder of the split the design-documentation
  system prescribes — `design/` holds what the project *is*,
  `protocol/` holds how agents work on it, `state/` holds
  where the project stands now, and the kinds never
  mix in one file. No command reads `protocol/` today — the
  checkers and context packets cover the `design/` surfaces —
  so the folder is held true by its index and its readers; it
  is prescribed because the split is what keeps working rules
  from dissolving into the design docs, as they did in the
  demo's single folder. The shapes (both indexes, the
  protocol doc's Status line and Decided record, the
  closed status vocabulary) are specified in
  [doc.md](doc/design-documentation-system.md#the-design-documentation-system).
- **`tools/data/`** — the data files the Godot-side tools
  read: shot flows (`shot-flows/*.json` and
  `shot-flows/states.json`), the movie catalog (`movies.json`),
  the tutorial manifest (`tutorial_shots.json`), text-size
  measurements (`text-size.json`), SFX cue specs
  (`sfx-cues.json`), and the godot-qa allow/hold files
  (`dupes_allow.json`, `unused_hold.json`).
- **`_logs/`** — run logs in the demo's layout (an index plus
  one stamped summary per run): `gameright look summary` reads
  them back in brief, and `gameright doc prune` keeps the tree
  under a size budget, always keeping each job's newest run.
- **`SETUP_NOTES.md`** — at the root: the setup's record of
  itself (what was configured, what was deliberately skipped
  and why, any layout seams found). The starter writes the
  skeleton once, at lay-down, and never touches it again;
  an adopting repo writes its own during setup
  ([adopting.md](adopting.md)'s closing section).
- **A changelog of its own** — see the next section.

A tree that lacks a piece degrades in plain words: the checks
and lookups that need it report INFO with exit 0, never a stack
trace. A project can adopt the surfaces one at a time.

A brand-new project gets the design/protocol/state half of this
layout laid down in one run: `gameright setup starter` writes
the folders' system, under the default `documentation/` container, (the shapes are specified in
[doc.md](doc/design-documentation-system.md#the-design-documentation-system), the command
in [core.md](core.md)) — and, create-once, the two records
above: `SETUP_NOTES.md` and the changelog scheme's local
record, `changelog/README.md`.

## 3. The changelog machinery and its release discipline

The changelog scheme is the piece a game repo adopts most
formally. It is the scheme settled for the game repos, and
GameRight's own repo runs it too: every change carries one
entry file in `changelog/unreleased/` declaring its bump and
whether it ships; the version is derived from the latest
release plus the pending bumps; a release assembles the
entries into `CHANGELOG.md`, stamps the version, and CI places
the tag on the release PR's merge commit. The tooling is
`gameright doc changelog` (in gameright-core — see
[core.md](core.md)); the full format and rules are specified
in [changelog/README.md](../changelog/README.md), and a game
repo's CI runs the same check GameRight's does
(`gameright doc changelog check` on each PR).

GameRight's own catalog is the command reference for all of
this: the generated [catalog](../generated/catalog.md) is
produced from the registry the installed toolsets provide, and
`gameright prove catalogs` run against a game tree checks that
the tree's docs name only real commands (and that any
`generated/` surfaces the tree carries match the registry).

The scheme also keeps a local record in the tree: a short
`changelog/README.md` recording the entry scheme and the
version anchor the derivation starts from, in the folder a
reader of `changelog/` opens first. Nothing reads it — the
commands work from the folder and `CHANGELOG.md` alone — so
it is written once and never managed afterwards: on the
new-project route `gameright setup starter` lays it down
(create-once, like `SETUP_NOTES.md`); an adopting repo writes
its own at [adopting.md](adopting.md)'s step 3. The anchor is
kept true by hand — when the version line restarts, the
record is updated in the same change that declares the
restart.

## 4. The Godot side

- **The shot protocol is the game's to implement.**
  `gameright shot capture` and `gameright shot flow` launch
  Godot with `--gameright-shot-*` user args; the game's own
  shot driver parses them, poses the camera, runs flow steps,
  writes the PNG to the `--gameright-shot-out=` path, and
  prints `SHOT:` mark lines — the run passes only on no
  timeout, no error lines, a sane PNG size band, and exit code
  0. The full flag family (including `--gameright-shot-dpr=`,
  which the game's UI text layer reads during shot runs) is
  listed in the [godot-shot page](godot-shot.md) and the
  toolset's package README. There is no compatibility
  spelling: a new game implements `--gameright-shot-*` from
  the start. One clause of that protocol binds movie runs in
  particular: when `--gameright-shot-movie=1` arrives, the
  driver leaves the booted scenario scene sitting in the
  root viewport as the tree's current scene for the entire
  recording, instead of lifting it into a capture viewport
  the way stills are framed — a lifted scene stops being
  `current_scene`, and gameplay logic gated on that scene
  (an automated playtest waiting for the dungeon, in the
  field report behind #389) then never wakes up.
- **The gates run against the real project.** The runtime
  gates (`gameright prove gd-load`, `import`, `smoke`,
  `warnscan`, `build`) need a Godot binary and a tree with a
  `project.godot`; without either they degrade to INFO.
  `gameright prove script-cap` expects the project's live
  GDScript under `scripts/` (`tools/` and `addons/` excepted),
  and the godot-qa checkers default to the same layout
  (`scripts/`, `tools/data/`) — a different layout is
  configuration for the kit, not code. See [godot.md](godot.md).
- **The lint writers work on the tree in place**, with
  refusal-before-write safety and rollback; `gameright lint
  move` additionally expects git, and leaves its run report
  under `_logs/move-cluster/`.

## 5. Where DepthDriver begins

DepthDriver is the content pipeline — the generative side:
DepthDriver generates and processes the game's content, and
GameRight is the harness around the repo that content lands
in. The boundary, plainly: GameRight never vendors
DepthDriver, and the DepthDriver submodule pin belongs to each
game repo, not to GameRight. GameRight's media group keeps
only the non-generative half of the demo's old media pipeline
(clip edits, placeholder SFX); the generative half is
DepthDriver's remit. Setting DepthDriver itself up is
DepthDriver's own documentation's job, not this page's.

## Not provided — yet, or by design

- **No itch.io upload.** The ship group builds the itch
  target's verified upload unit (and the Pages target's web
  export and stamping); the upload itself is release-time
  browser work, deliberately — no tooling holds the itch
  account. See [godot-ship.md](godot-ship.md).
- **No code graphs.** The published code graphs are
  game-specific: each game repo owns its own graph generation.
- **No bug-report relay.** The relay is production
  infrastructure for shipped builds and stays with the game
  repos.
- **The shot flows' live retest has run.** The shot toolset's
  capture/flow paths took their live end-to-end validation
  against the new WhatDwellsBelow game, which implements the
  `--gameright-shot-*` protocol from the start
  (WhatDwellsBelow PR #74, merged 2026-12-08): captures and
  flows passed there, and the scenes that game does not have
  are refused plainly by name. The frozen demo can still no
  longer be driven through GameRight (it parses only the old
  `--wdb-shot-*` flags), by the recorded trade in the
  toolset's package README.
- **Some demo analyses were not portable** and did not come
  across: the bake inputs/leak/roof/soles analyses (they read
  one game's own hub bake data) and movie's `--refs` two-ref
  comparison. The reusable patterns — the bake stamp check,
  the movie catalog — are in [godot-shot.md](godot-shot.md).
