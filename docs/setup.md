# Setup — external deps are required, not optional

Part of [GameRight](../README.md). Machine setup is the other
half of [installing](install.md): the packages come from PyPI
— into the project's own environment, per install.md's
environment rule — and the programs they shell out to do not
come from PyPI at all.

The tools shell out to external programs, and those programs are part
of the setup, on the same footing as checking out the repo: without
them you get silent test skips and confusing failures. They are
declared per toolset — each toolset's own
`deps.toml`, bundled inside its package, with
[`deps.toml`](../deps.toml) at the repo root carrying core's manifest
and the field reference — what each one is, which commands need it,
how it is found, and how to get it. `gameright prove deps` aggregates
the manifests of the toolsets actually installed and judges that
install, so the list below is the full install's; a partial install
is only ever asked for its own toolsets' deps. A tree may carry a
`deps.toml` of its own at its root — its own machine facts, in the
same format — and the command run in that tree judges the carried
manifest merged with the toolsets' declarations. The required ones on a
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

The gate keeps failing while a required dep is missing, and
setup is not finished by its measure — but a missing dep
blocks only the commands that name it, each failing in plain
words when run. A project that uses none of them records the
absence in its setup record as a deliberate skip and
proceeds, re-running the gate when the machine changes.

## Starting a project: `setup starter`

