## Step 4 (simple): the design-doc surfaces, à la carte

Four surfaces live under `design/`. Each is adopted on its
own, in any order; each is a file you author by hand, and each
starts paying rent as soon as it exists. A repo that adopts
none of them loses nothing from steps 1–3.

**Or lay the whole system down at once.** The surfaces below
plus the `protocol/` and `state/` folders are one prescribed system
([doc.md](../doc/design-documentation-system.md#the-design-documentation-system)), and
`gameright setup starter` lays that system down in one run —
the route to take when you want the system, not the surfaces.
The `protocol/` half of the system — and the starter itself —
is carried in GameRight 0.1.6 and later; an older pin
(0.1.5 and earlier) has the `design/` surfaces only:

```
gameright setup starter --root .
```

The starting set it writes — an example setup, not a
standard: the slim `AGENTS.md` router
section (actor paths, the boot set, the need-to-file table —
merged into an existing root file between markers, never
blindly replaced); the design index (`design/README.md`, the
human When → File topic index, explicitly not a boot file);
`design/overview.md` and `design/constraints.md` (the owner's
questions, as prompts — the starter invents no project
content); the `design/routes.yaml` skeleton (boot / requires /
indexes / doors / gates / recipes / worker jobs / skills /
human / exemptions / conflicts / boot maxima / fetch bans —
its doors state their jobs in the carried form, filled where
a door's doc divides into parts and stated empty with their
reason where it does not, and the standing jobs stand in its
worker jobs section when the run lays their charter down;
the three buckets ship empty, and `prove load-graph` enforces
each one, plus the `boot_budgets` byte budgets, as soon as a
tree declares it);
one first-topic door (`design/first-topic.md`, renamed by the
`--topic` flag); the code map and tunables starter surfaces;
the refs and benchmarks conventions; and the core protocol
docs — `protocol/README.md` (the index), agent-protocol,
work-cycle, handoff, prove, tools, doc-library, release.
Two files are the operating layer: `protocol/maintenance.md`,
the Maintenance constitution — laid down when the run
declares the cloud route, whose maintenance charter it is —
the chartered cutter role (builders never measure), its job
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
from the run's own facts — with one named exception: the
finishing checks' verdicts stand as a fill-in line for the
session that ran the starter to copy from the run's output,
and their durable form is the machine-kept proof record
`setup proof --record` writes. Each is written only when absent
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
itself — so the load-graph and task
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
