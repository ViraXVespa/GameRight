# Adding GameRight to an existing game project

Part of [GameRight](../README.md). This page is for a game
repo that already exists — its own layout, changelog, history,
and habits already in place. It says how to add GameRight
incrementally, what state GameRight keeps in a project file by
file, and what each step costs and pays. ([game-setup.md](game-setup.md)
is the companion page written from the new-project angle: what
a game repo that adopts GameRight from day one looks like —
and its opening section is the ordered route a brand-new
project follows, which points back here only for the closing
checks, with the new-tree expectations stated there.)

Every command, file, and expected result on this page was
verified against the real CLI on a small existing-shaped Godot
project (its own `CHANGELOG.md`, code under `scripts/`, no
GameRight state at all). Where a step's behaviour surprised the
verifier, the page says so rather than smoothing it over.

## Try it in your game — paste this to your agent

Adoption is normally agent work. Paste this prompt to the
agent that works in your game repo; it points the agent at
this guide and holds it to the simple tier unless you say
otherwise. (A human can follow the same steps by hand — the
rest of this page is the guide the prompt points at.)

<!-- try-it-prompt:start -->
```text
Set up GameRight in this game repo.

1. Install it: `pip install gameright` (all toolsets). If this
   project is not a Godot project, install only the generic
   toolsets instead: `pip install gameright-core gameright-look
   gameright-prove gameright-doc gameright-media gameright-img`.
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

Two steps in that prompt carry more weight than they look.
**Install latest, and report the version** (step 1): GameRight
is latest-always (issue #392) — an install takes the current
release, generated CI installs the latest at run time, and
nothing pins a project to the version that happened to set it
up, because a pinned install strands the project on a stale
harness. What keeps a setup answerable is the report, not the
pin: the version a setup names is the version its results are
read against, and a comparison — a check behaving differently,
a benchmark number — is only answerable when somebody can say
which tool produced it. **Register the MCP surface** (step 4): the
harness ships two surfaces over one registry, and a setup that
never connects the MCP server is a partial configuration of the
tool as shipped — the same discipline the full tier applies to
layout. [core.md](core.md) carries the mechanics: the
registration example and the tools/list verification exchange.
A host that genuinely cannot attach MCP servers is a
fact to report, not a step to skip quietly. Together with the
guide's closing checks, those are what "configured correctly"
means when the benchmark suite (benchmarks/README.md) measures
a setup: the documented path, followed exactly, is the measured
one.

## The two tiers

- **Simple** (steps 1–5 below; the default): no restructuring.
  Your layout, changelog history, and habits stay as they are;
  GameRight state is added file by file, each step independently
  useful, in the order given.
- **Full** (the last section; opt-in only): the agent may
  restructure the repo into GameRight's layout — all design
  docs under the `design/` surfaces, first-party scripts moved
  under the `scripts/` layout the tools verify against, the
  entry-based changelog discipline adopted wholesale and
  enforced in CI, a code map covering every script, the shot
  protocol implemented in the game. That is the tier's Godot
  shape; a non-Godot project adopts the same tier in its own
  prescribed shape (its own section below), in which the docs
  and the discipline move and the code does not. Full means complete: a
  setup that leaves the script or design organization undone
  is a partial configuration, not a full one — the full
  section below states the completion checks that define the
  difference. Completeness includes the mapping and the caps:
  routes carrying a door over every real area of the project
  and a code map covering every script (complete door/job-area
  mapping, not a subset), and size-cap compliance — oversize
  first-party files split to threshold as part of the setup,
  so a finished full setup carries no file over its cap. It is the invasive option, and it is never the
  default: it happens only on the project owner's explicit
  say-so.

Simple upgrades to full later with nothing to undo — every
file simple adoption creates is a file full adoption uses.

## Three rules that apply at every step

1. **Pass `--root` when a script depends on the tree.** A tree
   command's default root is the project tree the working
   directory stands in: the nearest ancestor carrying a project
   marker (a `.git` entry, a `design/` folder, a
   `project.godot` file, or the changelog layout), and outside
   any tree the command
   refuses in plain words rather than guessing. The one
   exception is `gameright setup starter` — the command that
   creates the markers: when no root resolves, it takes the
   working directory itself as its root (an empty directory
   is its clean case) and says so on its face. (The default
   used to be the checkout holding the *installed GameRight
   code* — for a pip install, the venv's `site-packages`, so a
   command run inside a game repo without `--root` searched the
   Python environment's own files; issue #137 fixed the
   default.) Interactive use inside a tree needs no `--root`;
   every example below still runs from the repo's root and
   passes `--root .`, so a copied command works from anywhere
   and a script never depends on where it happens to stand.
2. **Read the `RESULT` line.** Every command ends with one
   machine-readable `RESULT` line; `PASS` exits 0, `INFO` exits
   0 (nothing to check, or nothing found — the lines above it
   say which), `FAIL` exits 1 with the problem named in plain
   words.
3. **Missing state degrades in plain words — with two
   exceptions.** A command whose surface a tree lacks reports
   `INFO` and changes nothing. The exceptions, both `FAIL` by
   design: `gameright doc code-map check` on a tree with no
   code map (a missing map in an existing tree is a finding,
   not an absence), and `gameright media sfx` with no cue spec
   (it is a generator; with no spec there is nothing to
   generate). Both name the missing file.

The work itself, once these surfaces stand, runs on the job
cycle — [job-cycle.md](job-cycle.md): one gather over the
mapped context, the named outcome, the cheapest proving
check, an honest finish. The steps below install the
surfaces that cycle reads.

## Step 1 (simple): install, and pass the deps gate

Install per [install.md](install.md) — the metapackage
(`pip install gameright`) or only the toolsets you need.
Install the latest published release: GameRight is
latest-always, and the default path installs the current
release and updates automatically. Pinning is a project's
own opt-in — a project may pin the version it uses, as its
own choice; it is never a requirement and never the default
path. Run `gameright --version` and
record the version you installed in the setup record: the
resolved version is what is reported. GameRight is
installed tooling: the game repo carries no copy of it.

Then finish the machine setup ([setup.md](setup.md)):

```
gameright prove deps
```

`prove deps` reads GameRight's **own** dependency manifests —
declared per toolset, each bundled inside its installed package;
your project does not author one. It aggregates the manifests of
the toolsets you actually installed and prints one line per
external program that install needs (on a full install: Python,
git, ffmpeg/ffprobe, Godot 4, Tesseract, and the optional ones),
found with its version and location or `MISSING` with how to
get it, and fails while any required program is absent. A
generic-only install is judged on the generic toolsets' deps
alone — Godot is not in its universe. Setup is finished when it
says `RESULT PASS`.

**Payoff:** a working CLI and a machine provably set up.
**Cost:** one install, plus any missing programs the gate
names.

## Step 2 (simple): lookup and prove, on the repo as it stands

This is the minimum viable adoption, and it needs **zero**
GameRight state in the repo — no files created, nothing
renamed. Point the read-only commands at the tree:

```
gameright look xref add_score --root .
gameright look func reset_run --root .
gameright look context score --root .
```

The names in these examples (`add_score`, `reset_run`,
`score`) are the guide's worked example's own. On a repo with
no code yet — a fresh starter tree — the two lookups answer
INFO with no hits, which is the correct result there; once
your project has a function of its own, run the same commands
with its name and expect PASS with the hit listed.

`xref` and `func` answer from the code as it lies. `context`
assembles a packet from the sources the tree has and **names
the ones it lacks** in the packet header — on a repo with no
GameRight surfaces that reads `sources missing:
design/routes.yaml, design/codemap.md or design/code-map.md,
generated/catalog.md, CONVENTIONS.md, design/*.md`, and the
packet still carries the matching commands and whatever your
`README.md` says. Nothing is created in the tree by these
commands (a result too long for stdout is written in full to a
detail file under `_logs/` and the output names it — that is
the only write the read-only surface ever makes).

The static checks behave the same way — each checks the
surface it owns and degrades to `INFO` when the tree doesn't
carry that surface yet:

```
gameright prove catalogs --root .    # PASS: no generated/ folder — the check does not apply
gameright prove load-graph --root .  # INFO: no design/routes.yaml yet (step 4)
gameright prove docs-size --root .   # INFO listing of any oversize docs
gameright prove prove --root .       # the umbrella: picks checks from your working-tree diff
```

The umbrella has one precondition the others don't: it
selects from a **git** working tree's diff, so on a tree
that is not a git repo it answers INFO — `not a git working
tree` — and runs nothing. Git is not a prerequisite for
adoption (a brand-new project may not have a repo yet); on
such a tree the individual checks above are the
verification until the project takes one.

For a Godot project, the Godot checks also work with no
GameRight state at all — they need a `project.godot` and a
Godot binary, nothing else:

```
gameright prove script-cap --root .      # duplicate basenames, oversize scripts, strays
gameright prove gd-load --all --root .   # every script loads in the real project
gameright prove dupes --root .           # duplicate-code sweep (godot-qa kit)
gameright prove unused --root .          # dead-code report (godot-qa kit)
```

Two honest notes. The runtime gates run Godot in your project,
so Godot's own files appear: the `.godot/` import cache and
`.uid` sidecars (that is what a gate is — GameRight writes
none of it). And the Godot checkers read live GDScript under
the tree's **code roots** — `scripts/` and `tools/data/` by
default, so `script-cap` reports a `.gd` file anywhere else
(outside `tools/` and `addons/`) as a stray and fails on it.
If your code lives somewhere else — a `src/` tree, say —
declare the roots instead of moving the code: a top-level
`code_roots` list in `design/routes.yaml` (step 4's file;
creating it early just for this is fine), and `script-cap`,
`doc code-map check`, and the lint group all read the same
declaration. A checker whose code roots hold no scripts at
all says so in its result (INFO) rather than passing over an
empty universe. The godot-qa checkers'
allow/hold files (`tools/data/dupes_allow.json`,
`tools/data/unused_hold.json`) are optional: absent, they are
read as empty.

**Payoff:** targeted lookup and real verification from the
first minute, before any adoption work. **Cost:** none — no
files, no layout change.

## Step 3 (simple): the changelog discipline, from your next change

The one piece of GameRight state with a discipline attached.
The mechanics in full are specified in
[changelog/README.md](../changelog/README.md); what an
existing repo needs to know is how they meet a changelog that
already exists.

**The state:** a `changelog/unreleased/` folder in your repo
holding one entry file per change, plus your existing
`CHANGELOG.md`, which stays the release record. An entry is a
small file named for the version it will release as:

```
changelog/unreleased/0.3.1-cockpit-view.md
```
```markdown
bump: patch
ship: yes

Added the cockpit view.
```

`bump` is `patch` for routine work (`minor`/`major` only on
demand — the rules are in the mechanics spec); `ship` says
whether the change affects the project's consumers.

**The scheme's local record: `changelog/README.md`.** The
folder gets one more file, written once at this step: a
short `changelog/README.md` in your repo recording the
entry scheme and the version anchor for your repo — that
every change lands as one entry file under
`changelog/unreleased/` carrying the two header lines
above, that `gameright doc changelog` assembles the
entries into `CHANGELOG.md` at release time, and the
version the derivation starts from (your current release;
where the tooling reads it from is the next section).
GameRight's own [changelog/README.md](../changelog/README.md)
is the full mechanics spec; yours is the scheme as your
repo runs it, in the place the next reader of the folder
looks first. Nothing reads it — the commands work from the
folder and `CHANGELOG.md` alone — so a tree that skips it
still works; the scheme then lives only in GameRight's
docs, and whoever opens `changelog/` next has to leave
the repo to learn the rules of the folder they are
standing in.

**Where the version comes from.** The tooling derives the
current version from the newest version heading in
`CHANGELOG.md`. The recognized shapes are `## M.m.p`,
`## vM.m.p`, and Keep-a-Changelog's bracketed `## [M.m.p]` /
`## [vM.m.p]` — read as written, never rewritten. Two
consequences for an existing changelog, both verified:

- A file with no version-looking heading at all falls back to
  your largest `v*` git tag — with a `v0.3.0` tag present,
  `gameright doc changelog next --root .` reports
  `base: 0.3.0 (from tag v0.3.0 (no changelog version yet))`
  with `base_from=tag` in its RESULT line, and the first
  entry is named from there.
- A heading that *looks* like a version but parses as none
  (`## 1.2`, say) makes the changelog commands refuse in
  plain words, naming the heading — the tag fallback never
  silently steps around a record that means to name its
  versions. The remedy is to fix the heading into a
  recognized shape. With no version-looking heading and no
  `v*` tag, the commands fail as `no base version: no v*
  tags and no version in CHANGELOG.md`; the remedy is one
  line: give `CHANGELOG.md` a version heading for your
  current release, or tag it `vM.m.p`.

**The old file's fate under simple adoption: it stays.**
Nothing rewrites your history. The entry discipline starts
with the next change; when you cut a release,
`gameright doc changelog assemble --root .` writes the pending
entries into `CHANGELOG.md` as one new `## M.m.p — YYYY-MM-DD`
section, deletes the entry files, and stamps any version files
it discovers (a `pyproject.toml` version, a `__version__` in an
`__init__.py` under `src/`) — a Godot project normally has
none, so only the changelog moves. Check a change set the way
CI does before merging it:

```
gameright doc changelog check --range main...HEAD --base-ref main --root .
```

Two placement facts, verified on a bracketed-heading
changelog, so the first release doesn't surprise you:

- `assemble` inserts the new section **before the newest
  recognized version heading** — on a bracketed file, before
  the newest `## [M.m.p]` heading — so sections stack at the
  top, newest first, from the first release on. Only a file
  with no version heading at all gets its first assembled
  section **appended at the end of the file**, below your old
  sections.
- Your old `## [Unreleased]` section is never touched by the
  tooling, and its bullets are not entries. Move any bullet
  that is still live into an entry file (the check recognizes
  an entry whose summary matches a legacy `Unreleased` bullet
  as that record *moving*, not a new change), then delete the
  section when it is empty. The rest of the file — every old
  release — stays exactly as written.

**Payoff:** every change carries its release note with it;
releases assemble instead of being reconstructed. **Cost:**
one small file per change.

## Step 4 (simple): the design-doc surfaces, à la carte

Four surfaces live under `design/`. Each is adopted on its
own, in any order; each is a file you author by hand, and each
starts paying rent as soon as it exists. A repo that adopts
none of them loses nothing from steps 1–3.

**Or lay the whole system down at once.** The surfaces below
plus the `protocol/` folder are one prescribed system
([doc.md](doc.md#the-design-documentation-system)), and
`gameright setup starter` lays that system down in one run —
the route to take when you want the system, not the surfaces.
The `protocol/` half of the system — and the starter itself —
is carried in GameRight 0.1.6 and later; an older pin
(0.1.5 and earlier) has the `design/` surfaces only:

```
gameright setup starter --root .
```

The minimal core it writes: the slim `AGENTS.md` router
section (actor paths, the boot set, the need-to-file table —
merged into an existing root file between markers, never
blindly replaced); the design index (`design/README.md`, the
human When → File topic index, explicitly not a boot file);
`design/overview.md` and `design/constraints.md` (the owner's
questions, as prompts — the starter invents no project
content); the `design/routes.yaml` skeleton (boot / requires /
indexes / doors / gates / recipes / worker jobs / skills /
human / exemptions / conflicts / boot maxima / fetch bans —
the three buckets ship empty, and `prove load-graph` enforces
each one, plus the `boot_budgets` byte budgets, as soon as a
tree declares it);
one first-topic door (`design/first-topic.md`, renamed by the
`--topic` flag); the code map and tunables starter surfaces;
the refs and benchmarks conventions; and the core protocol
docs — `protocol/README.md` (the index), agent-protocol,
work-cycle, handoff, prove, tools, doc-library, release,
refactorer. Two of the core's files are the operating layer:
`protocol/refactorer.md`, the Refactorer constitution — the
chartered cutter role (builders never measure), its job
table stated as goal statements with the serving tools
named, in prose and as a machine-readable data block, and
the per-job report format — and `design/prove_rules.yaml`,
the prove umbrella's default selection declared in full as
the tree's own data, so the tree runs prove under a ruleset
it can read from day one.
Two records ride along as **create-once** files:
`changelog/README.md` — step 3's local record, carrying the
new line's 0.1.0 anchor — and `SETUP_NOTES.md`, the closing
section's setup record, its configured section pre-filled
from the run's own facts. Each is written only when absent
and never compared or replaced on a re-run, `--force`
included: both exist to be edited by the adopter, so the
starter's ownership of them ends at their creation.
Opt-in modules ride along only when named (`--module`, each
repeatable): `graph`, `sessions`, `phases`, `worker`,
`language` (one law doc per `--language`), `refactor`,
`tools-code-map`, `tool-catalogues` (per `--tool-area`),
`machine` (per `--machine`), `media`, `coverage`, `freeze`,
`archives`, `automation`, `skills`. An unselected module
leaves no file, route or index row.

What the starter does **not** write as static text is
everything a generator owns: the roadmap comes from
`doc roadmap init` + `render`, the task surface and its first
task from `doc task new`, and the CI wiring from `setup ci`
itself (with `--auto-render`) — so the load-graph and task
checks run in CI from day one, the lesson of the demo's
checker that had no automated trigger (issue #141). The run
finishes by passing the laid-down tree's own checks
(`prove load-graph`, `doc code-map check`, `doc task check`,
`doc roadmap check`, `setup ci --check`) and reporting each
verdict. File by file, the laid-down tree is: **authored** —
the indexes, the design docs, the protocol docs, `routes.yaml`
(kept by hand, in the same change as the docs it routes),
`design/prove_rules.yaml` (in the same change as the checks
it retunes), the
root files' prose; **generated** — `ROADMAP.md`,
`roadmap-badge.json`, the README roadmap block, the tasks
index block; **tool-maintained** — `design/roadmap.yaml`,
`design/tasks/*.md`, the code map's membership, the tunables'
rows, the two workflows; **create-once** —
`changelog/README.md` and `SETUP_NOTES.md`, written once and
the project's from that moment; **CI-derived** — the checks'
verdicts. The same map, per file, is in the laid-down
`protocol/README.md`.

Two disciplines guard the lay-down. Existing files with
different content are a plain-words refusal, never a silent
overwrite (`--force` replaces deliberately). And a tree that
already carries a design/protocol corpus is not a lay-down
candidate at all: the run refuses and points at the worksheet
—

```
gameright setup starter --classify --root .
```

— which prints, per doc, its routes role, its header status,
its functional class (design / protocol / index / record /
hybrid) and its proposed destination, and writes nothing.
Work the worksheet first; move files by hand, with it in
view. The à-la-carte surfaces below remain the way in for a
repo that wants one surface at a time.

**Routing — `design/routes.yaml`.** The doors `gameright look
route` reads and `gameright prove load-graph` checks. The
format is plain nested maps, two-space indents:

```yaml
doors:
  gameplay:
    file: design/gameplay.md
```

The rule load-graph enforces, both ways: every `design/*.md`
path named anywhere in `routes.yaml` must exist, and every
Markdown file under `design/` must be named in `routes.yaml`
(`design/changelog/`, `design/refs/`, and `design/tasks/` are
exempt). The folder index is no exception: `design/README.md`
counts as a design doc for this rule, so give it a door like
any other (a door named `index` is the shape the worked
examples use) — an unrouted index is the first load-graph
failure most adopters meet. Verified consequence: the moment you add a second
design doc — the code map below, say — load-graph fails with
`design doc not routed in routes.yaml` until you route it.
Give each doc a door, as the example project did for its map:

```yaml
doors:
  gameplay:
    file: design/gameplay.md
  map:
    file: design/code-map.md
```

Adding a doc by hand is that transaction every time — the
file with its prescribed header, the door, and the row in the
design index — so the scaffold does it in one command:

```
gameright doc new quests --read-when "quest structure, rewards" --root .
```

`doc new` writes the doc from the header template (its kind
judged against the kinds your design index's status key
declares), adds the door with your trigger phrases, appends
the index row whose phrases match, and finishes by running
`prove load-graph` over its own work. A name already taken —
as a file, a route, or an index row — and a kind outside your
declared vocabulary are refused in plain words before
anything is written. Protocol docs scaffold the same way
(`--folder protocol`): the file with its lifecycle Status
line, a gate in the same routes file, and the row in
`protocol/README.md`. A tree with no indexes yet is refused
with `gameright setup starter` named as the way in — the
scaffold adds to a laid-down system, it does not half-create
one.

The same file also carries the tree's **code roots**: a
top-level `code_roots` list naming the directories the
project's own code lives in — the live-code universe
`doc code-map check`, `prove script-cap`, and the lint
group all read:

```yaml
code_roots: [src]
```

Undeclared, the roots are `scripts/` and `tools/data/`.
The declaration is how a project whose code lives elsewhere
tells the checkers where it lives, without moving anything;
a declaration that cannot be read is refused plainly by
the checkers rather than silently defaulted past.

**The code map — `design/code-map.md`.** One table, one row
per system, live files as backtick-ticked paths (a bare
basename inherits the folder of the last full path before
it):

```markdown
| System | Live files |
| --- | --- |
| Core loop | `scripts/main.gd` |
| Player | `scripts/player.gd` |
```

`gameright doc code-map check --root .` diffs the map against
the live code files — `.gd` and `.py` — under the code roots
(`scripts/` and `tools/data/` unless the tree declares its
own, above): UNMAPPED, MISSING, DUPLICATE, with the fix named
for each. A Python codebase maps its modules the same way —
the rows name `.py` files and the diff covers them. If the
roots hold no live code at all, the result is INFO
saying so — never a PASS over an empty universe.
Remember rule 3: with no map at all, this command **fails**
(`error=missing-code-map`) rather than degrading — that
failure is the signal to author the first table, which for
most projects is a few rows. Upkeep is one command per change
(`gameright doc code-map patch --system Player --add
scripts/ui.gd --root .`) — patch maintains rows that exist;
it cannot create the first one, which is authored by hand
like the table above — and `look context` reads the map
once it exists.

**Tasks — `design/tasks/`.** Shared task files, one per open
task. You don't create the folder; the command does:

```
gameright doc task new --id cockpit-polish --owner gameplay \
  --title "Polish the cockpit view" \
  --done-when "The cockpit view is in and shot." \
  --resume "Start from the HUD scene." --root .
```

(`--title`, `--done-when`, and `--resume` are all required —
the command refuses without them.) It writes
`design/tasks/cockpit-polish.md` and the folder's README
index; `gameright doc task list --root .` reads them back.

The owner is your project's own name for whoever the task
belongs to — any lowercase kebab name (`gameplay`, `library`,
`docs`, …). Nothing ships a vocabulary for you. If you want
the tools to hold the names to a declared set, declare them
in `design/routes.yaml`:

```
task_owners: [gameplay, ui, audio]
```

and `new` refuses any other owner while `check` flags task
files naming one. Undeclared, any well-shaped name passes.

**Tunables — `design/tunables*.md`.** The numbers layer:
Markdown tables with a `Key` column and a `Live` column,
which `gameright doc tunable get/set/add/list/diff` read and
patch row-precisely (`set`'s new value goes in `--set`):

```
gameright doc tunable get --key DRIFT_SPEED --root .
gameright doc tunable set --key DRIFT_SPEED --set 240.0 --root .
```

**The other folder — `protocol/`.** The four surfaces above
are all `design/`: they describe what the project *is*. The
prescribed system has a second folder for the other half of
a project's knowledge — **`protocol/`**, how agents work in
and around the repo: operating procedures, machine
protocols, checklists, standing working rules. (The
`protocol/` prescription is carried in GameRight 0.1.6 and
later; older releases prescribe `design/` only.) The two never
mix in one file; the test for any doc is whether it describes
the project or how work on it is done. `protocol/` is
à la carte like the rest of this step — no command reads its
contents (the load-graph check existence-checks the protocol
docs a routes file names, nothing more), and nothing in
steps 1–3 waits on it — but a project whose
working rules currently live inside its design docs (the
demo kept them all in the one folder, and they dissolved
into it) gets the split the moment the rules deserve a home
of their own. Stand the two indexes up first —
`design/README.md` and `protocol/README.md`, in the shapes
[doc.md](doc.md#the-design-documentation-system) specifies —
before migrating anything into either folder (or let
`gameright setup starter` stand the whole system up, above;
on a tree that already has a corpus it will refuse and point
you at its `--classify` worksheet instead). Guidance from
the first two adopters (the WhatDwellsBelow game repo, then
DepthDriver), recorded because a guide can't invent it:

- **The index says what does NOT belong, by name.** Don't
  restructure your legacy doc systems (an existing `docs/`
  tree, a decisions log) to adopt the split; name each in
  the design index's "What does not live here" section, say
  what it is for, and give legacy notes a promotion path
  into `design/` for when they earn one.
- **Status vocabulary is adapted, not copied.** DepthDriver
  uses "settled / in build / open" because its docs are
  settled designs for a shipping tool; the game repo's words
  differ. Pick words matching your docs' lifecycle — and
  keep the set closed, declared in the index's status key.
  Free-text statuses drift; that is measured, not suspected.
- **Decide whether your indexes double as a queue.** The
  adopters' indexes list only documents that exist, because
  their queues live in their roadmap machinery. Listing
  planned-but-unwritten docs is a legitimate other choice —
  but it is a choice; make it on purpose.
- **Name machine locations descriptively, never as absolute
  paths — and decide that up front.** Protocol docs are
  precisely the docs that want to cite exact paths, and a
  repo's release or hygiene checks may ban absolute paths in
  repo files (DepthDriver's does; the ban is what forced the
  convention there). Decide before the first protocol doc is
  written, not after the check fires.
- **Run the full check suite on the first migration PR.**
  Your repo's own hygiene gates — path bans, generated-file
  staleness, word lists — will have opinions about protocol
  docs, and on DepthDriver they changed a writing convention.
  Find that out in the first PR, not the fifth.

**Payoff:** context packets and checks that know your
project's shape; docs that can't silently drift from the code
map or the routes. **Cost:** a few small files, authored once
and patched as the project moves.

## Step 5 (simple): shot configuration for an existing Godot project

The shot group splits cleanly into what works before your
game knows the protocol and what needs the game to speak it.

**Works now, no game-side code.** The gates from step 2.
The survey and coverage commands over data files you author
by hand in `tools/data/`:

```
gameright shot flows --root .   # survey the flow files; INFO while there are none
gameright shot gaps --root .    # coverage report; INFO while there is no states.json
```

A flow file (`tools/data/shot-flows/<name>.json`) is a JSON
object of scripted steps:

```json
{
  "about": "Boot to the main scene and shoot it.",
  "covers": ["ui:DRIFT"],
  "steps": [
    {"op": "assert", "target": "ui.mode", "equals": "DRIFT"},
    {"op": "shot", "name": "main"}
  ]
}
```

`tools/data/shot-flows/states.json` enumerates your UI states
by regexing your own sources — each source is a `glob`, a
`regex` with one capture group, and a `prefix` for the state
ids it mints:

```json
{
  "sources": [
    {"glob": "scripts/*.gd", "regex": "MODE_([A-Z]+)", "prefix": "ui:"}
  ]
}
```

`shot gaps` then reports every state no flow covers (`INFO`
by default; `--strict` fails on them) and **fails** on real
problems: a flow whose `covers` names a state the sources
don't produce, or a flow with no `assert` step — both
verified. The remaining `tools/data/` files follow the same
pattern — authored by hand, `INFO` while absent:
`movies.json` (`gameright shot movie`), `tutorial_shots.json`
(`gameright shot tutorial`), `text-size.json` (`gameright shot
textsize`, over measurement runs the game records). One
generator differs: `gameright media sfx` **fails** in plain
words without its cue spec at `tools/data/sfx-cues.json`.
The post-capture image commands (`shot diff`, `crop`,
`inspect`, `zoom`, `ocr`) work on any PNGs you already have.

**Needs the game to speak the protocol.** `shot capture`,
`shot flow`, `shot movie`, and `shot fullmap` launch Godot
with `--gameright-shot-*` user args; the game's own shot
driver must parse them, pose the game, write the PNG to the
`--gameright-shot-out=` path, print `SHOT:` mark lines, and
exit 0. The full flag family and the return contract are in
[godot-shot.md](godot-shot.md) and the toolset's package
README. **An existing project does not implement any of this
until it adds that handler**, and the failure mode is plain:
verified on a project with no handler, the game launches,
ignores the user args, and runs as normal — so the tool waits
out the timeout (180 s by default; `--timeout` shortens it)
and fails with `png: … bytes=0 … band=fail` and `godot did not
finish inside the timeout; the run was stopped.` No PNG is
produced. The run log still lands in `_logs/shots/`, readable
with `gameright look summary shots --root .`.

One more seam, so it isn't discovered the hard way: the
postcard command's scenes are the project's own declaration.
A project names its scenes in `tools/data/scenes.json` (each
a `name`, plus an optional `flag` for the protocol flag its
driver knows the scene by); `shot capture --scene` accepts
exactly those and refuses any other name in plain words,
listing the declared ones. A tree with no scenes file keeps
the standing behaviour — any name is accepted and passed to
the project's driver verbatim, which resolves its own names —
and a project's scenes
can always also be shot through `shot flow` with its own
flow files (or `shot capture --steps <file>`), where the
steps are the project's to write.

**Payoff:** flow/state bookkeeping and gap coverage now;
screenshot evidence as soon as the handler lands.
**Cost:** a few JSON files now; the handler is a game-side
work item, sized like a small debug tool.

## The setup record: `SETUP_NOTES.md`

One file remains, and it is the adoption's record of
itself: `SETUP_NOTES.md`, at the repo root. Write it as
the steps land and finish it when the closing checks pass.
It carries three things:

- **What was configured** — the surfaces adopted, the
  declarations made (a `code_roots` list, a declared
  task-owner set, the GameRight version installed), and the
  closing checks' verdicts.
- **What was deliberately skipped, and why** — a surface
  the project has no use for yet, the full tier not taken,
  the shot protocol left unimplemented. Name each skip
  with its reason: a recorded skip is a decision; a silent
  one is a hole the next session falls into.
- **Any layout seams found** — where the repo's shape and
  the kit's assumptions met awkwardly (code living outside
  the default roots, a changelog with no version heading),
  and how each was answered: declared, moved, or left
  standing on purpose.

The report the try-it prompt asks for is this file's
spoken form; the file is the form that survives the
session. A full adoption updates the same file — it is
the setup's record at every tier, not a simple-tier
extra.

## The state GameRight keeps in your repo — the whole list

| Path | Read by | Created by | When absent |
| --- | --- | --- | --- |
| `changelog/unreleased/*.md` | `doc changelog` | you, one entry per change | no pending entries; `next` reports none |
| `CHANGELOG.md` | `doc changelog` | yours already; `assemble` adds sections | derivation needs a recognized version heading (`## M.m.p`, `## vM.m.p`, `## [M.m.p]`) or a `v*` tag |
| `changelog/README.md` | you and your agents — the scheme's local record | you, at step 3 | nothing breaks; the scheme lives only in GameRight's docs |
| `design/routes.yaml` | `look route`, `look context`, `prove load-graph`, `prove smoke --door/--job`; its `code_roots` by `doc code-map check`, `prove script-cap`, the lint group | you | the readers report `INFO`; no `code_roots` means the default roots (`scripts/`, `tools/data/`) |
| `design/*.md` | `look context`, `prove load-graph` | you | — |
| `design/code-map.md` | `doc code-map`, `look context` | you (first table); `code-map patch` maintains it | `code-map check` **fails** |
| `design/tunables*.md` | `doc tunable` | you | no rows to read |
| `design/tasks/*.md` | `doc task` | `doc task new` (folder, file, and index) | `task list` reports `INFO` |
| `tools/data/shot-flows/*.json` | `shot flow`, `shot flows`, `shot gaps` | you | the survey reports `INFO` |
| `tools/data/shot-flows/states.json` | `shot gaps` | you | `gaps` reports `INFO` |
| `tools/data/bakes.json` | `shot bake-check` | you | `bake-check` reports `INFO`, naming the file |
| `tools/data/scenes.json` | `shot capture` | you | any scene name accepted, passed to the driver verbatim |
| `tools/data/movies.json` | `shot movie` | you | `movie --list` reports `INFO` |
| `tools/data/tutorial_shots.json` | `shot tutorial` | you | reports `INFO` |
| `tools/data/text-size.json` | `shot textsize` | you; measurement runs come from the game | reports `INFO` |
| `tools/data/sfx-cues.json` | `media sfx` | you | `media sfx` **fails**, naming the file |
| `tools/data/dupes_allow.json` | `prove dupes --gate` | you, as exceptions are kept | read as empty |
| `tools/data/do_not_merge.json` | `prove extract` | you, as pairs are ruled separate | read as empty |
| `tools/data/unused_hold.json` | `prove unused` | you, as holds are kept | read as empty |
| `_logs/` | `look summary`, `doc prune` | the commands (shot and gate run logs, `lint move` reports, truncated-output detail files) | the readers report `INFO` |
| `SETUP_NOTES.md` | you and your agents | you, during setup | the setup's decisions live only in the session that made them |
| `generated/` | `prove catalogs` | only if you vendor GameRight's generated surfaces into your tree | the check does not apply — not required |

Not state: your project's `.godot/` cache and `.uid` files
are Godot's, written when the gates or shot runs launch it.

## What adoption does not require

- **No restructuring.** Simple adoption adds files; it moves
  and renames nothing.
- **No renaming your layout to match anyone else's** — under
  simple adoption. The surfaces above are the only paths the
  commands read, and each is adopted only when you adopt its
  step. (Full adoption is the deliberate exception: it moves
  docs — and, for a Godot project, scripts — into GameRight's
  layout, as its sections below define. A non-Godot project's
  full adoption moves no code at all: its layout is declared,
  not changed.)
- **No DepthDriver.** DepthDriver is the content pipeline, a
  separate tool with its own setup; GameRight never vendors
  or requires it. The boundary is drawn in
  [game-setup.md](game-setup.md#5-where-depthdriver-begins).
- **No vendored copy of GameRight.** It stays installed
  tooling, kept at the latest published version.
- **No surrender of your changelog's history** — see step 3.

## Full setup (opt-in): restructuring into GameRight's layout

**Read this first: full setup is the invasive option.** It is
one large, deliberate change to the repo — docs and scripts
move, the changelog changes shape, the game gains a shot
driver — and
it should be done as its own reviewed piece of work, never as
a side effect of adopting the tools. Do simple first. Nothing
in simple adoption has to be undone to go full later: the
entries, routes, code map, task files, and flow files all
carry over as they are.

(This section states the tier for a Godot game. A non-Godot,
Python-package project adopts the same tier in a different
shape — no code moves, and the engine-only pieces are named
not applicable rather than left unmet — prescribed in the
[next section](#full-setup-for-a-non-godot-python-package-project).)

What full setup adds, concretely, for an existing repo:

- **All design docs move under `design/`** (with `git mv`, so
  history follows) and are routed: `routes.yaml` gains a door
  for every doc, and `prove load-graph` runs green over the
  whole doc set instead of the few routed so far. Docs that
  lived in `docs/`, in the repo root, or beside the code are
  superseded by their `design/` locations; links and
  references are updated in the same change.
- **The two-folder split is adopted wholesale** in the same
  pass: the docs that govern how agents work — procedures,
  checklists, standing rules, wherever they lived, including
  interleaved among the design docs — move under `protocol/`,
  and each folder gains its `README.md` index in the shapes
  [doc.md](doc.md#the-design-documentation-system) specifies,
  the design index carrying its "What does not live here"
  boundary section. The root `AGENTS.md` gains the one short
  pointer section and stays slim. A doc still read from its
  old location is promoted by copy + pointer, never by move,
  per doc.md's moving-and-splitting rules.
- **First-party scripts move under `scripts/`** — the layout
  the Godot checkers verify against — in the same pass as the
  docs (again with `git mv`; `gameright lint move` rewrites
  references for cluster moves). Vendored code stays where it
  lives (`addons/` is excepted, as are `tools/`), and the game
  is re-verified after the move — import, boot, and the gates
  — before the setup is called done. This move is part of the
  tier's definition, not an optional garnish on it: full
  configuration means the tools working against the real
  tree, and a setup that leaves the code where it lay, however
  complete its docs and changelog, is a **partial
  configuration**, not a full one.
- **A code map covering every live script** is built from the
  tree (inventory with `gameright look scripts --root .`,
  one row per system) and held complete by `doc code-map
  check` — it supersedes any hand-kept script or system
  inventory the repo kept elsewhere. Because the scripts now
  sit under `scripts/`, the check's live-file universe — the
  `.gd` files under `scripts/` and `tools/data/` — actually
  contains the project's scripts, so its PASS is a real diff
  rather than an empty one. Confirm that, don't assume it:
  the map's rows name `scripts/` paths throughout, and
  `gameright look scripts --root .` lists the tree's scripts
  under that root. A code-map PASS over a universe containing
  none of the project's scripts is a vacuous pass, and a
  setup that produces one is partial, however green it looks.
- **The remaining doc surfaces are adopted wholesale**: the
  task files become the project's task record
  (`design/tasks/`), and the numbers that live in prose move
  into the tunables tables (`design/tunables*.md`).
- **The changelog discipline is adopted wholesale.** The
  file is reformatted into the scheme — release headings
  rewritten as `## M.m.p — YYYY-MM-DD`, the `## [Unreleased]`
  section retired for good (pending work lives in entry files
  now) — every change carries an entry with no exemptions,
  and the check is wired into the repo's CI so it is enforced
  rather than customary: run `gameright setup ci`, which
  generates the repo's GitHub Actions workflow with one job per
  check surface the tree carries — this check among them (the
  change set diffed against the PR base, the pattern GameRight's
  own `changelog-pr` workflow uses), and `setup ci --check`
  keeps the generated file honest from then on. On another CI
  system, wire the same command by hand — [setup.md](setup.md)
  lists the raw invocations. Releases are cut with
  `assemble` from then on. What is superseded: the old
  changelog format. The old releases' words are kept — only
  their headings change shape.
- **The shot protocol is implemented in the game**: a shot
  driver that parses the `--gameright-shot-*` family, poses
  the game, writes the PNG, prints `SHOT:` lines, and exits
  cleanly — plus flow files and a `states.json` covering the
  game's main UI states, so `shot capture` / `shot flow` /
  `shot gaps` run for real instead of surveying.
- **The full `tools/data/` set** the project has use for —
  movies, tutorial manifest, text-size contract, SFX cue
  spec, dupes allow and unused hold files — is in place and
  kept current by the checks that read them.

The script move is deliberate, not silent — it happens
inside this reviewed change, references rewritten, the game
re-verified — but under full setup it is not deferrable.
Recording the layout as an open question for later, the way a
simple adoption honestly can, is exactly the partial
configuration this tier rules out: the move is part of what
"full" means. (The godot-qa kit's layout remains configurable
in its Python API — `DupesConfig` / `UnusedConfig` — for
projects on the simple tier that keep a different layout
permanently; that is a simple-tier seam, not a full-tier
option.)

**Full setup is done when these four results hold** — they
are the tier's completion checks, and each is stated so it
cannot pass over an empty tree:

- `gameright doc code-map check --root .` PASSes
  non-vacuously: its live-file universe (`.gd` under
  `scripts/` and `tools/data/`) contains the project's
  scripts — the map's rows name `scripts/` paths, as above.
- `gameright prove script-cap --root .` passes clean
  against the real layout: **no layout strays** (no script
  reported stray for living outside `scripts/`, because none
  does), no duplicate basenames, and no oversize files —
  splitting an over-cap file to threshold is part of the
  setup, so a finished full setup carries none.
- `gameright prove load-graph --root .` PASSes over the
  whole routed doc set.
- `gameright look xref <a function name> --root .` finds its
  hit with **default paths** — no `--path` override pointing
  the tool at where the code used to live.

**Payoff:** the full savings — context, proof, docs, and
evidence all reading one layout, with the checks holding it
that way. **Cost:** the restructure itself, done once, on
purpose.

## Full setup for a non-Godot (Python-package) project

**The same tier, the other shape.** Everything above is the
full tier written for a Godot game. A project with no engine
— a Python package, the shape this section is written for —
adopts the same tier with the same meaning: complete
incorporation, no partial configuration. What changes is
which pieces exist. The design system, the roadmap, the
tasks, the changelog discipline, and the CI wiring are
engine-free and are adopted wholesale exactly as above. The
pieces that presume a game engine are not silently unmet —
they are **not applicable**, named as such below — and the
one structural move the Godot tier demands, the scripts
move, has a declared stand-in.

This section exists because DepthDriver — a Python package
(the `depthdriver/` package, 164 modules, plus `tools/`,
17 modules) adopting GameRight fully — had no prescribed
shape to adopt to: the full tier as written presumed
`scripts/` and `.gd` files (issue #132). What follows is
the shape it adopts to. attrs, the worked example of
[non-godot.md](non-godot.md), satisfies it today; the
completion checks at the end were run against both trees
when this section was written.

What full setup adds, concretely, for a Python-package
repo:

- **The docs move; the code does not.** All design docs
  move under `design/` and are routed, and the two-folder
  split is adopted wholesale — `protocol/` for the working
  rules, both indexes in [doc.md](doc.md#the-design-documentation-system)'s
  shapes, the slim root `AGENTS.md` pointer — exactly as in
  the Godot tier above. The code stays in its packaged
  layout: a Python package's layout is load-bearing (the
  packaging declares the packages; imports resolve by it),
  so no file of code moves to suit the checkers.
- **`code_roots` stands in for the scripts/ move.** The
  tree declares where its code lives — a top-level
  `code_roots` list in `design/routes.yaml` naming the
  package directories (DepthDriver declares its package
  directory and its tools tree) — and the checkers read the
  code there: `doc code-map check`, `prove file-cap`, the
  lint group, and the lookup commands. The declaration is
  this tier's structural commitment, the way the `scripts/`
  move is the Godot tier's: made once, in the open, and the
  tools verify against the real tree from then on.
- **A code map covering every live module** is built from
  the tree and held complete by `doc code-map check` over
  the declared roots' `.py` universe — the full diff: a
  module no row covers is UNMAPPED, a listed file that is
  not there is MISSING, a file in two rows is DUPLICATE.
  Confirm the universe is the project's real one, don't
  assume it: the check's own line reports the live count
  (attrs: 19 of 19 modules under `src/`), and the map's
  rows name paths under the declared roots throughout. A
  PASS over a universe containing none of the project's
  modules is vacuous, and a setup that produces one is
  partial, however green it looks.
- **The roadmap is the project's plan of record.**
  `design/roadmap.yaml` holds the plan — laid down by
  `doc roadmap init`, rendered to `ROADMAP.md`, the README
  block, and the badge — and `doc roadmap check` holds the
  renders true. A project adopting fully plans in it; the
  surface is engine-free and is adopted exactly as a game
  adopts it.
- **The remaining doc surfaces are adopted wholesale**:
  the task files become the project's task record
  (`design/tasks/`, held by `doc task check`), and the
  numbers that live in prose move into the tunables tables
  (`design/tunables*.md`) where the project has numbers
  living in prose — a package with none has nothing to
  move, and that is met, not missing.
- **The changelog discipline is adopted wholesale**, and
  the checks are wired into CI with `gameright setup ci`:
  the workflow it generates carries one job per surface the
  tree actually has — on a Python tree, the changelog,
  roadmap, code-map, contracts, load-graph, tasks, and
  file-cap jobs — and `setup ci --check` holds the
  generated file true against the tree and the GameRight
  that generates it. Releases are cut with `assemble` from then on,
  as in the Godot tier. A tree that wants the whole system
  in one run gets it from `gameright setup starter
  --code-root <dir>` (one flag per code root): the starter
  writes the `code_roots` declaration into its routes
  skeleton itself, generates the roadmap, task, and CI
  surfaces through their owning commands, and finishes by
  running the laid-down tree's own checks — on a tree that
  already has code, its code-map check names the unmapped
  files for the adopter to map, which is the first piece of
  real adoption work, not a starter failure.
- **`prove file-cap` is the size-and-duplication
  discipline**, with the per-type scopes as the package
  tree's honest answer. Declare the tree's types in the
  `file_types` section of `design/routes.yaml` — the
  extensions, and a limit the tree means: the 10,000-byte
  default is a game-script number, and a library's honest
  cap is its own (attrs declares 120,000). The
  duplicate-basename rule counts in the scope the type
  declares; undeclared, a Python type counts duplicates
  per package directory (`dupes: package`), because Python
  resolves modules by dotted path — one `__init__.py` per
  package and a `cli.py` per package are idiomatic, not
  collisions (issue #165). What the rule still catches on a
  package tree is a same-directory collision, which is the
  case that is a real hazard. At the full tier, compliance
  is part of the setup, in the same terms as the Godot
  shape: an over-cap file is split to threshold during the
  setup rather than recorded as a finding and left standing,
  and the code map covers every live module — complete
  mapping, not a subset.

**Not applicable to a non-Godot project** — named, so no
reader counts them as unmet:

- **The `scripts/` move** — replaced by the `code_roots`
  declaration above.
- **`prove script-cap`** — the Godot toolset's cap over
  GDScript; `prove file-cap` is its generic counterpart.
- **The shot protocol** — `shot capture` / `shot flow` /
  `shot gaps`, the `tools/data/` shot set (flow files,
  `states.json`, movies, tutorial shots, the text-size
  contract), and the game-side shot driver. There is no
  engine to pose. A package project's runtime evidence is
  its own test suite, which `prove selftests` runs (the
  `tests/` suite plus any standalone `--selftest` scripts).
- **The runtime gates and the godot-qa checkers**
  (`prove gd-load`, `prove dupes`, `prove unused`) — they
  load and run a Godot project; there is none.
- **The ship group's Godot targets** (the web/Pages export
  and the itch target) — they export Godot builds. A package
  releases through its own packaging, with the changelog
  discipline above as its release record.

**Full setup is done when these results hold** — the
tier's completion checks for a non-Godot project, stated
so the set cannot pass over an empty tree:

- `gameright doc code-map check --root .` PASSes
  non-vacuously: its live-file universe — the `.py` files
  under the declared `code_roots` — contains the project's
  modules (the check's line reports the count; the map's
  rows name paths under those roots), and the diff is
  exact: UNMAPPED, MISSING, and DUPLICATE all zero.
- `gameright prove load-graph --root .` PASSes over the
  whole routed doc set.
- `gameright prove file-cap --root .` PASSes with the
  tree's declared types: no file over its type's cap, and
  no duplicate basename in the scope its type declares.
- `gameright look func <a function name> --root .` finds
  its definition in the declared roots with **default
  paths** — no `--path` override pointing the tool at
  where the code lives. Its sibling `look xref <the same
  name> --root .` finds its hit on the same terms: xref's
  default search paths lead with the declared `code_roots`
  (the content folders `design/` and `data/` stay in the
  set — the declaration governs where the code lives, not
  where the docs live), so the step-2 xref check holds on
  a package tree exactly as it does on a Godot tree.
- The standing surfaces report green together:
  `gameright doc roadmap check --root .` PASSes,
  `gameright doc task check --root .` PASSes,
  `gameright setup ci --check --root .` PASSes against the
  tree and the generating GameRight, and
  `gameright doc changelog next --root .` derives the
  tree's base version — the changelog discipline is live,
  not just filed.

**Payoff:** the full savings, on the layout the project
ships by — context, proof, docs, and evidence all reading
one declared shape, with the checks holding it that way.
**Cost:** the docs restructure and the declarations, done
once, on purpose. No code moves.

## Check your adoption

Run from your repo's root; each check names the step it
proves.

```
gameright prove deps                                  # step 1: RESULT PASS (or FAIL naming the missing program — install it, re-run)
gameright prove contracts                             # step 1: RESULT PASS, with a commands count — the registry's size on your install; it grows as commands are added, so the PASS is the expectation, not any fixed count
gameright look xref <a function name from your code> --root .   # step 2: PASS, with the hit listed
gameright look context <a keyword from your game> --root .      # step 2: an INFO packet; its header names any sources still missing
gameright prove gd-load --all --root .                # step 2 (Godot): PASS, every script loads
gameright doc changelog next --root .                 # step 3: INFO naming your base version (and the next, once an entry exists) — a tree with no base version yet (a brand-new starter project, before its first release) FAILs "no base version": that is the expected pre-release state, and game-setup.md's route states the pick-up
gameright prove load-graph --root .                   # step 4: PASS once routes.yaml routes your design docs (INFO before)
gameright doc code-map check --root .                 # step 4: INFO while the code roots hold no live code (never a PASS over an empty universe); PASS once the map exists and the roots hold code (FAIL missing-code-map before — author the table)
gameright shot flows --root .                         # step 5: the flow survey (INFO while there are no flow files)
gameright shot gaps --root .                          # step 5: the coverage report (INFO while there is no states.json)
```

For a **full** adoption, four more results define done (the
full section above): `gameright doc code-map check --root .`
PASSes against a live-file universe that actually contains
the project's scripts (they sit under `scripts/` now — the
map's rows name `scripts/` paths), `gameright prove
script-cap --root .` runs with no layout strays,
`gameright prove load-graph --root .` PASSes over the whole
routed doc set, and `gameright look xref <a function name>
--root .` finds its hit with no `--path` override. If any of
those passes only because there was nothing for it to see,
the configuration is partial, not full.

For a **full** adoption of a non-Godot, Python-package
project, the defining results are the non-Godot full
section's: `gameright doc code-map check --root .` PASSes
over the `.py` universe under the declared `code_roots`
(the map's rows name paths under those roots),
`gameright prove load-graph --root .` PASSes over the whole
routed doc set, `gameright prove file-cap --root .` PASSes
with the tree's declared types, `gameright look func <a
function name> --root .` finds its definition with no
`--path` override, `gameright look xref <the same name>
--root .` finds its hit under the same declared roots,
and the roadmap, task, and CI checks
report green together. The Godot-only results above — the
`scripts/` universe, `script-cap`, the shot surfaces — are
not applicable to such a project, not unmet.

### The proof record: do not re-run what is already proved

These checks are deterministic functions of what they
read, so a verdict stands while its inputs stand — and
re-running a proved check every session is waste, not
diligence. The proof record makes the standing checkable:
it lives in `SETUP_NOTES.md` as a machine-kept block
(between the `gameright-proof` markers; the starter lays
the empty frame, and `gameright setup proof` keeps the
block — the rest of the file remains the project's).

**The first session** runs the closing checks in full,
then records them:

```
gameright setup proof --record
```

`--record` runs every step that has no standing verdict
and writes the block: per step, its verdict (the check's
own RESULT line), the instant, and an **input
fingerprint** — a hash of exactly what that check reads,
in the named groups of the table below.

**A returning session** reads the record first:

```
gameright setup proof --check
```

`--check` recomputes every fingerprint *without running
any check* and renders each step's state:

- **PROVED** — the fingerprint is unchanged and the
  recorded verdict was healthy (RESULT PASS or INFO).
  Skip the step; do not re-run it.
- **STALE** — an input changed; the render names the
  changed group. Re-run that step.
- **FAILED** — the recorded verdict was a failure. A
  failure is never skipped, however fresh: re-run it.
- **UNRECORDED** — no verdict stands. Run it.
- **EXCLUDED** — the step is never skipped, by name
  (below). Always re-run it.
- **ABSENT** — the step's command is not in this
  install; it takes no part.

After re-running the named steps, close with
`gameright setup proof --record` again — it runs exactly
the steps still owed and rewrites their entries; PROVED
steps are not re-run.

**Invalidation is a state, not a judgement.** A step is
skippable exactly when its fingerprint recomputes equal
*and* the recorded gameright version equals the installed
one: the installed version is an input to every step, so
a version change makes every step STALE at once. Nothing
else extends a verdict's life, and no session decides a
step is "probably still fine".

**What each fingerprint reads** (the same table the tool
implements):

| step | its inputs |
| --- | --- |
| `prove contracts` | the installed command registry |
| `prove gd-load` | `project.godot`; the `.gd` files; the Godot program version |
| `doc changelog next` | `CHANGELOG.md`; the unreleased entries; the git tags |
| `prove load-graph` | `design/routes.yaml`; the `design/`, `protocol/` and `docs/` docs |
| `doc code-map check` | `design/code-map.md`; the code files under the code roots |
| `shot flows` | the shot-flow files (`tools/data/shot-flows/*.json` except `states.json`) |
| `shot gaps` | `states.json`; the shot-flow files |

**Excluded from skipping, by name:** `prove deps` — its
subject is the machine's installed program set, and
fingerprinting it would mean probing every program,
which is the check itself; and the step-2 lookups
`look xref` and `look context` — their argument is a name
or keyword the session chooses each time, so there is no
fixed input set to fingerprint. Both always re-run; they
are cheap, and their freshness is the point.