Machine setup is half of it; a new project also needs the
design/protocol system the tools read, and `gameright setup
starter` lays it down in one run: the minimal core — the slim
`AGENTS.md` router section, the design index and first design
docs, the `design/routes.yaml` skeleton, the code map and
tunables starter surfaces, the core protocol docs, and
`design/prove_rules.yaml`, the prove umbrella's default
selection declared as the tree's own data — plus
whichever opt-in modules (`--module`) the project names; an
unselected module leaves no trace. Generated surfaces come
from their owning commands (`doc roadmap`, `doc task`,
`setup ci`), never static starter text, and the run finishes
passing the tree's own checks. The full
description is in [core.md](core.md#gameright-setup-starter-the-designprotocol-system-laid-down);
[adopting.md](adopting.md)'s step 4 walks the lay-down.

The starter's surfaces include the size caps — the file
types and limits `prove file-cap` enforces, and the
docs-size limit declared in `design/prove_rules.yaml`.
Those numbers exist so an agent can always read a file
whole: a floor to work down toward, not a ceiling to
renegotiate — when a file outgrows its cap the answer is
to cut the file, never to raise the number or the baseline
behind it. [prove.md](prove.md) states the doctrine.

```
gameright setup starter                       # the minimal core
gameright setup starter --module graph --module worker --language python
gameright setup starter --scenario shared     # the coordination profile
gameright setup starter --scenario solo       # the lean core, skips recorded
```

`--language <name>` is its own opt-in flag, not a module:
each name lays down one language-law doc
(`protocol/language-<name>.md`) plus a routes gate for that
language, and the flag repeats. Pass it only for a language
the project wants a written law for — a Python project is
not expected to pass `--language python`, and nothing else
depends on it.

The starter's prerequisites are few, and they are all of
them: the target directory exists (an empty directory is the
clean case; run in it, or name it with `--root` — the same
run either way), and nothing else — no git repo, no engine
project, no prior GameRight state. Files already present that
differ from the starter's own are refused in plain words,
never overwritten (`--force` replaces deliberately, and
never reaches the create-once files). One presence is not a
difference: the project's own `.venv` is excluded from that
refusal — a target holding only `.venv` is still the clean
case. A
tree that already carries a design/protocol corpus is
refused toward `--classify`, the worksheet that precedes any
move on such a tree.

## Scenario profiles: a setup carries what its scenario needs

Setup is guided by the project's usage scenario — a
setup carries only what its scenario needs. Two profiles
name the shapes. The starter takes the scenario as a
plan input — `gameright setup starter --scenario
<profile>` — and adjusts the installation to it; the
profile is recorded in `SETUP_NOTES.md` as data (a
machine-kept block between the `gameright-scenario`
markers) which the tools read back: it supplies later
starter runs' defaults, and `setup proof`'s closing set
and `setup ci`'s generated check set follow it.
Omitting `--scenario` takes no profile — the plain
shape.

**Shared multi-agent repo** (`--scenario shared`) —
several people and agents work in the repo at the same
time (the shape of a project whose tracker carries agent
issue triage and claims). It carries the coordination
machinery: the full tier; the `status` family in working
use (packets, claims and decisions verification, gates);
the coordination modules (`sessions`, `worker`,
`automation`), laid down by default; and the full
closing-check set — `setup proof`'s set adds the
coordination verification steps (`status claims-check`,
`status decisions-check`, `status gates-check`) as
never-skipped steps, and, once the tree declares its
coordination config in `design/status.yaml` (the
declaration those checks read), `setup ci` wires the
same three as CI jobs, so simultaneous work is checked
the same way whoever lands it.

**Solo-operator repo** (`--scenario solo`) — one
operator works in the repo (the shape of a single-author
game project). It carries the working core: the
design/protocol system, the checks either tier defines,
and a bug-report route needing no agent machinery. It
omits the coordination layer — no status-packet
discipline, no claims or decisions registers, no
coordination modules — and the starter pre-fills those
omissions as deliberate skips in `SETUP_NOTES.md`, so a
later session reads the absence as the decision it was.
A solo tree's closing set never carries the coordination
steps.

Changing the profile re-opens exactly the affected
steps: the added steps stand owed, the dropped steps
take no part, and the fingerprinted steps' verdicts
stand (the profile is not among their inputs). The
change is a re-run naming the new profile, with
`--force`: the module set changes with it, and a set
change is deliberate — the run names the differing
files, `--force` replaces them, and the old profile's
module docs stand as left standing (named in the run's
output and the protocol index) until the owner deletes
them or the selection renders them again. A scenario
block naming no profile is refused in plain words by
every reader: the record is the tools' data, and nothing
is read past it.

## The engine fact: a declared fact beside the scenario

Beside the scenario, a tree may declare its engine. The
starter takes it as a plan input — `gameright setup
starter --engine <engine>` — and records it in
`SETUP_NOTES.md` as data (a machine-kept block between
the `gameright-engine` markers, the platform fact's
form), where the surfaces whose behaviour differs by
engine read it back. The stated values are `godot`
(the tree is a Godot project), `other` (an engine that
is not Godot — declaration only; no tree content
states it) and `none` (the tree serves no engine).
The fact carries no module set and changes no defaults:
it is the tree's declaration of which engine it serves,
so a surface that branches on the engine can say which
one it took — the recorded fact when one stands, the
tree's own content (a `project.godot` at the root) when
none does. A Godot surface refusing a tree that declares
another engine names the declaration as its reason. A
tree with no engine block behaves exactly as it did
before the record existed, and an engine block naming
no stated value is refused in plain words, on the
scenario block's discipline.
### The posture: source control and read-only

The same block carries the tree's posture (issue #944),
recorded and changed the same way, by a starter run
naming `--source-control` or `--read-only`:

- `source_control: github | local-git | none` — where
  the tree's board lives. `github` (the default when no
  state is recorded) is the ordinary shape: board
  surfaces read and write GitHub. Under `local-git`,
  git works and the board lives outside GitHub: every
  GitHub surface stands down by name — a plain-words
  statement of the posture and what it disables, never a
  failure or a fabricated local answer — local surfaces
  keep working, the changelog states why its compare
  links are absent when the origin is not github.com,
  and the status packet's repo pool accepts path-only
  entries (a path naming a local tree, whose
  board-derived sections read unmeasured-by-posture and
  whose gauges read from the tree at the path). Under
  `none`, source control is off: the git-purpose
  surfaces stand down by name too, and git plumbing
  degrades exactly as it does on an unversioned tree.
