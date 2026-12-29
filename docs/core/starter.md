## `gameright setup starter`: the design/protocol/state system, laid down

[doc.md](../doc.md)'s design-documentation system — the folders,
the indexes, the routes, the status discipline — as a lay-down
instead of a hand-authoring exercise (issue #139). One run writes
the starting set into a target tree. The set is an example, not
a standard: a demonstrated setup an adopter takes, adapts, or
departs from — what governs a tree is the tree's own declaration
in `design/routes.yaml` and the schema the tools read, never the
example. What the run writes: the slim `AGENTS.md` router
section (merged into an existing root file between markers, never
blindly replaced), the design index and the first design docs
(overview, constraints, one topic door), the `design/routes.yaml`
skeleton in the demo's role taxonomy, the code map and tunables
starter surfaces, the refs and benchmarks conventions, and the
core protocol docs (working law, work cycle, handoff, prove,
tools, doc library, release) — plus whichever of the opt-in
modules (`--module`: graph, sessions, phases, worker, language,
refactor, tools-code-map, tool-catalogues, machine, media,
coverage, freeze, archives, automation, skills) the project
names. None is forced; an unselected module leaves no file, route
or index row behind. The `language` entry is the exception in
shape: it is selected per language by `--language <name>` —
one law doc (`protocol/language-<name>.md`) per name, the
flag repeatable — not by naming it to `--module`. Two further files stand apart from the
managed set as **create-once**: `changelog/README.md` — the
changelog scheme's local record (the entry scheme and the
version anchor, 0.1.0 for a new line) — and `SETUP_NOTES.md`,
the setup's record of itself, its configured section pre-filled
from the run's own facts — with one named exception: the
finishing checks' verdicts stand in it as a fill-in line for
the session that ran the starter to copy from the run's
output, and their durable form is the machine-kept proof
record `setup proof --record` writes into the same file.
Both exist to be edited by the
adopter, so the starter writes each only when absent and never
replaces it afterwards.

The core also carries the operating layer the demo's BOT.md
chartered and the harness audit found missing (issue #274):
`protocol/maintenance.md`, the Maintenance constitution — the
chartered cutter role (builders never measure; the
Maintenance never builds), its job table stated as goal
statements with the serving tools named under each job, in
prose and as a machine-readable data block in the
routes/prove-rules subset shape for the job loop that
routes by it, the caps doctrine, the hard stops, and the
per-job report format — and `design/prove_rules.yaml`, the
prove umbrella's default selection declared in full as the
tree's own data (issue #277). Both are ordinary authored
files under the starter's discipline: an adopter's edit is
a plain-words refusal on re-run, never a silent rewrite.

Generated surfaces are never static starter text: the roadmap is
created by `doc roadmap init` and rendered by its `render`, the
task surface (and the starter's one honest task, *start-here*) by
`doc task new`, and the CI wiring by `setup ci` itself — so
the laid-down tree's checks run in CI
from day one. The run finishes by running the prescribed checks
over its own output; a starter whose tree fails them has failed.
The discipline is the house's: differing existing files are a
plain-words refusal, never a silent overwrite (`--force`
replaces deliberately — and never reaches the create-once
files), and a tree that already carries a design/protocol corpus
is refused toward `--classify` — the classification worksheet,
which writes nothing and precedes any move.
[adopting.md](../adopting.md)'s step 4 walks the lay-down.

```
gameright setup starter                       # the starting set — the example
gameright setup starter --module graph --module worker --language python
gameright setup starter --classify            # worksheet only, writes nothing
```
