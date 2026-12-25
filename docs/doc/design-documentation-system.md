## The design-documentation system

The doc group is one surface of a system, and it is worth
seeing whole, because the pieces are designed to keep each
other true. A project that adopts GameRight keeps its design
knowledge in files an agent session can boot from — not in
chat history — and the tools exist to keep those files, the
code, and the release record in sync:

- **`design/`** holds the living documents: `routes.yaml`
  (the doors between design docs — and the routes buckets:
  `conflicts_with`, `boot_max` and `fetch_ban`, plus the
  `boot_budgets` byte budgets, all enforced by
  `gameright prove load-graph` when a tree declares them;
  see docs/prove.md), the design Markdown
  itself, `code-map.md` (one row per system, naming its live
  files), `tunables*.md` (the numbers layer), `tasks/`
  (one file per open task), and `roadmap.yaml` (the plan:
  milestones and the pieces of work under them). `gameright look context`
  assembles a bounded packet from exactly these surfaces, so
  a fresh session starts from the project's own docs instead
  of re-deriving them.
- **`protocol/`** holds how agents work in and around the
  repo: operating procedures, machine protocols, checklists,
  and standing working rules — the changelog mechanics, the
  worker discipline, the diagnosis playbooks. It is one
  folder of the split described below.
- **`state/`** holds where the project stands now and how
  that differs from the design of record, plus benchmark
  results and the recorded size baselines
  (`state/baseline-records/`). A state page describes the
  present; it is not a history of changes.
- **`changelog/unreleased/`** holds one entry per change,
  each declaring its bump and whether it ships; the version
  is derived, never hand-written, and a release assembles the
  entries into the record. The machinery is core's
  `gameright doc changelog`; the scheme is specified in
  [changelog/README.md](../../changelog/README.md).
- **`_logs/`** holds the run evidence: one stamped summary
  per run, read back in brief by `gameright look summary`
  and kept under a size budget by `doc prune` below.

### The folders: design/, protocol/ and state/

**Version floor: the `protocol/` half of this system is
carried in GameRight 0.1.6 and later.** Adopters pinning an
older release (0.1.5 and earlier) get the `design/` half
only — those releases' docs contain no `protocol/`
prescription.

The system's core rule is a split. Three folders, strictly
separated, one kind of document each:

- **`design/`** holds the settled record — what the project
  is, how its parts are shaped, and why.
- **`protocol/`** holds agent procedures, step by step —
  operating procedures, machine protocols, working
  discipline.
- **`state/`** holds where the project stands now and where
  that differs from the design of record, plus benchmark
  results. It is not a history.

The human-readable manuals stay in **`docs/`**.

The folders are configurable. A tree declares them in the
`documentation:` block of its routes file: `container` is the
folder holding design, protocol and state, and each folder
can be renamed. The default container is `documentation/`,
which is where `gameright setup starter` lays a new tree's
folders down. A tree that declares nothing is detected: a
`documentation/` folder holding any of the three uses the
default container, and a top-level `design/` or `protocol/`
keeps the older top-level layout working unchanged. This
repo declares an empty container, so its folders stand at
the root. The paths in these manuals are written in that
top-level form.

The kinds never mix in one file: a design doc describes the
project; a protocol doc describes how agents work. Every
filing question is answered by that one test — *does this
doc describe the project, or how work on it is done?* A doc
that does both is two docs waiting to be split (see
"Moving, splitting, amending" below). The split is proven
in two projects: the WhatDwellsBelow game repo, where the
system originated — its changelog mechanics live at
`protocol/changelog-mechanics.md`, the document this repo's
own [changelog/README.md](../../changelog/README.md) cites —
and DepthDriver, the first standalone adopter, whose setup
record this prescription is drawn from.

Each folder has a `README.md` index — the front door a
fresh session reads after the root file. The repo-root
`AGENTS.md` stays slim: it carries the working rules in
seed form and points at the folder indexes in one short
section — three sentences naming the folders, what each
holds, and the never-mix rule; nothing else about the
folders goes in the root file. Detail grows in the folders,
by decisions, not by drift.

`design/routes.yaml` routes the design docs; protocol docs
are reached through the protocol index, not through routes.
The indexes themselves are checked: `prove load-graph`
holds each folder index against the filesystem — every
row's Doc cell resolves to a real file, and every
non-exempt doc in the folder (the changelog, refs and tasks
buckets are exempt, as they are for routes) carries a row,
with a doc rowed twice in one table failing as a duplicate.
Stated plainly, because the prescription should not claim
more tooling than exists: beyond that agreement, the
checkers and packets today cover `design/` — `prove
load-graph` walks the design docs, and `look context`
assembles its packets from the design surfaces — so a
`protocol/` folder's contents are held true by its index
and its readers, not yet by a check. That is the
tools' current reach, named here so nobody mistakes it for
the rule: protocol docs are first-class project knowledge
either way.
