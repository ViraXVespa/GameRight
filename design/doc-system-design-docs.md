# The design-document system

Status: current plan  
Read when: the design database's own form — facades and siblings, scaffolding, tasks, and tunables

The design-document system is the form this database takes. Its design is a small set of shapes and the tools that keep documents in them.

## The shapes

- **The facade.** Each system has one flat facade, `design/<system>.md`: a header (status, read-when, the code-map rows it answers for), the system's purpose in a paragraph, its core invariants, and a Jobs table linking every sibling. The facade is the door; nothing about the system is stated only in a sibling.
- **The sibling.** A single-concern record, `design/<system>-<concern>.md`, flat beside its facade. Siblings divide by concern, never by size alone; a sibling that outgrows the subpage tier is re-divided by concern, with the split recorded.
- **The index.** `design/README.md` is the topic index — a front door that routes by the work's subject, never a boot file, never opened "for context". `design/routes.yaml` is the same routing stated as data, the form the tools read.
- **The record.** A document whose status is `record` states a measured or decided thing and stands as evidence; a `current plan` document states the design the tree builds to. The two are never blended in one file: a plan that carries its evidence inline stops being readable as a plan.

## The tools that keep the form

- **Scaffolding** (`gameright doc new` and the scaffold family): a new design or protocol document is laid down in its shape — header, sections, its routing entries — rather than copied from a neighbour and edited. The shape is the tool's output, so the form cannot be forgotten.
- **Tasks** (`gameright doc task`, task compaction): the shared task files a tree's work is tracked in, kept compacted by the same bounded machinery; a task file is data the tools read, in a declared form.
- **Tunables** (`gameright doc tunable`): the numbers layer — values that tune behaviour live as named tunables with ranges, read by the code and judged by the checks, instead of standing as literals scattered through prose and code. A tunable's range is part of its declaration; a value outside it is a defect named by the check, not a surprise found in behaviour.
- **The design database** (`gameright doc design-note`, `design-cross`, `design-render`): the corpus's authoring form since GR #2750 — the documents this system keeps stand as rows in the design database on the shared server, and their files are its render. A design note about a document is dispatched to the database in the act it arises, not edited into prose afterward and carried by hand; the database's own form stands in [design-database.md](design-database.md).

## The folders the system serves

The four-folder layout (design/, protocol/, state/, docs/) is stated in [overview.md](overview.md) and bounded by GR #2066's record; this system is the machinery that makes the layout keepable — the scaffolds lay documents down in the folder their kind belongs to, and the routing table is where a document's home is decided.