- `read_only: true | false` — the evaluation posture
  (default `false`). Under it, every acting surface
  takes its read form where one stands (a sweep's dry
  run, the packet's dry run) or stands down by name.

The read-only classification stands whole (issue
#1123): every command in the registry stands in one
of three classes under the posture. **Reads** are
unaffected — the class is mechanical, exactly the
set the MCP front door's classification rules a
read, read from that table and never restated.
**Acts with a read form** run their read form, and
the run says so on its face: a writer's `--dry-run`,
a baseline saver's check without the save, a
checker's `--check` — the form the surface itself
states. **Acts with no read form** stand down
by name, in the posture's standing words. The
acting classes are stated per command in
`gameright.core.readonly`, beside the MCP
classification they must agree with — and the
agreement is a standing check, not a hope: a call
the MCP classification rules writing never runs
untouched under the posture, and the specimen grid
proves it per argument-decided command. The wiring
is a gate at dispatch — the one layer both the CLI
and the MCP server pass through — which forces a
read form's arguments and re-judges the call (a
call the form cannot bring to a read stands down
instead), so no acting surface writes on a
read-only tree by accident of never having been
asked. Surfaces wired in their handlers before the
classification stood (the claims family, the
packet, the roadmap, the sweeps) keep their own
words; the gate defers to them. The starter is the
posture's change act: its classify and check forms
read, a run naming a posture state records the
change and proceeds, and any other lay-down on a
read-only tree stands down. A completeness read
pins the classification against the registry: a new
acting command unclassified under the posture is a
named failure, the way the MCP classification's own
pin guards it.

The posture's state is readable from the surfaces
themselves: `status gauges-check` names it on its face,
the packet carries it in its `posture` field and names
it on its first lines, and a stood-down surface's own
statement names it. The generated CI is GitHub Actions
only; on any other CI host, the same headless commands
the workflows run are wired by hand — and the
GitHub-API surfaces (the claims sweep, the issue
sorter) read their API host from `GITHUB_API_URL`,
default `https://api.github.com`, while the `gh`-seam
surfaces inherit the host `gh` is configured for.

### A setting in the same block: the Understand web search

The block also carries the tree's settings (issue
#1439) — named true/false values that govern bundled
texts rather than commands, recorded and changed the
same way, by a starter run naming the setting's flag.
The first is `understand_web_search` (default `false`,
changed by `--understand-web-search true|false`): it
governs the Understand step's language. On, an
Understand facing ground it is uncertain of — a
mechanism or failure class not yet solved, a cause not
established, an approach with no named precedent —
searches the web for prior art as part of the step,
before any design hardens; the search's returns join
the step's inputs as collection, and the weighing
stays in the step. Off, the step's text carries no
such move. The setting shapes the text by rendering
it: every serve of a governed text under the tree
reads the one form the recorded value shapes, with no
conditional branch and no second file — the mechanism
stands in [the skills manual](skills.md#settings-a-text-that-renders-from-the-trees-record).
A tree recording nothing behaves under the stated
default, and a value outside true/false is refused in
plain words, on the block's discipline.

## The platform fact: the platform the tree serves

Beside the scenario and the engine, a tree carries its
platform as a declared fact. The starter detects the
platform it runs on (`windows`, `linux` or `macos`;
any other platform is recorded in the platform's own
words) and records it in `SETUP_NOTES.md` as data — a
machine-kept block between the `gameright-platform`
markers, in the scenario block's form: written at
lay-down, and recorded by a scenario-naming run on an
existing tree that carries none. A standing block is
the tree's declared fact, changed by editing it; a
tree with no block behaves exactly as it did before
the record existed, every reader taking the platform
as unstated.

What reads the fact is everything that constructs
something platform-shaped:

- **Program names.** The console script a surface
  resolves beside the running interpreter is named by
  the platform — `gameright.exe` on Windows.
- **Command lines.** A declared command (a prove
  case's `run:`, an MCP server command, a mechanism's
  substrate command, a reviewer command) is split by
  the platform's grammar: POSIX quoting off Windows,
  the Windows argv grammar on it, where a backslash is
  a path character rather than an escape. A case
  declaration whose quoting does not close is refused
  at declaration, naming the grammar it was judged by.
- **Generated CI.** The workflows' runner follows the
  recorded platform: `windows` generates
  `windows-latest` with the jobs' `run:` steps
  stated in bash (the shell the generated scripts
  are written in); `linux`, and a tree recording
  nothing, generate the `ubuntu-latest` form they
  always generated. The provisioning follows: on
  Windows the Godot fetch names the win64 archive, and
  the package install becomes a verification that the
  declared programs stand on the runner. A tree
  recording any other platform is refused at
  generation, in plain words — no runner form is
  stated for it yet.
- **Line endings.** The files the setup writes carry
  `\n` endings on every platform; the write form names
  them rather than leaving them to the platform's text
  mode.

## The scenario census: every posture, dispositioned

The scenario profile states one axis of usage —
coordination, above. The census (issue #945) took
every other axis a real user can differ on and gave
each a disposition on the record: **adopt** (the
posture is a stated scenario, its shape stated),
**exclude deliberately** (out of scope, as a decision
with its reason), or **stand down by name** (the
system detects the posture and says plainly what does
not apply). A posture with no disposition would leave
its behaviour to accident; none stands undispositioned.
Each disposition below is judged against the tree as
it stands, and names its evidence.

- **Git without GitHub — adopt.** The posture is the
  scenario block's `source_control` key (#944): under
  `local-git` the board lives outside GitHub — every
  GitHub surface stands down by name, local surfaces
  keep working, the packet accepts path-only pool
  entries, and the changelog states why its compare
  links are absent when the origin is not github.com;
  under `none`, source control is off and the
  git-purpose surfaces stand down by name too. A
  non-GitHub host that speaks the GitHub API is served
  inside the `github` state: the API surfaces read
  their host from `GITHUB_API_URL`. The starter's
  generation phase takes the posture's behaviour too
  (#1124): under `local-git` and `none` it renders no
  CI workflow files and names the stand-down in the
  run's output, in the same words `setup ci` speaks;
  workflow files already standing from an earlier
  `github` run are left standing by name — named in
  the output, never compared or removed.
- **Windows-native — adopt.** The posture is the
  platform fact (#946): the platform is detected,
  recorded, and read by every platform-shaped
  construction — program names, command-line grammar,
  the generated CI's runner form, line endings. The
  boundary stands named inside the adoption: `macos`
  is a stated platform name whose constructions
  follow the POSIX forms, and no macOS runner form is
  stated — a tree recording a platform with no
  runner form is refused at generation in plain
  words. The coverage sweep's two Windows cures were
  the adoption's own tail, and both have landed: the
  block writers' write form (#1093) and the prove
  fallback's venv layout under the Windows runner
  form (#1092).
- **Offline — adopt the stated form, not new
  machinery.** The per-surface degradation already
  existed and was mostly honest — a published figure
  degrades to `unknown`, never a fabricated zero; an
  install's expected-version chain ends at "no
  source"; a board gauge reads unmeasured. What the
  census added (#948) is the posture itself: one
  reachability probe per process states it, and
  a surface that degrades for reachability names the
  posture as the shared cause, in shared words, then
  states its own consequence. A read that fails for
  another reason keeps its own words — the posture is
  stated when it is the cause, not as a guess.
- **Human-only operation — adopt.** The posture is
  the route profile's `operator` fact (#950): `agent`
  by default, `human` the other closed value, refused
  in plain words otherwise and refused on route
  entries. A human profile renders the operator doc
  in place of the agent setup doc — the route's steps
  in second person, the profile's facts as the
  operator's own, agent-only machinery named as not
  applying — and `doc skills --operator human` prints
  the skills in the same voice; a shipped example
  profile rides the local route. The coordination
  machinery a person does not need is the solo
  profile's deliberate skip, so the axes compose: a
  human operator in a solo tree is served by both.
- **Read-only evaluation — adopt.** The posture is
  the scenario block's `read_only` key (#944),
  sharing the source-control key's home: under it,
  acting surfaces take their read form where one
  stands (a sweep's dry run, the packet's dry run)
  or stand down by name, and the packet carries the
  posture in its fields. The adoption's named tail:
  the full acting-surface classification over the
  whole registry — every acting surface wired to its
  read form or its stand-down — is filed as its own
  build (#1123), stated on #944's landing
  record and carried out there, not here.
- **Other engines — adopt the fact; exclude the
  toolsets deliberately.** The engine is a declared
  fact of the tree (#949): `godot`, `other`, or
  `none`, recorded beside the scenario block and read
  by the surfaces whose behaviour differs by engine;
  a Godot surface refusing a tree that declares
  another engine names the declaration as its reason,
  and the portable path — the design-doc core, the
  non-Godot route, the docs — is stated whole.
  Unity, Unreal, or other-engine toolsets are
  excluded as a decision: they would be new product
  scope, not a posture, and the engine fact is where
  such scope would state itself if it ever
  lands.

The census also found axes the filing did not list.
Each stands stated in its own home, recorded
here so the set is complete in one place:

- **Platform** — the running and recorded platform
  (#946), the platform fact above.
- **The agent axis** — which agent harness serves the
  tree: stated by the route profiles, with the
  bundled skills laid down natively where each
  harness loads them (#947). The census's sharpening
  stands as its evidence: what good are skills if an
  agent doesn't use them as skills?
- **CI host — exclude deliberately.** The generated
  CI is GitHub Actions only. Generation for other CI
  hosts is out of scope as a decision: the portable
  surface is the headless commands the workflows run,
  wired by hand on any other host, as the posture
  section above states. A generator per host would
  multiply the generated surface for a posture the
  command form already serves.

The axes compose: a tree carries one profile, one
posture pair, one platform fact, one engine fact, and
a profile per route, each stated independently
in the homes above — no axis's disposition borrows
another's. The builds the adopted postures still
need stand filed and named in their dispositions;
this census carries the record, not those builds.

## Which agents: routes

Scenario selects the machinery; routes select the
agent-facing files, declared in `design/routes.yaml`.
The starter takes them as plan inputs
(`--route local --agent grok-build`) and renders the
agent-facing files — route protocols, per-profile files,
each profile's placed skills in its agent's native skill
location (issue #947), the Cloud route's Refactorer
charter — and `setup starter --check` audits them against
the declaration. [routes.md](routes.md) gives the full
account.

A tree whose operator is a person, not an agent, declares
it on a profile — `operator: human` in the same
declaration — and the generated surfaces render in
operator voice instead: an operator doc in place of the
agent setup doc, and the router naming the human.
`gameright doc skills --operator human` prints the bundled
skills in the same voice. The declaration is the only
input; nothing is configured anywhere else.

## The checks in CI

Every check is a headless command with an exit code, so CI wiring
is one generated file on GitHub Actions:

```
gameright setup ci
```

It detects the check surfaces the tree carries and writes
`.github/workflows/gameright.yml` with one job per wired surface
(see [core.md](core.md)). The workflow goes stale as the
project grows: add
the first `project.godot` or the first scripts and
`gameright setup ci --check` reports the workflow
out of date — regenerate it with `gameright setup ci
--force`. That staleness is the expected consequence of the
tree growing, not a defect in the lay-down. Which of its
three causes applies — the generating version moved, the
check surfaces moved, or the file was edited by hand — is
readable from the workflow's stamped header and job set
against the check's RESULT line; [game-setup.md](game-setup.md)'s
route (step 7) states the reading. Other CI systems get no generator — the
workflow is a thin shell over these raw commands, run from the
repo root on each pull request, and any CI can run them as-is
(install the latest `gameright` first — `pip install --upgrade gameright`;
a project that has chosen to pin pins its CI the same way):

```
# the changelog entry check — the one job with plumbing: it needs
# the change set diffed against the PR's base ref
git diff --name-status "origin/<base>...HEAD" > change.diff
gameright doc changelog check --root . --diff change.diff --base-ref "origin/<base>"

gameright doc roadmap check --root .    # when design/roadmap.yaml exists
gameright doc code-map check --root .   # when design/code-map.md exists
gameright prove contracts               # when design/routes.yaml declares doors
gameright prove load-graph --root .     # when design/routes.yaml declares doors
gameright setup starter --check --root .  # when design/routes.yaml declares routes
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

### The coupled form, and guard-gated jobs

The generation also reads the form the tree declares for
itself (issue #806), so a regeneration carries the tree's
stated decisions instead of reverting them.

A tree coupled to the harness — its `coupling.toml` names a
gameright partner it *consumes* (a partner entry carrying
`packages`) — generates the coupling's CI form. Every job
checks the partner out at its declared branch under
`.coupling/<dir>` and installs its toolsets editable from
that checkout by running the tree's own coupling tool
(`tools/coupling.py setup --partner-path … --partner …
--current --no-config` — the partner named, so the pass
binds its path to that partner alone): CI judges with the
partner's live main, the same tree a coupled workstation
judges with, and no job installs a published copy. What
installs is derived at setup from the partner tree's own
declaration — its root project's pins read through the
pyprojects that carry them — so a distribution joining
the partner enters every coupled install with no
consuming tree's list changing by hand (issue #1004); the
declaration's `packages` remains the tree's statement of
what it consumes, the list the surface wiring reads. Setup-python caches pip keyed on
the coupling tool, and the version report names the
partner's core dist — the partner's packages release
together, so its version is the coupled tree's. The
diff-driven jobs (changelog, prove) take the coupled shape:
the full checkout, the base ref read from the pull request
directly, pull requests only, and no second-judge fallback
(the fallback's premise is a published judge; the coupled
form has none). The declaration's optional `[ci]` table
carries the one CI fact no other declaration names:

```toml
[ci]
python = "3.13"   # the interpreter the generated jobs run
```

Absent, the jobs run the generator's standing default. The
generated-surfaces job, when the tree carries a surface with
a render, installs in the same form — the verify read is the
tree's tooling too.

The coupled form also stands each job on the install that
must run it (issue #826). A coupled install carries exactly
the toolsets the declaration's `packages` name, so a
surface the tree's files earn whose check a toolset the
declaration does not consume registers — the script-cap
check is the gameright-godot toolset's; the doc and prove
toolsets own theirs — is not wired: the job's own install
would not carry the command, and the job would be red from
its first run without saying anything about the tree, the
deps shape above on the toolset axis. The surface is still
detected and reported, a comment in the workflow stands
where its job would have stood, and the report names the
toolset to consume to wire it. The verify read names a
surface not verified on the same terms. The published form's
install carries every toolset, so its wiring is unchanged.

A tree that declares its guards — a `GUARD_INPUTS` registry
in its `tools/affected_tests.py`, naming which surfaces a
change can stale — generates the guard-gated shape for
every plain job whose surface the registry names (the
surface key's spelling in the registry is its own:
`code-map` is guarded as `code_map`). The job checks out at
depth 2, a gate step asks the guard tool whether this
change touches the surface's inputs, and everything after
the gate carries its verdict as a condition. A not-touched
job runs a skip-verdict step instead: a SKIPPED section in
the job summary, a warning annotation, and a companion
check run named `<job> — SKIPPED (not run)` with the
skipped conclusion, so the job's green reads as a skip in
the checks list, not a pass. Non-PR events always run the
check in full — the scoping is a pull-request property, and
the default branch stays the place the whole tree is
verified. The changelog and prove jobs are never gated: the
changelog check is diff-scoped by its own tooling, and the
prove umbrella is itself the selection. Where any job is
gated, the workflow also carries a concurrency block — a
pull request's superseded runs cancel; pushes to the
default branch never do.

Either declaration standing but unreadable — an unparseable
`coupling.toml`, a consuming partner missing its URL,
branch or directory, a coupling tool the tree does not
carry, a guard tool with no readable registry — is a
plain-words problem and the command writes nothing: the
generation stands on those declarations, so it reports a
broken one rather than defaulting past it. Before this
form existed, a coupled consumer's regeneration at landing
could not stand at all: the generated file carried none of
its stated shapes, so committing the render would
have reverted them, and the consumer's landing carry
judged the standing workflow's *correspondence* to the
generation instead. With the form generated, the workflow
is the generator's render there too, and the commit-time
regeneration (below) carries it like any other tree's.

### Keeping generated surfaces fresh: the commit-time hook and the verify read

Generated surfaces are derived content. They are kept fresh
where they are caused — at commit time — and CI's part is to
check that they were, authoring nothing.

`gameright setup hooks` installs a pre-commit hook: a commit
that touches a generated surface's inputs regenerates the
surface — twice, the second pass changing nothing the first
did not already settle (the double-render idempotence law) —
and stages what the render changed into the commit being
made, so the surfaces ride the commit that causes them. No
bot authors them after the fact. The hook's discipline
stands under `gameright setup hooks` in docs/core.md.

CI verifies, and only verifies. A tree carrying a surface
with a render gets a `generated` job in its checks workflow,
running the one verify-only read:

```
gameright setup verify --root .
```

The read renders every declared surface twice in a scratch
worktree of the committed tree — one worktree per surface,
so each surface is judged against the judged tree alone,
the two passes standing on one board snapshot — and compares
the committed files against the settled render. Each surface
is judged in its own adjudicated form: a tree-input surface
(the registry surfaces, the code map, the size baselines,
the CI workflows, the showcase site) standing behind its
render fails the job, naming the surface and its stale
paths; a render that does not settle fails as a render
defect; the roadmap, whose render takes the live board —
an input outside the tree — is named as a regeneration note
when it stands behind the board read, never a failure (the
roadmap check's standing discipline). The judged tree is
never written, and each scratch worktree is removed in the
act. The same read runs by hand: it is the catch for a
commit made without the hook (never installed, or git's own
`--no-verify`).

This division replaced the auto-render (issue #1308): the
workflow that re-rendered the surfaces on every push to the
default branch and committed the result back — by direct
push, or as a landing-cure pull request from the standing
cure branch where branch protection refused the push — is
retired, and with it every bot-authored commit and
bot-authored pull request this setup produced. A tree still
carrying `.github/workflows/gameright-autorender.yml`
carries the retirement's leftover: `gameright setup ci
--check` names it as such. Delete the file. The workflow
files themselves move the way they always did on the seat
route: a worker running `gameright setup ci` under an
identity that holds the workflows right, in a regeneration
pull request — the platform refuses a workflow-file push
from a job's own token (GH013), so no job ever pushed one.

One case remains, and it is a thirty-second fix: two live
branches that both change the source and render can still
conflict on the generated files when they merge. Resolve it
by re-rendering the merged source once (`gameright doc
roadmap render`) and committing the result; the conflict
was never in the generated files, only in which render of
the merged source is current. The merge driver
(`gameright setup merge-driver`) automates exactly that for
the surfaces it declares.

Other CI systems: the read is one command (above). Run it
from a job that fires on pull requests and pushes, in a
checkout of the tree, and the same verification holds.

### The PR sweep's workflow

A second generated workflow stands apart from the checks
workflow: a tree
that carries the PR sweep's settings file, `.github/pr-sweep.yml`,
earns `.github/workflows/gameright-pr-sweep.yml` from the same
`setup ci` generation — written, drift-read by `--check`, and
regenerated at commit time on the same terms. It is not a check on
the tree's changes, so no job for it stands in the checks
workflow (a comment there says why, where its job would have
stood): `gameright status pr-sweep` is a scheduled actor over
the repo's open pull requests. The workflow runs it hourly and
on manual dispatch (with a dry-run input) — triggers no commit
message can suppress — under the least permissions its acts
need, installing the latest published gameright and reporting
the version it resolved before the sweep runs, like every
generated job. What the sweep judges, and the settings it
reads, stand in docs/status.md.

### The claims sweep's workflow

A fourth generated workflow stands on the same terms: a tree
that carries the claims sweep's settings file,
`.github/claims-sweep.yml`, earns
`.github/workflows/gameright-claims-sweep.yml`. It is not a
check either, so no job for it stands in the checks workflow:
`gameright status claims-sweep` and `gameright status
claims-event` are actors over the repo's issues, reconciling
the claim board to the claims ledger. The workflow carries
two jobs under one concurrency group — an event job that
handles a comment's posting or an issue's closing as it
lands, and a sweep job that walks the board hourly and on
manual dispatch for what no event announces — under the
least permissions the acts need (`issues: write`,
`contents: read`), installing gameright in the tree's form
and reporting the version it resolved, like every generated
job. What the sweep does, and the settings it reads, stand
in docs/status.md.

It prints one line per declared dep — found (with version and where)
or MISSING with how to get it — and **fails** while any required dep
is absent. Run it after installing, and run it first when a tool
misbehaves on a new machine. CI installs the declared deps it can
(ffmpeg, xvfb, fontconfig, tesseract-ocr, Pillow) before running the test suite, so
dep-backed tests run there instead of skipping. CI also
installs the gameright-img package from `packages/gameright-img`
(its deps stay declared in that package's own pyproject, per
the deps.toml boundary) and runs its suite, so the
OpenCV-backed tests run in CI too.

## The warm tree-venv: `setup warm-venv`

Every seat used to build its environment from
scratch — a venv created, ten packages
editable-installed, the image wheels downloaded —
before writing a line, and the next seat repeated
it identically. Issue #1480 names that leg pure
repetition and splits it in two. `gameright setup
warm-venv --out ~/.venvs/gr-<seat>` materializes a
seat's venv from a **template**: one venv per
(repo, interpreter, extras) fingerprint under
`~/.venvs/.warm/`, holding the interpreter and the
extras payload (Pillow by default; `--extra` names
another set), built once and reused by every seat
whose fingerprint matches. The materialization
copies the template, rewrites the template's path
in the copy's scripts and `pyvenv.cfg`, then runs
only the seat-specific step — the tree's own
packages editable-installed against the seat's
tree — and an import proof. A moved fingerprint
builds a new template beside the old and retires
the old only after the new one proves; a standing
`--out` is refused, never overwritten.

The command reports its own spans — template,
copy, editable, proof, total — on its face. First
live readings (2026-12-20, this build's own seat):
51.5s with the template built inside the run, 49.0s
on reuse, against 145s for the from-scratch form
the same seat paid hours earlier. What remains is
the editable loop itself (~46s, the per-target
builds), standing measured for the next cut. Over
MCP it classifies as a **write**.
