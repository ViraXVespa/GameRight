# The design database

Status: current plan
Read when: the design corpus's own form — the database that authors it, the write route that feeds it, the render that publishes it

The design corpus is an actual database. The repo's design documents are its generated render: the database authors, the docs render, in that one direction — the form the house already runs wherever it works (the catalog from the command registry, the code-map from its rows, the roadmap from its source), extended to the corpus itself (GR #2750, the Author's ruling of 2026-12-29: design notes dispatched to the design database are a reflex, and the things she says to build get built).

## The home

The shared PostgreSQL server — the GPU host's standing instance, the signal layer's own home. The design data stands in a schema of its own, `design`, beside the signal layer's tables; no other schema's table is this system's to alter. Direct reach is the design's intent for every surface: the server's port answers over the tailnet, and a surface reads the database directly where its route stands. The repo's render stands as the offline and fallback read, and as the clone's record — a server-down day pauses authoring and the direct read with it, never the render's read.

## The schema

Three tables, stated whole in `gameright.doc.designdb.schema` in the signal layer's spec-and-apply form (specs as `CREATE TABLE IF NOT EXISTS`, shape changes as idempotent migrations beside them, never as spec edits a standing table silently misses):

- **`pieces`** — one row per corpus piece: repo path, title, stratum, standing. The census made row-shaped; the load-graph derives from these rows instead of being maintained by hand.
- **`facts`** — the fact-shaped stratum's records, one row per record, the record as JSONB. The corpus already carries this stratum as data files the machinery reads (affected.yaml, word-ban.toml, routes.yaml, and their kin); their rows author them now.
- **`statements`** — the prose stratum's statements, and every note the write route dispatches. One table, because a note is a statement dispatched before its piece's prose carries it — the same thing at two moments. A statement carries its kind (`settlement`, `question`, `declaration`, `finding`, `note`), its standing (`standing`, `open`, `superseded`), the record it came from, and the surface that dispatched it.

A statement's piece is a foreign key: a statement naming a piece that does not stand is refused by the schema itself. Consistency is a constraint here, not a census that runs afterward — a settlement with no home and a question with no piece are states the database cannot hold.

## The two strata, and the seam between them

The corpus is not one shape, and the database does not pretend otherwise. The **fact stratum** tabularizes whole: its files are records, and they cross as rows. The **prose stratum** does not tabularize — its reasoning is its content, and forcing it into rows would destroy the reasoning to save the facts. Its pieces stand as piece rows, and their *statements* — the settlements, the open questions, the declarations — stand as statement rows while their paragraphs stand. The render carries both: a prose piece renders as its document, with its statements standing in the snapshot beside it.

## The write route — the reflex's destination

`gameright doc design-note` dispatches a note in the act it arises: one statement row, written whole in one transaction, its home derived in the act — the dispatcher names the piece the note settles or opens, the store checks it against the standing pieces, and an unstanding piece is refused in plain words (standing a piece up is the census's or the scaffold's act, never a silent insert on a note's way through). The DSN stands in `GAMERIGHT_DESIGN_DSN`, falling back to the domain layer's DSN — the same server.

The route per surface: a desk and a build write through the command on their own direct reach. The Author's declaration travels the declaration lane (GR #2749): a dispatched declaration is a statement row of kind `declaration`, and the lane's quick load-graph and changelog entry is that row's own derivation at the render; the lane re-points at the row on its own landing, travelling a destination that already stands. A surface with no direct reach reads the render and dispatches through a desk that has it — the chain's standing hand-off, not a second route.

## The fact route — the fact stratum's edit act

`gameright doc design-fact` (GR #2852) is the write route's sibling one stratum down: one fact record stated or restated whole on its piece, in the same form — the piece checked against the standing pieces (a fact piece only; a prose piece's statements travel the note route), the record judged before anything is written, against the fact stratum's standing form and the piece's own file's carriage: the judgment is the render's dump run in memory over the piece's rows with the record substituted, so a record the file cannot carry is refused in the writer's words. A restatement names the record it supersedes: the route reads the standing record before the write and names it in its return — the row is updated in place (the row is the record's standing form; its key and, unless named, its ordinal kept), and the chain of what a record superseded reads in the route's returns and in the render's history, whose snapshot diffs read as the rows' changes and nothing else. A list-grained record already standing may be restated by its `[i]` key; a new list position is the crossing's act, not the route's — one record inserted would re-ordinal the tail behind it. The render leg follows in the same act, so a tree's rendered corpus never stands behind its rows.

## The render leg

`gameright doc design-render` reads the database and writes the repo's files from it, at the merge/publish in the house's generation form: each fact piece's file, serialized from its rows, and `design/design-snapshot.json` — the machine-readable snapshot, a generated repo file carrying every piece, fact, and statement row, so a fresh clone and a cloud surface read the snapshot and lose nothing. A render is never hand-edited beside its rows; a hand edit to a crossed file is drift the next render overwrites, and `design-render --check` names drift by data identity — the file's records against its rows' records, compared in the JSON form the database holds them in.

A crossed fact file's comment head — its prose about its own records — does not render back into the file. It crosses as a statement row on the piece (kind `note`, the crossing named as its source), and the render writes the generated-file notice in its place. The prose is preserved where prose lives now: in the statements, readable in the snapshot.

## The crossing, and its staged remainder

The crossing (`gameright doc design-cross`) censuses a tree's `design/` folder: every file a piece row by the stratum rule (a data file is a fact piece, a markdown file a prose piece, any other form counted as unclassified — never silently dropped, never force-fit; the snapshot excludes itself by name). A fact piece's records cross whole; a fact piece whose records the fact grain cannot carry stands as a named exception — its piece row stands, its records do not cross, and the exception is reported. The standing exception is `design/prove_rules.yaml`: the file itself is a comment-carried pointer whose data stands in its `prove_rules.d/` fragments, and those fragments cross as their own fact pieces.

The prose stratum's statements cross piece by piece, as each piece is next settled — the pieces GR #2750's own course settles crossed in its course. The remainder, and its order, stand on GR #2750's landing record. A piece not yet crossed is authored where it stands until its crossing — never dual-authored, and the crossing replaces the hand-maintained form rather than standing beside it: no two generations of this system are maintained in parallel.

## What it costs, named

The corpus gains a dependency the doc package did not carry: PyYAML, the fact files' reader and writer (the house's bespoke subset parsers serve single files' forms; the crossing reads every fact file's records, which is a general reader's work). The write route is a standing surface in the chain, with the registry's enrolment and boundary as its government (GR #2743's terrain: who may travel the routes). And the crossing's staged remainder is real work the course leaves named, not done: the prose pieces' statements cross on their own settlements' occasions, at the pace the corpus is next touched.
