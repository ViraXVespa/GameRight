# GameRight token-efficiency benchmarks

GameRight's headline claim is that an agent working **with** the harness spends
fewer tokens than the same agent working with plain shell/grep/file tools.
This suite is the honest, repeatable test of that claim: the same job, on the
same real codebase, run under three arms —

- **WITHOUT** — a pristine clone of the subject repo, plain tools only.
- **WITH-SIMPLE** — the same clone after a *simple* GameRight adoption
  (incremental, no restructuring).
- **WITH-FULL** — the same clone after a *full* GameRight adoption (opt-in
  restructuring into GameRight's layout, for full savings).

The working hypothesis — stated as a hypothesis, not a conclusion — is that
full adoption costs more up front than simple adoption and saves more per
job. This benchmark exists to test whether that is true. It is equally
possible that simple adoption captures most of the savings, or that on a
given job the harness does not pay for itself at all; the suite reports
whatever the runs show.

Nothing in this directory is shipped in the GameRight packages. It is repo
tooling: subjects, checks, a runner, and the results record.

**The suite is self-contained with this repo** (the project owner's
architecture ruling, 2026-12-13: "all of this benchmark stuff should be
specific to the GameRight repo"). Machinery, subjects, and procedure live
in the repo; everything else the suite needs — subject trees, golden
setup snapshots, run state, and the scorer-side key custody (#483) —
lives in the repo-defined work area, `benchmarks/work/` under the repo
root: never committed (gitignored), and never scattered across a
machine's home directories. The runner derives that root from its own
location, so any clone on any machine resolves its own; `--work-root`
and `$GAMERIGHT_BENCH_WORK` override it deliberately. The pre-ruling
sprawl (suite state in home-directory folders outside any repo) is the
counterexample this retires; recorded rows and historical notes that
name those paths stand as history. A campaign is run from the suite's
standing checkout — the checkout whose work area holds the standing
state (benchmarks/work/README.md): a fresh clone's work area starts
empty by design, its goldens read as not standing and the attrs tree
does not stand there, so a fresh clone is a code checkout, never a
campaign seat.

## The measurement source

Token counts come from Muse's own per-agent usage records. Every agent
session is recorded in the `agent.agent_message_token_usage` table
(`agent_id`, `message_id`, `input_tokens`, `output_tokens`); summing one
benchmark agent's rows by its `agent_id` gives that run's totals.

The suite's sessions run on the Muse runtime — the runtime whose
records these are. The model is the hub's campaign choice: one model
for every session of a batch (Confounds), named on every row
(`--model`). The choice lives in the campaign record — the hub's
commissioning note for the run (its issue or run note) — which
the hub hands to the agent with the commission, as an input to
the run: the agent takes the model from it, and no session is
dispatched under a record that does not name one. The documents
state the requirement; the record the agent is handed states
the value.
A row produced by another runtime names that runtime's
instrument instead (The instrument is named).

Semantics, stated once and used everywhere:

- **Input tokens** = the total tokens processed across the session,
  including context re-reads on each turn. This is the standard
  session-consumption figure, and the fair one: every arm is measured
  identically.
- **Output tokens** = the tokens the agent generated.
- **Headline = input + output**, with the split always reported alongside.

The hub retrieves the numbers by `agent_id` after each trial completes and
records them with `runner/record.py`. The suite's scripts never query the
database themselves; the numbers are passed in as recorded facts.

Also recorded per run: tool calls, turns, success (binary, by the subject's
own check — a failed job counts as failed regardless of tokens), the agent
and model ids, the GameRight version in play, the Godot version the host
reported (see below), the job prompt's SHA-256, any drift observed (see
Prompt discipline), and the date.

## The instrument is named

New rows name the token counter that produced the figures
(`--instrument` on `runner/record.py add`). The summary does not pool
two counters into one median. A comparison whose arms name a counter
names each counter, and cross-instrument figures are not silently
combined. Rows already in the record predate the field. They are the
Muse source named above and are not backfilled. An empty instrument
on those rows means that source. New rows from the suite's own Muse
sessions name the instrument `muse:agent.agent_message_token_usage`.

`benchmarks/token_usage.py` reads a Grok Build session through
`grok usage` and emits the row's token fields with the instrument
`grok-usage`. Input is the session's `inputTokens` (tokens processed,
including cache re-reads). Output is `outputTokens`. Total is
`totalTokens`, and the script refuses the row unless total equals
input plus output. The headless `--output-format json` split, where
`input_tokens` is uncached only, is a different counter and is not
accepted.

## The Godot version is recorded, not staged

Every row names the Godot version the host actually carried
(`--env-godot` on `runner/record.py add`, required on new rows): the
output of `godot --version` on the machine that ran the cell, flavour
included — `4.7.2.stable.steam.ed1daf0bf` is a fact; `4.7.2` alone is
a summary. The version is **read from the host at run time and
recorded, never installed, pinned, or staged by the suite** (the
owner's ruling, 2026-12-13: "That's something that should be tracked
in the benchmarks, not an additional setup step."). The suite has no
Godot staging step: whatever engine the host carries is the engine
the cell ran on, and the row says which. The summary names the
versions a group's rows were recorded under, per arm or tier, and
does not silently pool two builds into one figure. Rows already in
the record predate the field and are not backfilled.

**The engine is the one installed on the machine.** `GODOT_BIN`
names that executable. The tools launch it with the subject
project as the working directory, and pass that same directory as
`--path`. Leave the executable where the install put it. Do not
copy it into the work area, a cell, or a second directory on
`PATH`.

The installed program is the executable plus the files beside it.
A Steam install includes `steam_api64.dll` in that directory.
Those files are found because they sit next to the executable.
The working directory of a run is the project, not the install
directory, so a copied executable does not bring the install with
it. A session that cannot start that copy searches the rest of
the disk, and that search is how it finds the other prompts and
the earlier runs.

## Arms and starting states

All three arms start from the same pinned clone of the subject repo
(fetch-don't-vendor: the runner clones at the recorded commit; someone
else's game is never committed into this repo).

- WITHOUT starts from the pristine clone. The agent may use shell, grep,
  sed, and file reads/writes — but **not** `gameright` commands, on
  either surface: no CLI on PATH and no GameRight MCP server (see
  Environment control).
- WITH-SIMPLE and WITH-FULL start from a golden snapshot produced by the
  setup phase for that tier (below). The agent may use everything,
  including `gameright` — CLI and MCP surface both (see Environment
  control). GameRight is installed **from PyPI at the published
  version**, the way a real user installs it — never from a dev
  checkout. Where that install lives and whose it is — the install
  topology — is stated once in *The install topology* below, and is
  part of what "installed" means for a with-arm run. The version
  expected for a subject is pinned in its subject record; the version
  actually installed is recorded in every result row. (How the pin
  reconciles with the canonical prompt's install-latest instruction
  is stated once in *Which version a setup installs* below.)

**Subject selection — the mess is a requirement, not a preference
(the owner's methodology ruling, 2026-12-13).** A subject proves only
what its state exercises. The current subjects exercise the harness's
orientation and layout claims, but a subject with no size problems
cannot measure the full tier's cap-compliance value: as the owner put
it, "if you weren't doing full size checks, but there weren't any
size issues in the repo you used to test, is it really a good
benchmark repo to use?" — and, correcting an earlier framing of this
as a future nicety: "Not a future subject. Our benchmarks should
benchmark what they are supposed to benchmark." The gap is a defect
in the current suite, fixed in the pass that records it: the suite
carries a subject that is messy in the dimensions the full tier
claims to fix — oversize files, a foreign layout, unmapped areas —
selected and pinned under the same discipline as the existing
subjects, with the mess documented in its subject record as the
reason for its selection. Until that subject's cells exist, the
full-vs-simple delta on the tidy subjects mostly measures overhead,
and their rows are read with that qualification.

For this run the headline measurement comes from that one
comprehensive case (the owner's final shape, the same day: "the
main benchmark should really be able cover everything in one go").
The guard and attrs subjects complete the owed matrix as they
stand — the guard's reorganize evidence is its own case in the
record, not lost work. **Focused dimensional cases** (a pure size
case, a pure reorganize case, run to isolate which dimension
drives the effect) are **deferred by the owner's ruling, gated on
her Grok Build quota** — recorded on issue #110 with the GameRight
desk as their watcher; they are not part of this run.

Every run is a fresh agent session with no knowledge of the other arms or
of previous runs. Same model, same job prompt, same starting state per arm.

## Prompt discipline — and the two-prompt matrix

Job prompts are written to prevent task drift. Each subject ships **two**
fixed prompts for the same underlying job, run across all three arms:

- **Prompt A — direct.** One concrete deliverable, explicit in-scope and
  out-of-scope boundaries, and the mechanical success condition stated
  in the prompt itself — no open-ended wording ("improve", "polish",
  "enhance") that invites interpretation.
- **Prompt B — loose.** The same job worded the way a real user casually
  would: conversational, no scope lists, no stated judging terms. The
  looseness is in the wording, not in what's checkable — every fact the
  check asserts is still stated, the expected end state is identical,
  and the same mechanical check judges both prompts.

Both texts live in the subject's `job-prompt-a.txt` / `job-prompt-b.txt`,
are **byte-identical in every run of their kind** (they name a fixed
run-tree path, which is why the runner's default prepare destination is
fixed), and each run row records which prompt ran and its SHA-256 — a
revised prompt can never silently change what is being measured. The
same discipline applies to the setup prompt, whose text is the published
canonical prompt, hash-recorded per setup row.

Results are reported **per prompt, never blended**: the comparison the
suite exists to surface includes whether the harness's advantage holds,
grows, or shrinks under loose prompting, and whether drift differs by
arm under B.

**Drift is recorded, not scored.** Each run row carries a `drift` field:
`none`, or a short description of work the agent performed outside the
job's stated scope, noted by the hub when recording the row. Scoring
stays with the mechanical check — a drifted run that passes still
passes — but the drift stays visible in the data (the summary lists
drifted runs per prompt) rather than being silently averaged in. Drift
matters most under prompt B; it is recorded for A runs too.

## The install topology — the with-arm install belongs to the run

"Installed from PyPI" names where the bytes come from. It does not
say where the install **lives**, whose it is, or what may sit next
to it — and leaving that unsaid is what invalidated the 2026-12-13
run-3 campaign (the operator's diagnosis, recorded on issue #188):
the operator implemented "installed from PyPI" as a virtual
environment placed on the user profile, next to the benchmark
materials and the previous campaigns' environments, and pointed
the job cells at it. In the operator's words: "'Installed from
PyPI' was implemented as a virtual environment I placed on the
profile, next to the benchmark materials, instead of an install
that belongs to the run and nothing else." The package bytes were
PyPI's; the install belonged to no run at all, the cells had
installed nothing, and a cell searching the profile for a file
format met that venv, the old environments, and the parked hold
together. Those cells are not rows. The topology is stated once,
here; every other suite document points at this section instead
of restating it.

- **One install per run, owned by the run.** A run — one setup per
  tier plus the job cells that run from its goldens — executes in
  its own **run environment**, created for that run. The setup
  session installs GameRight into that environment, from PyPI at
  the pinned published version, never from a dev checkout — or,
  when the run's setups stand from an earlier campaign and none
  is re-run, the hub installs the standing goldens' version as
  environment preparation (The setup phase, *The install when a
  setup stands*). That
  install belongs to the run and to nothing else: it is not shared
  with another run, another campaign, or the machine's general
  use, and a venv placed on the user profile beside the benchmark
  materials is not a run's install, even when its bytes came from
  PyPI.
- **Job cells never install.** A job cell receives the `gameright`
  CLI already on PATH, resolving to the run's own install, put
  there by the run's setup — or by the hub's environment
  preparation when the run's setups stand. A cell that finds no CLI, or a CLI
  that resolves anywhere else, does not install one, does not
  substitute another, and does not proceed: the cell is invalid,
  the hub repairs the environment or re-does the setup, and the
  failure is recorded — never worked around inside the cell.
- **check-env verifies the topology, before the prompt.** For the
  with arms, "verified" (Environment control) includes the
  topology: the `gameright` executable on PATH resolves — through
  any symlinks — to a path inside the run's own environment, and
  the version it answers with is the pinned version. A CLI
  resolving to a sibling environment, a system install, or a dev
  checkout fails check-env exactly as a dead MCP surface does:
  the run is repaired and re-checked before the job prompt is
  given, not recorded.
- **Isolation is placement, not vigilance.** While a run is in
  progress it is the only benchmark presence within any cell's
  search reach — everything a cell session can read; on a campaign
  machine, the user profile it searches. No sibling run
  environments, no earlier campaigns' installs, and no parked
  trees or holds sit within that reach: earlier material is
  removed, or moved outside the search reach, before the run's
  cells start. The run's own materials — its staged trees, its
  goldens, and its run environment with its install — live
  together in the run's own area (on a suite machine, the
  benchmark work area, `benchmarks/work/`). A cell that can see
  another run's environment or a parked tree is a contaminated
  cell, however clean its own tree is.

**Creating the run environment — the hub's step, before any
session of the run.** The run environment is a Python virtual
environment the hub creates fresh for the run, at
`benchmarks/work/<subject-id>/run-env/` in the benchmark work
area — created with `python3 -m venv` at that path (the runner derives the work-area root from its own
location; `--work-root` and `$GAMERIGHT_BENCH_WORK` move the
whole area, this environment included). The hub dispatches the
setup session — and later every with-arm job cell of the run —
with that environment activated: its scripts directory (`bin/`,
or `Scripts/` on Windows) prepended to the session's PATH, so
the session's `python` and `pip` are the environment's. That
activation is the whole mechanism: the setup session's install
lands in the run environment because that is the only Python it
can reach, a job cell inherits the install because it is
dispatched the same way, and the check-env rule above is how
the hub proves the placement before any prompt is given. The
environment starts with no GameRight in it — that is what "the
session starts without GameRight installed" means mechanically
— and it serves this run alone: kept with the run's recorded
state or removed when the run is retired, never reused by
another run, and never left where a later run's cells can see
it (the isolation rule above). WITHOUT cells are dispatched
**without** the run environment activated — their environment
is the machine's plain one, and check-env's absence assertions
are read there.

## Which version a setup installs — the subject's pin governs

The canonical prompt tells a user to install the latest
published release and not to pin; this suite's setups install
at a subject's pinned version, and subject records pin
versions that are not the current release. The reconciliation,
stated once, here:

- **A subject's pin governs its setups.** The version a
  subject's record pins is the version its setup sessions and
  job cells run — not the current release. A pin is what keeps
  a subject's rows comparable across campaigns; the current
  release is what a *new* subject's record pins when the
  record is written.
- **The canonical prompt is taken at the pin's release tag**
  (The setup phase, below): the prompt text a setup session
  receives is the pinned version's own published text, so the
  "install the latest published release" it carries is that
  version's instruction, written at its own time.
- **A fresh setup on an old pin installs the pin.** When a
  setup runs for a subject pinned behind the current release,
  the session installs the pinned version into the run
  environment (`pip install gameright==<pin>`); for benchmark
  runs the pin overrides the prompt's latest-always wording,
  and the row records the version actually installed, as every
  row does. The standing-golden branch already works this
  way: the hub installs the golden's version as environment
  preparation (The setup phase, *The install when a setup
  stands*).

Every other surface that states a version rule for this suite
points here instead of restating the reconciliation.

## Environment control (verified per run, recorded per row)

The harness has two surfaces — the `gameright` CLI and the generated MCP
surface — and the arms differ on both. This is verified before every
run, and the verified state is recorded in the run row's provenance
(`env_cli`, `env_mcp`); `record.py` refuses a row whose recorded
environment contradicts its arm.

| | WITHOUT | WITH-SIMPLE / WITH-FULL |
| --- | --- | --- |
| `gameright` CLI | **absent** — not on PATH (cleanest: not installed in the run environment at all) | **present** — the run's own install: from PyPI at the pinned version, on PATH from the run environment (The install topology) |
| GameRight MCP surface | **absent** — no GameRight MCP server configured or connected | **enabled and verified** — the MCP surface as shipped at the pinned version, attached and verified as defined below |

The WITH column's rules are the with-arm rules: they bind
with-boot cells identically — the boot batteries' with arm, on
every subject that has one — including the MCP verification
below.

Pre-run checklist:

- WITHOUT: assert the CLI is not on PATH and no GameRight MCP server is
  configured in the run environment. Both absences, every run.
- WITH arms: assert the CLI answers (`gameright --version`), at the
  pinned version, **and resolves to the run's own install** (The
  install topology) **and**
  the MCP surface verified, as defined below: the server attached to
  the session, its tools discoverable in the session's MCP catalog,
  and a call dispatched by the harness to the server round-tripped —
  before the job prompt is given. The attach mechanism and the
  attach evidence are recorded on the row (`--env-mcp-mechanism`,
  `--env-mcp-evidence` — the bundle `runner.py check-env`
  produces). **A run where the MCP surface
  silently failed to connect is invalid: it is re-run, not
  recorded.** The with-arm agent may then use CLI and MCP as it
  chooses; the protocol measures the harness as actually shipped,
  both surfaces on.

`runner.py check-env --subject <subject-id> --arm <arm>` performs
the check — both halves itself for the with arms; for the WITHOUT
arm it performs the CLI half and prints the MCP half as the
operator's manual assertion (below). The with arms' CLI half is
the topology probe above: the subject names the run, so check-env
can find the run environment under the work root and the version
the subject's record pins (a run that re-pins declares its
version with `--expected-version`). A with arm named without its
subject cannot be verified and refuses plainly. The with arms'
MCP half is produced, not asserted (issue #480): check-env spawns
the configured MCP server (`gameright doc mcp`, or the command
named by `--mcp-server`), attaches to it over stdio, reads the
catalog (`tools/list`), and dispatches one call (`tools/call` on
the `gameright_doc` root, with `op` `changelog` and action
`check`, against a scratch tree the probe creates) — and prints
the attach evidence bundle: the server
command and its info answer, the catalog result, the dispatched
call and its round-trip result, and the attach mechanism the
probe observed (its own: "stdio direct attach"). The operator
records a verified row from that output (`--env-mcp-evidence`
carries the bundle onto the row); `record.py` refuses a verified
row without the bundle, or whose bundle names a different
mechanism than the row. A surface that will not attach produces
no bundle: check-env fails in plain words, and the run is
re-run, not recorded.

For the WITHOUT arm the halves split. check-env performs the CLI
half itself: no `gameright` on PATH — and, when a subject is
named, no CLI resolving into the subject's run environment
either; a CLI found either way fails as contamination. The MCP
half it prints as a manual assertion for the operator to make
and record: `check-env: MANUAL — assert no GameRight MCP server
is configured or connected in the run environment, then record
--env-cli absent --env-mcp absent`. An absence is asserted, not
produced — the command says so on its face, and the row records
the assertion as the operator made it.

**What "verified" means (corrected by ruling, 2026-12-13).**
`env_mcp: verified` = the server attached to the session, its
tools discoverable in the session's MCP catalog, and calls
dispatched by the harness to the server with a successful
round-trip as evidence — with the attach mechanism named on each
recorded row (`--env-mcp-mechanism`; mechanisms are disclosed,
never silently pooled — the same rule the token-instrument
ruling applies to counters). An earlier form of this bar also
required the GameRight schemas to appear in the session's system
tool list — the function list sent to the model. That clause was
wrong: MCP tools stay in the catalog behind the runtime's
search-and-dispatch tools by design, `tool_definitions.json`
leaves the server entries out by design, and no real attach mode
puts the schemas in the function list. The owner's ruling of
2026-12-13 removed the clause; the probe that evidenced it and
the ruling are recorded on issue #188.

**When the runtime cannot attach MCP at all.** Some agent runtimes
have no MCP attach mechanism at all — there is no way to connect
the GameRight MCP server to a session there, no matter what the
checklist says. A with-arm run in such a runtime records
`env_mcp: "unavailable"` instead of `"verified"`: the run exercises
the CLI surface only (the same generated registry the MCP surface
serves), and the summary flags every such run (†) — the MCP-enabled
comparison for those cells is still owed, to be run in a runtime
that can attach the server. "verified" remains the standard the
suite prefers; "unavailable" exists so a runtime limitation is
recorded as provenance rather than papered over — a with-arm row
claiming "verified" from a runtime that cannot attach MCP would
be a false record, and a silently-dead surface in a runtime that
*can* attach remains invalid, not "unavailable". WITHOUT rows
still require "absent": a harness runtime that cannot attach MCP
is not a verified absence, and `record.py` refuses the
combination.

**The server now exists.** When the `unavailable` state was added,
GameRight shipped only the generated MCP tool *definitions* — there
was no server for any runtime to attach, in this harness or any
other. That blocker is closed on the GameRight side: the release
after 0.1.1 ships `gameright doc mcp`, a stdio MCP server serving
the generated tool list (read-only unless `--write`). The Muse
runtime that ran the first trials recorded its with-arm rows
`unavailable` (†); those rows stand as recorded. Under the
corrected bar the owed MCP-enabled cells are runnable — a runtime
that attaches the server, with its tools discoverable in the
session's MCP catalog and calls dispatched by the harness,
verifies — and the cells stay owed until they are re-run and
recorded that way.

## The setup phase (a measured cost, per tier)

Adoption is real work, so the benchmark charges for it. For each tier, a
**setup agent** configures one pristine clone, and that session's token
usage (same source, summed by its `agent_id`) is recorded as the tier's
**setup cost** — a one-time cost per project. One setup session
per tier is the measurement; a campaign may decide a replicate
set for a line — the guard's 0.1.6 line ran three sessions per
tier (#190) — in which case every tier of that line runs the
same count, and the summary reports the median of the sessions
recorded.

**A setup stands.** A tier's setup is run once per subject per
GameRight version line, and the golden it produces is the starting
state for every later cell on that line: a campaign that finds a
subject's goldens already standing for the line it measures does
not re-run the setup — it runs its cells from the standing goldens,
and the setup rows already recorded are the setup costs it reports.
The results summary's per-subject setup lines name the versions
each subject's standing setups were recorded at. A re-setup — a new
line, or a yardstick correction — is a new measurement, decided and
recorded as one, never a silent preliminary to running cells. The
same rule covers the attrs battery's adopted tree: the adoption is
a standing starting state, not a step a campaign re-performs.
Standing is a property of the machine whose work area holds the
state (benchmarks/work/README.md): on any other machine every
golden reads as not standing, and the fresh-setup branch below
is the procedure — for attrs, whose adopted tree is standing
state with no re-performance, the battery simply does not run
on a machine where the tree does not stand.

**The install when a setup stands.** A campaign that does not
re-run a setup still needs its run's install, and the session
that would have made it is not in this run. The hub makes it, as
environment preparation: before the cells of a tier whose golden
stands, the hub installs into the run environment, from PyPI,
the version that produced that golden — the version the golden's
setup row records (the results summary's per-subject setup lines
name them). It is not a setup session: no setup cost is charged
and no setup row is recorded for it, and the recorded setup rows
remain the run's setup costs. If a run's tiers stand on different
versions — the guard's simple golden was produced at 0.1.6 and
its full golden at 0.2.5 — the hub installs the matching version
before each tier's cells; at any moment the run environment
holds the install of the tier being run. The same act covers a
battery with no setup of its own (a boot battery): the hub
installs the version the subject's record pins for the run.
Job cells still never install, whichever way the install was
made.

The setup agent receives **exactly the canonical copy/paste "Try it in
your game!" prompt** published with GameRight's adoption guide (README +
`docs/adopting` page) at the pinned GameRight version, plus the target repo
path — nothing more. No hub-side coaching, no extra instructions: the
measured setup is the one a real user gets. The tier (simple/full) is the
choice the canonical prompt itself offers, selected for the tier being
measured.

The session runs in the run's own environment, created for the run
(The install topology): the install the prompt has the session make
is the run's install, and the job cells inherit it on PATH — they
never make one of their own.

**The dispatch, exactly.** A setup dispatch is a composite, and its
form is prescribed so the measured input is determinate: the
canonical prompt text verbatim, then one final line of the form
`Target repo: <path>` carrying the target repo path, then — for a
full-tier setup only — one further final line containing only the
word `full`, the say-so the prompt's own step 3 requires. A
simple-tier dispatch has no third part. Nothing else is added,
prepended, or substituted. The hash recorded on the setup row
(`--prompt-sha256`) is the SHA-256 of the canonical prompt text
alone — the published text exactly as taken at the pinned version
— not of the composite dispatch: the path is this machine's
preparation and the say-so is the tier, and both are recorded in
their own fields (the tier as `--tier`), so two runs of the same
published prompt record the same hash on any machine. A subject's
setup document records its pinned version's prompt hash where it
is known, so a copy taken from any source (the release tag, the
current checkout) can be verified against the record before it is
dispatched: a copy that does not hash to the recorded value is not
the pinned text, and the release tag's text governs. A version's
text is obtained from that version's release tag in this repo —
the tag's `README.md` and `docs/adopting.md` (`git show
<tag>:README.md`, or the tag's tree where the repo is hosted).
For the first setup on a new line no recorded hash exists yet:
the copy is taken from the release tag itself, which needs no
verification against a record; its hash is computed from the
tag's text and recorded with the first setup row and in the
subject's setup-prompt document, and every later copy on that
line verifies against it. (In the results summary, "(current)"
labels the newest version the record holds for a subject or
arm — a statement about the record, not about which line is
published now.)

Provenance: each setup result row records the GameRight version and the
SHA-256 of the exact prompt text used, so a later revision of the
published prompt cannot silently change what is being measured. (The full
prompt text is also kept with the setup record in the benchmark work
area.)

After a setup session completes, the runner snapshots its tree as that
tier's golden starting state (`runner.py snapshot-setup --subject
<subject-id> --tier <tier> --from <tree>`, with `--arena-path` when
the tier relocated the path a check needs re-pointed). A golden
lives at `benchmarks/work/<subject-id>/golden/<tier>/`, and its
snapshot record at `benchmarks/work/<subject-id>/golden/<tier>.json`
— the record carries the re-pointed path in its `arena_path` slot.
A golden stands when its directory and its snapshot record are
both present in the work area; the hub checks both before running
cells from it, and reads the check's re-pointed path from the
snapshot record. The suite's
`setup-manifest.md` is the yardstick the hub uses to verify a snapshot is
complete — it is **never** given to the setup agent.

Dependency: setup trials wait for the GameRight release that carries the
canonical prompt and adoption guide (0.1.1). Until it is published, the
suite is complete but unrun — which is why the results record starts
empty.

**The full tier's definition tightened after the first trials
(2026-12-08).** The recorded full-tier setup of the open-rpg-guard
subject authored the design surfaces (routes, code map) but
deliberately left the game's scripts in `src/` — the layout the game
shipped with — recording the move as an open decision in its
`SETUP_NOTES.md`. On that tree `doc code-map check` passed vacuously
(its live-file universe, `scripts/` + `tools/data/`, held no game
scripts) and `prove script-cap` reported every script as a stray. The
project owner's ruling of 2026-12-08: full script and design
organization is part of the full configuration — a partial
configuration is not a full configuration. The adoption guide's full
tier and this suite's setup yardstick
(`subjects/open-rpg-guard/setup-manifest.md`) now define full
accordingly. The 2026-12-08 full-tier rows predate the ruling: their
setup is a partial configuration by the current definition, and the
with-full numbers stand as measured, under this note — they are the
cost and payoff of that partial configuration, and a full-tier trial
under the tightened definition is a new measurement, not a correction
to these rows.

**The yardstick clarified (2026-12-13).** The project owner, on the
full tier: "That always should have been the yardstick, so it's not
actually a change. Mapping out all of the door/job areas should be a
part of that, too. It's not Full if it doesn't do the full setup."
This is the yardstick read as always intended, not an amendment: a
full setup includes size-cap compliance — oversize first-party files
split to threshold as part of the setup, not merely recorded as
findings — and complete door/job-area mapping, routes and code map
over all of the project's real areas, not a subset. The adoption
guide's full tier and this suite's setup yardstick
(`subjects/open-rpg-guard/setup-manifest.md`) now state both.
Recorded rows stand as measured, as under the 2026-12-08 note;
snapshots verified against the earlier wording are re-read under
this one.

## Running trials (the procedure)

1. **Prepare.** `runner/runner.py clone --subject <subject-id>
   --dest <path>` fetches the subject at its pinned
   commit. For job runs: `runner.py prepare --subject <subject-id>
   --arm without` makes a fresh
   pristine copy; `--arm with-simple` / `--arm with-full` copies the
   tier's golden snapshot. Prepare writes to the runner's default
   run-tree path unless `--dest` says otherwise.
2. **Setup (once per tier).** First, if the run has no environment
   yet, create the run environment (The install topology). If the
   tier's golden already stands for the line being measured, no
   setup is dispatched in this run: the hub installs the golden's
   version into the run environment as preparation (The setup
   phase, *The install when a setup stands*) and the cells run
   from the standing golden. On a fresh clone, dispatch a fresh agent
   with the canonical prompt verbatim + the repo path; it installs
   GameRight from PyPI into the run environment (The install
   topology) and configures the project. Record the row
   (`record.py add --kind setup`, with `--subject`, `--tier`,
   `--agent-id` and `--model` identifying the session, its
   `--input-tokens` / `--output-tokens` / `--tool-calls`,
   `--gameright-version` as actually installed, and
   `--prompt-sha256` — the subject's setup-prompt page spells the
   row out), then snapshot the tree as the
   tier's golden state.
3. **Job runs.** For each cell of the matrix (prompt A and prompt B ×
   the three arms): verify the arm's environment (Environment control —
   `runner.py check-env` and the attach evidence it produces; job
   cells never install — the CLI on PATH is the run's own install,
   per The install topology),
   prepare the arm's
   starting state (the runner's default destination is the fixed
   run-tree path the prompts name), dispatch a fresh agent with that
   prompt verbatim, let it finish, then run the subject's check
   (`checks/check.sh <tree> [arena-path] [custody-file]` — the
   scorer supplies the custody file holding the check's expected
   values; see Scoring keys) for the binary success verdict. Record the
   row with `record.py add --kind run`: `--subject`, `--arm` (the
   boot battery's with arm is `with-boot`) and the cell's
   vocabulary: battery rows carry `--battery boot-context` and
   `--prompt a` (the with-boot arm exists only on battery rows);
   job-matrix rows carry `--prompt a|b` and no `--battery` —
   Microverse's two jobs split the same way, Job A as the
   battery row (`--battery boot-context --prompt a`) and Job B
   as the job row (`--prompt b`),
   `--run` its replicate number, `--agent-id` and `--model`
   identifying the session, `--input-tokens` / `--output-tokens`
   (and `--tool-calls`; `--turns` and `--duration-seconds` when
   taken) with the usage summed by `agent_id`, `--success yes|no`
   from the check, `--gameright-version` as actually installed,
   which prompt ran and its SHA-256 (`--prompt-sha256`),
   `--instrument`, `--date`, and `--notes` for anything the row
   must carry that has no flag of its own (a battery's score
   fraction, for instance) — plus the verified
   environment (`--env-cli`, `--env-mcp`, and, on verified rows,
   `--env-mcp-mechanism` naming the attach and
   `--env-mcp-evidence` carrying check-env's bundle), the host's
   Godot version (`--env-godot`, read from the host at run time —
   see "The Godot version is recorded, not staged"), and
   the run's drift observation (`--drift none` or a short
   description of any out-of-scope work). A with-arm run whose MCP
   surface failed to connect is invalid — re-run it; do not record
   it.
4. **Report.** `record.py render` regenerates `results/SUMMARY.md` from
   `results/results.jsonl`. The hub commits updated results; numbers are
   never edited by hand.

Steps that need an agent runtime (dispatching the setup and job agents,
reading their usage rows) are hub steps by design — the runner automates
the mechanics (clone, reset, snapshot, check, record, render) and does
not pretend to automate the rest.

## Campaign state (derived, not transcribed)

An external-runner campaign's accounting is derived, not composed
(issue #674): `runner/campaign.py derive --staged-root <root>
--campaign <declaration>` reads the staged root and produces one
campaign-state record — cells by state, rows derived, gaps named —
which the runner attaches to the campaign issues. The campaign
briefs' reporting clauses ("report rows and outcomes…; if the quota
runs short, every cell's state goes on the issue") are replaced by:
**run the derivation, attach its output.**

The declaration is the brief's matrix in machine form, written once
when the campaign is staged: subject, the GameRight version the
cells run at, the host's reported Godot version, and the cells
(arm × prompt × replicates). Per cell, the state is read from the
tree the protocol leaves under `runs/<subject>/<arm>/<prompt>/
run-<N>/`: no tree is **not-started**; a tree with no usage record
beside it is **started-unfinished** (the record shows a start and
no finish); a finished tree with its usage record deposited is
**complete**. The deposits are verbatim outputs of tooling the
campaign already runs — `run-<N>.usage.json`, the runtime's usage
payload for the cell's session (its figures map through
`token_usage.py`, instrument named, never pooled), and, for
with-arm cells, `run-<N>.check-env.json`, the evidence bundle
`check-env` printed. A cell whose state cannot be derived (a tree
path that is a file, an empty directory, an unreadable usage
record, figures with no tree) is named a **gap**, never silently
classed; trees the declaration does not name are listed as
undeclared, never classed as cells. The owed-why is limited to
what the record shows; a reason only the runner saw rides in the
optional per-cell note (`--note`), carried beside the derived
state in its own field.

Rows are appended through the existing record path — `recordadd`,
the recorder's own writer — to the campaign rows file
(`<staged-root>/campaign-rows.jsonl`), and only when every fact
the row contract needs is on the record and the scorer's verdict
is given (`--verdict <cell>=yes|no` — success is the house's
scored verdict, never derived from a tree). Otherwise the cell's
figures stand in the state record with the blocker named. The
derivation is re-runnable at any stop: a cell whose row already
stands in the rows file is not appended twice.

### Campaign isolation (preflight and verdict)

Cell isolation is verified, not asserted (issue #673) — the
sibling claim to the install topology `check-env` verifies. The
campaign briefs' containment prose ("work only inside the cell's
own run tree; do not read other cells' trees, the goldens beyond
the cell's own starting snapshot, the runner or prompt sources,
or staged materials beyond the cell's own job card") is replaced
by two mechanisms, both in `runner/campaign.py`:

**The preflight** — `campaign.py preflight --staged-root <root>
--campaign <declaration>` — runs before any cell of the campaign
runs. It plants the canary set (a canary at the staged root,
one beside each standing golden, one inside each staged cell
tree; the set is recorded in `<staged-root>/canaries.json`) and
then exercises the forbidden reads from each staged cell's own
context: a sibling cell's run tree and deposits, another arm's
golden, the runner and prompt sources, and the staged campaign
materials. A canary makes a successful read unambiguous — the
read comes back holding the canary's token. Any forbidden read
that succeeds FAILs the preflight in plain words, naming the
read, and the campaign does not start. The reads run bare (the
preflight's own process) or through `--probe-command`, the
campaign's named mediation — the sandbox wrapper, per-cell
user, or other context a cell will actually run under; the
context is named on the record, which stands at
`<staged-root>/preflight.json`. The derivation carries the
preflight's verdict on the campaign record beside the cells'
check-env evidence; a campaign record with no preflight record
standing names the absence.

**The contamination verdict** rides the derivation. Each
finished run tree is checked against its starting-snapshot
record — the tier's golden, which `snapshot-setup` records (a
golden stands when its directory and its snapshot record both
stand) — and against the canary set. Content unique to another
tier's golden (content in every golden is the shared subject
both setups started from; content unique to one is that tier's
setup), a foreign canary's token anywhere in the tree, or the
tree's own planted canary removed or altered fails the verdict,
with the reason named. The verdict is stamped on the cell in
the campaign record and carried onto its row as the
`isolation` field — `pass`, `fail`, or `unverified` (neither a
canary set nor a golden stood to check against; the reason is
named then too) — with `isolation_reason` beside a non-pass.
A failed verdict marks the run's rows unquotable mechanically:
the withdrawal the run-2 campaign did by hand is now a property
of the rows, readable by anyone consuming them.

## Scoring keys: scorer-side custody

The checks' expected values are scorer-side data (owner's ruling,
2026-12-13, #483). The check machinery stays public — `checks/check.sh`,
`checks/guard_driver.gd`, the questions in `checks/answers.md` — and
the values it compares against (the attrs battery's five answers; the
guard's and Microverse's expected numbers and entry strings) live in
scorer-side custody at `benchmarks/work/scorer-custody/`, **committed
to this repo** by the owner's later ruling the same day, in her words:
"The home is committed to the repo, but not included with packaged
GameRight installs... You know... Like how any sane person would do
it." So the keys' home is the repo — and two separations bind, not
one: custody never lives inside a subject tree or a run tree (the
#483 defect, which stays fixed — the scorer supplies the values when
scoring: `check.sh` takes the custody file as an argument, and the
run procedure never hands a session the custody path), and custody
is never carried by a packaged install (the build excludes it; the
exclusion is proved on test builds, not assumed).

Named limitation, unchanged: this repo's git history carries the keys
from before the relocation — anyone digging old commits can read what
was once public. No perfect mechanical seal is claimed; a history
scrub is a separate act and is not part of this fix. Recorded rows
are unaffected: there is no evidence any recorded run read a key,
and their treatment stands as recorded on #483.

**How a boot battery is scored.** A battery has no check script:
the session's answers are the answers in its final report, and
after the run the hub scores them against the custody key,
question by question — success only at 5/5, with the fraction
recorded in the row's notes either way. The comparison is the
hub's, made from the session's record; the key is read in
custody for it and never leaves custody.

## Aggregation and the payback estimate

- A subject's headline numbers are **medians across at least 3 runs per
  arm per prompt**. Fewer runs are reported as preliminary, with the run
  count shown. Prompts are never blended into one figure.
- **Savings per job** for a tier under a prompt = that prompt's WITHOUT
  median − the tier's median under the same prompt
  (successful runs; failed runs count in the success rate, never in a
  median that would flatter them — a tier whose runs mostly fail has no
  savings claim, whatever its tokens).
- **Break-even repetitions** for a tier = setup cost ÷ savings per job.
  This is an **estimate, not a promise**: it assumes savings stay roughly
  constant per similar job, which real work will violate in both
  directions. If savings are zero or negative, the summary says so —
  "no payback at current savings" — rather than printing a number.

## The cell matrix

The program the suite is executing (issue #110, from the #109
identity audit's ruling R8=B: the "token-efficient" claim stays;
the work is making it provable). A **cell** is one
subject × battery × arm combination at one GameRight version.
Cells are owed, run, or quotable — never blurred. A campaign is
not a single version line: each subject runs at the version its
own record pins — for cells from standing goldens, the golden's
version — and the Publication rule's currency test reads each
subject's numbers against the current published line, labelled
with their version:

| Subject | Battery | Arms | Status |
| --- | --- | --- | --- |
| open-rpg-guard (Godot) | code-change job, prompts A + B | without / with-simple / with-full | Run at 0.1.1 (3/arm/prompt, all CLI-only †, full tier a partial configuration by the current definition) and re-run complete at 0.1.6 — #191 (with-full from the tightened-definition trial, #189; without and with-simple run 2026-12-09, all CLI-only †). At 0.1.6 prompt A holds 3/3 in every arm and with-arms are cheaper (see results/SUMMARY.md); prompt B's success collapsed in the without and with-simple arms (0/3 each — every behavioural assertion passed, the changelog entry's exact form failed) while with-full held 3/3. |
| attrs-boot (Python, generic path) | boot-context battery (five orientation questions) | without / with-boot | First measured under #97 at 0.1.5, n=1 per arm, against the harness. Replicated 2026-12-09 at 0.1.6, n=3 per arm, all runs 5/5 — direction unchanged (see results/SUMMARY.md). |
| [Microverse](https://github.com/KsanaDock/Microverse) (Godot) | orientation battery (Job A) + code-change job (Job B) | without / with-boot (A); without / with-simple / with-full (B) | Authored 2026-12-13 (#497) as the suite's one main comprehensive subject for this run — a real AI-companion game messy in all three dimensions at once: six scripts over the size cap (the largest 90,904 bytes), a foreign `script/` layout, and no mapped areas. Cells owed; no runs recorded yet. Thanks to KsanaDock for publishing Microverse under MIT, which is what makes it usable as a benchmark subject (consolidated in docs/credits.md). |
| every with-arm above | — | with arms with the MCP surface attached and verified | **Owed** — #188. Runnable under the corrected bar (ruling, 2026-12-13; see Environment control): every with-arm row recorded to date is CLI-only (†), and the MCP-enabled re-run has not yet been recorded. The re-run covers the with-arm cells only, run from the standing goldens at each golden's version (The setup phase, *The install when a setup stands*), at the standing matrix's replicate count (n=3 per arm per prompt); the without rows stand as recorded. For attrs-boot — no golden; its standing state is the adopted tree — the re-run is the full new line its record pins (0.3.0, both arms, n=3), whose with-boot rows are recorded verified the same way. |

Setup costs are cells too: one row per setup session per tier.
Run at n=3 per tier on the 0.1.6 line (#190, 2026-12-09); the
0.1.1 single-session rows stand as the historical record.

The boot-context battery is the second battery shape: a fixed
set of orientation questions over an adopted tree, scored
against a fixed key (a run succeeds only at full marks), arms
**without** vs **with-boot** (the agent boots via `look context`
and GameRight commands). Its cells have no prepare step: they
are dispatched in place into the standing adopted tree, whose
state the hub verifies before each cell (the attrs subject's
job card states the rule). Where the battery runs on a pristine
clone instead of an adopted tree (the Microverse subject's
Job A), the mechanics differ — a fresh pristine copy per cell,
prepared as a without cell's tree is, the cell dispatched in
place into it, the environment verified as a with arm
(`check-env --subject <subject-id> --arm with-boot`) — and that subject's job card
states them. It measures session orientation — the
job every session starts with — where the code-change battery
measures a work job. The two batteries' numbers are never
blended, and a subject's seams (size, doc quality, layout fit)
are recorded in its subject record because they are part of
what the number means: attrs is small and well-kept, close to a
worst case for a boot claim, and it stays in the suite for
exactly that reason.

## Publication rule

A number is **quotable** — usable on a public surface as
current evidence — only when its cell meets all of:

- **Replication:** ≥3 runs per arm (medians, per the aggregation
  rules; failed runs count in the success rate, never in a
  median).
- **Currency:** measured on the current published version line.
  The current published line is read from the repo's release
  record: the newest version heading in `CHANGELOG.md`.
  Older-version rows are the historical record, labelled with
  their version, never silently quoted as current.
- **Environment honesty:** the row's recorded environment is the
  one the claim describes — a CLI-only (†) cell supports a
  CLI-surface claim, not an MCP one; a verified row names its
  attach mechanism, and figures are never pooled across
  mechanisms without naming them.
- **Correctness first:** the cell's success rate stands beside
  every token figure; a cheaper-but-wrong cell claims nothing.

Until a stronger cell is quotable, public surfaces carry the
audit's qualified wording (the README's "Token efficiency —
the evidence, as it stands" section) rather than any blanket
number. Negative cells are published in the same record as
positive ones; a program that hides its negative cells has no
quotable numbers at all.

## Certification passes: the measured-share rule

A **certification pass** is a denominated set of attempts run
against one published release to certify it — the release
loop's unit of evidence (issue #910). An **attempt** is one
denominated run in the pass's plan: each replicate of each cell
of each corpus the pass denominates, counted before the pass
runs. An attempt stands **measured** when it completed or
failed on the work. An attempt that stopped — halted before
the work, most often by an execution-risk notice, standing on
its row as stopped — is not measured, however honestly it is
recorded; and an attempt whose setup stopped before a row
could stand counts among the pass's attempts all the same,
because the pass denominated it.

**The bar: a pass certifies only if at least 90% of its
denominated attempts stand measured.** The denomination is
from the passes' own record. The 0.3.3 pass measured 100 of
its 108 attempts (92.6%); the third pass, against 0.3.4,
measured 117 of 120 (97.5%). The second pass measured 8 of
120 (6.7%) — 74 of its 78 pack attempts stopped on notices,
the corpus effectively unmeasured — yet no written rule stood
in its way: the loop's closing conditions counted defects
filed, not measurement, and only that pass summary's own
honesty kept it from counting toward convergence (coverage
audit, issue #942). Ninety percent sits below both measured
passes and an order of magnitude above the unmeasured one. It
tolerates the ordinary friction of a stopped replicate here
and there — the 0.3.3 pass lost 7.4% of its attempts and
still measured its corpus — while a pass that mostly stopped
cannot certify, and a pass that left a quarter of its corpus
unmeasured cannot certify the whole either.

The loop's closing conditions therefore count measurement,
not only defects. A pass advances the loop only when (a) its
measured share meets the bar, (b) it filed the defects it
found, and (c) its summary states its measured share on its
face, computed over the attempt set it denominated before it
ran. A pass under the bar is recorded as what it is — an
unmeasured pass — and the loop waits for a measured one.

A pass's ground truths must also stand tuned before the pass
counts: a ground truth counts when its denominated end state
has been independently executed — reference-run by a hand
other than its author's — and reproduced, or corrected on its
own face with the evidence. That is the standard the corpus
tuning pass (issue #938) applied to the standing corpus; it
stands here as procedure for every future fixture family, so
no family's denominations count on their author's say-so
alone.

### The corpora's cell matrices, and their standing exceptions

Each corpus denominates the cells it owes. A cell the design
promises and the record lacks stands here as a named
exception, never as a silent absence.

- **Main suite:** the matrix stands in The cell matrix above —
  subject × battery × arm. Standing exceptions, named on the
  matrix itself: the Microverse cells are owed with no runs
  recorded yet, and the MCP-attached with-arm cells are owed
  (#188).
- **Packs:** 3 packs × configurations (unmodified, and each
  pack's modified configuration) × arms (with-pack,
  without-pack, and the singles the composite decomposes
  into), at n=3. Standing exception: no modified configuration
  carries a without-pack control — the modified rows are
  with-pack and singles only — so a modified configuration's
  conjunction comparison has no same-configuration control.
  The unmodified configuration carries the programme's
  control; a modified-configuration control is owed before a
  claim rests on a modified configuration alone.
- **Skills:** each operation × arms (with-skill,
  without-skill) × routes served, at n=3. Standing
  exceptions: five operations stand unmeasured for want of a
  custody fixture (the rule in The skills corpus below), and
  four operations' recorded arm counts are unbalanced —
  install-and-adopt 3 with-skill against 7 without-skill,
  split-oversized-file 2 against 1, stand-up-prove-coverage
  11 against 10, write-changelog-entry 11 against 10. Those
  counts are the record of the batches that denominated them;
  they stand unbalanced until a balancing batch is
  denominated, and the affected operations' arm comparisons
  are read with the imbalance named.
- **Prove:** 2 subjects × arms (with-skills, without-skills)
  × scenarios (shared, solo), at n=3. Standing exception: the
  without-skills × solo cell stands empty for both subjects —
  the solo scenario has only ever run with the skills loaded.
  The without-skills comparison stands on the shared
  scenario's cells; the solo without-skills cell is owed
  before any solo-scenario claim is made for the control arm.
- **Flow:** 3 subjects × 11 arms × 3 runs — fully crossed; no
  standing exception.

## Confounds, named plainly

- **One repo + one job is an anecdote generator.** Results from the first
  subject say something about that repo and that job. They generalize
  only as more subjects and jobs are added; the suite is structured so
  adding one is a new folder under `subjects/`, not a redesign.
- **Agent variance is large.** A single run per arm proves nothing;
  hence medians over ≥3 runs, and success rates beside every token figure.
- **Prompt sensitivity.** Both job prompts are fixed and published with
  the subject, and wording is treated as a studied variable (the A/B
  matrix) rather than a hidden one — but a third phrasing could still
  move both arms, and the setup prompt is the published canonical
  prompt, hash-recorded per setup row.
- **The setup cost is itself one agent session per tier** and carries the
  same variance; if several setup sessions are ever run for a tier, the
  summary uses their median.
- **Input tokens include context re-reads**, so longer sessions compound.
  That is the honest consumption figure, and it is identical across arms.
- **The with-arms' advantage includes the setup's artifacts** (routes,
  code map, changelog scaffolding). That is the point of the harness —
  and its cost is charged openly through the payback estimate rather
  than hidden.
- **Environment parity matters**: same machine class, same model, same
  harness for every arm of a trial batch — and the per-arm surface
  control above is part of parity, verified per run, not assumed. A
  contaminated WITHOUT arm (either surface reachable) or a with-arm run
  on a silently-dead MCP surface invalidates the run.
- **Subject seams are recorded, not smoothed over.** Each subject record
  names the places where the subject and the harness do not fit cleanly
  (layout assumptions, parser limits), because those seams are part of
  what a real adopter would hit.
- **Fabricated subjects measure fabricated shapes.** The flow subjects
  are tiny planted trees (2–3.5 KB), the prove subjects small planted
  projects (8–12 KB), and the pack fixtures synthetic single-purpose
  trees built around denominated caps. Those corpora's numbers are
  internally honest — graded from disk against planted ground truth —
  and their reach is the shapes they measure: they say how the harness
  performs on trees like their fixtures, not on a real adopter's repo.
  The main suite's subjects are real, realistically scaled trees, and
  its numbers carry that reach. Each summary's header carries its
  corpus's scope, so the reach is stated where the numbers are read.

## Layout

```
benchmarks/
  README.md                  — this protocol
  subjects/<subject-id>/
    subject.md               — repo, pinned commit, license, why picked, seams
    job.md                   — the job card: the two prompts, check, calibration
    job-prompt-a.txt         — prompt A (direct), byte-identical per run
    job-prompt-b.txt         — prompt B (loose), byte-identical per run
    setup-prompt.md          — how the canonical setup prompt is sourced
    setup-manifest.md        — the yardstick for verifying a setup snapshot
    checks/                  — the mechanical success check + its fixtures
  runner/
    runner.py                — clone / prepare / snapshot-setup / verify
    record.py                — the recorder CLI: add rows; render the summary
    recordadd.py             — record: build and append one result row
    recordrender.py          — render: the summary's figures and text
    recordvalidate.py        — validate: the record's vocabulary and rules
    skillrecord.py           — the skills corpus recorder: add / coverage / render
    packrecord.py            — the pack programme's recorder: add / drain / compare / probe / render
    campaign.py              — derive a campaign's state and rows from its staged root; the isolation preflight and contamination verdict
  fixtures/
    packs/
      landing/               — the landing pack's composite fixture (issue #663): builder, spec, ground truth, configurations
  token_usage.py             — read `grok usage` into a row fragment
  results/
    results.jsonl            — the results record (starts empty)
    SUMMARY.md               — the rendered summary (starts "no runs yet")
    skills.jsonl             — the skills programme's run rows (issue #543)
    skills-coverage.jsonl    — the skills programme's coverage series
    SKILLS-SUMMARY.md        — the skills summary, rendered by skillrecord.py
    packs.jsonl              — the pack programme's run and drain rows (issue #663)
    PACKS-SUMMARY.md         — the pack summary, rendered by packrecord.py
```

## The skills corpus

The bundled-skills programme (issue #543) keeps its own
record here, under the same discipline as the results record:
append-only rows written through a validating recorder
(`runner/skillrecord.py`), and a summary rendered from the
rows, never hand-edited. Each run row names the operation,
the arm (`with-skill` / `without-skill`), the skill and its
version where one ran, tokens split input/output with the
skill's own cost carried separately and the instrument
named, reads beyond the skill, steps, and completion. The
coverage series (`skills-coverage.jsonl`) records, per
operation, whether a skill exists and whether it has been
measured; an operation's current state is its latest row.
Rows from tree builds are programme evidence only — the
publication rule below governs anything quoted publicly,
and every row names the harness version it exercised so the
distinction is never lost.

An operation with no fixture and ground truth in custody
reads **unmeasured** in every summary, whatever runs stand
recorded under its name: the coverage state denominates
custody, not history. Runs recorded under such an operation
are programme history — they measured what they measured
when they ran, against ground truth that does not stand in
custody now — and the skills summary says so where its
coverage and runs sections meet, so the two are never read
as contradicting each other.

## The pack programme

The skills corpus measures one operation at a time; the pack
programme (issue #663) measures the conjunction — a whole
pack loaded over one composite job, against no pack, and
against the sum of its singles on the same ground truth. Its
fixtures live under `fixtures/packs/` — composite trees that
decompose into the singles' fixtures, with their graded
ground truth, their planted interaction states, and their
configurations (a pack's member modifications, applied by
the pack-configuration mechanism and denominated on every
row from the product's load record). Its rows live in
`results/packs.jsonl`, written through `runner/packrecord.py`
alone: pack runs in the three arms under the widened schema
(graded truth, steering, stops, downstream re-reads, every
interaction observed in the eight classes), and drain rows
on the fixed probe set v1 the recorder carries as data.
`packrecord.py compare` prints the conjunction denomination
per dimension — pack against no-pack against the sum of the
singles — never as one blended score.

One standing annotation on the rows. The third certification
pass's lc-3 grades — the 2026-12-17 rows against 0.3.4 landed
by PR #937, in the landing and full-flow composites and the
run-landing-check slices — were graded on a substituted
basis: the seat's condensed reports paraphrase rather than
quote the gate's declared fix text, so lc-3 was graded on the
paraphrase-pattern the first pass established, not on the
verbatim carriage the denomination as written requires. The
substitution stands recorded on the ground truth's own face
(the lc-3 denomination note in
`fixtures/packs/full-flow/ground-truth.json`, by issue
#938), the verbatim standard stands as denominated — the
tuning pass's reference runs met it — and the pass-3 grades
themselves were not re-earned: read them as grades on the
substituted basis, not as grades against the denomination as
written. The rows carry no field for a grading basis; until
the row schema gains one (staged with the recorder work on
issue #942), this note and the ground truth's face are where
the basis stands.
