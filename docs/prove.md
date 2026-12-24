# gameright-prove — the static checks, generic half

Part of [GameRight](../README.md). The prove group is the
verification surface: checks that say, in the shared RESULT
grammar, whether a tree is as it claims to be. This page covers
the generic half — `gameright-prove` (PyPI), the engine-free
static checks plus the diff-driven umbrella. The group's Godot
half (`gameright prove script-cap`, the runtime gates, and the
godot-qa bridges) ships in the Godot toolset and is covered in
[godot.md](godot.md); `gameright prove deps` is core's and is
covered in [core.md](core.md) and [setup.md](setup.md).

## The prove static checks: `gameright prove <contracts|catalogs|mcp-parity|load-graph|docs-size|file-cap|facade-graph|selftests|affected-tests|classify|prove>`

The first batch of the prove group: the demo's `check.py` static checks
rebuilt as one verification surface. Each takes `--root <tree>` the
same way (default: the project tree the working directory is in) and speaks the same RESULT
grammar; a tree that legitimately lacks the thing being checked
degrades to a plain-words INFO result with exit 0, and a real violation
is FAIL with exit 1.

```
gameright prove prove --range origin/main...HEAD --root ~/path/to/game-repo
```

- `contracts` — the CLI contract (the demo's `tool-cli`): every
  registered command's handler resolves, the CLI parser carries every
  command, MCP tool names are unique. Checks this repo's own registry,
  so it takes no `--root`.
- `catalogs` — catalog vs definitions (the demo's `tool-docs`): a
  tree's `generated/` surfaces match the registry, and every
  `gameright <group> <name>` reference in its docs names a real command.
- `mcp-parity` — the MCP parity check (issue #1191): over the status,
  signal and watch roots, the server's `tools/list` is diffed against
  the registry it loads, every scope op must carry its own ACCESS
  classification, the dispatch hard-refusal set must be exactly the
  named set (`status landing-check`, `doc mcp`), and every scope op
  is exercised through an in-process read-only server — read ops
  answered or stopped at the params line, write ops stopped at the
  read-only gate. Checks the install's own registry, so it takes
  no `--root`; under a partial install it names the scope roots
  absent and judges what stands.
- `load-graph` — `design/routes.yaml` vs the design docs: every doc
  routes names exists, and every design doc is routed (changelog, refs,
  and tasks folders exempt). Where the folder indexes declare the
  status vocabularies (the status keys of docs/doc.md), it also
  validates the routed docs' `Status:` headers and the indexes'
  Status columns against the declared words — kinds against the
  kinds, lifecycle against the lifecycle, the axes kept separate;
  an axis the indexes do not declare is reported as not judged,
  never silently passed. The same check also holds the two folder
  indexes against the filesystem (issue #179): every Doc row in
  `design/README.md` and `protocol/README.md` resolves to a real file,
  and every non-exempt doc in either folder carries a row — a doc
  rowed twice in one table fails as a duplicate, while a folder with
  no index degrades to a plain line, the surfaces being à la carte.
  It also enforces the routes buckets a
  tree declares (issue #187 — the demo's checker enforced all three;
  an absent or empty bucket is not judged):
  - `conflicts_with` — `{source: [target, ...]}` naming doors, jobs,
    gates or routed docs that must never be read together. An
    unknown source or target fails, and a declared pair whose
    trigger phrases (`read_when`, a gate's `when`) share a content
    token fails: the pair is declared un-readable-together
    precisely because their triggers overlap. A job's trigger
    tokens are its owning door's; a doc named by path takes the
    tokens of the doors and gates that route it.
  - `boot_max` — `{boot path: [doc, ...]}`, the maximal read set
    for one of the tree's `boot.paths`. A key naming no boot path,
    a boot path with no entry, a listed doc missing from the tree,
    or an entry missing the boot doc itself or the agents file
    fails; and a boot doc that instructs its reader to open a doc
    outside its set fails (citations of recipes, gates, indexes,
    skills, worker jobs and exempt docs stand outside any one
    boot read, as in the demo).
  - `boot_budgets` — the byte budgets for the boot files, declared
    in routes.yaml beside `boot_max`: `files` caps one file's
    size, `sets` caps the summed size of files read together
    (`{name: {bytes, files}}`), and `unbudgeted` names boot files
    deliberately left without a per-file cap. When budgets are
    declared, every `boot_max` file needs a cap or an
    `unbudgeted` entry, and a file or set over its budget fails.
  - `fetch_ban` — `{doc: [phrase, ...]}`: a banned phrase found
    in its named doc fails, naming the phrase and the doc.
  - Status truthfulness (issue #181): a doc whose declared
    lifecycle is the vocabulary's not-started word — but whose
    body carries a settled-decision record — fails, naming the
    doc and both signals. The lifecycle is judged against the
    tree's own closed vocabulary, declared in the folder
    indexes' Status keys (issue #155): a design doc's lifecycle
    is its row in the design index's Doc | Covers | Status
    tables, a protocol doc's is its protocol-index row and its
    own Status line (a design doc's Status line carries its
    *kind*, a separate axis, and is never read as a lifecycle).
    Which declared word means not-started is read off a small
    closed lexicon of not-started spellings (`open`, `not
    started`, `not-started`, `unstarted`, `queued`) intersected
    with the declared set; a tree that declares no vocabulary,
    or whose vocabulary has no not-started word, gives the check
    nothing to judge and it stays silent — no invented default.
    The settled-decision signal is deliberately narrow, the
    shape the starter's protocol template ships: a `## Decided`
    section carrying a ruling as a list item with a real digit
    date and no `<angle-bracket>` placeholder text. That bar is
    what makes the verdict a FAIL rather than a warning: the
    template's unfilled form (`- <YYYY-MM-DD> — <the decision
    …>`) has no digit date and is bracketed, so a starter-laid
    tree passes as laid, and a doc merely *discussing* options —
    prose, open questions, an empty or undated Decided section —
    carries no ruling and is never flagged. Only a dated ruling
    written into the prescribed record contradicts the earliest
    lifecycle word; a decision recorded only in free prose is
    the owner's to promote into the record, and until then there
    is no second signal to contradict the first.
- `docs-size` — the doc size sweep: root, `design/`, `docs/`, and
  skill docs at or over `--limit` bytes (default 8000), largest first;
  `--all` lists everything. A listing, so its result is INFO. Where
  the tree's prove ruleset declares `tiers` for docs-size (below),
  the umbrella and `status bot-status` run it as a budget instead:
  each doc is judged under the first declared tier whose path
  patterns claim it, at that tier's limit, and the check FAILs
  while any doc stands over its budget — each listed row names
  the tier it was judged under. With `--dupes`, docs-size runs
  the repeated-sentence sweep over the same doc set instead
  (the demo's doc signal-to-noise half): sentences of
  `--min-chars` or more normalized characters (default 60)
  standing in two or more docs, each a candidate for one
  canonical home with pointers elsewhere. Sameness is the
  demo's normalization — lowercase, non-alphanumerics to single
  spaces — over prose with fenced code blocks blanked out. A
  repeat confessed in `design/doc-dupes-allow.json` (a JSON
  list of `{"sentence", "why"}` entries; `--allow` names
  another file) stands resolved as INFO with its why quoted;
  an unconfessed repeat FAILs, and so does an allow entry
  naming a sentence no longer repeated — the file is the exact
  list of kept confessions.
- `file-cap` — the per-file-type size cap (issue #101): every file
  of each configured type under the tree's code roots is capped at
  its type's limit, and duplicate basenames within a type fail —
  in the scope the type declares. The types are the tree's to
  declare, as a `file_types` section in `design/routes.yaml` — a
  type name, its extensions, its own limit, and optionally its
  dupe rule:

  ```yaml
  file_types:
    python:
      extensions: [.py]
      limit: 10000
    gdscript:
      extensions: [.gd]
      limit: 12000
  ```

  Undeclared, the defaults are python (`.py`) and gdscript
  (`.gd`) at 10,000 bytes each — 10 KB is the default for any
  type, and a declared type with no `limit` gets it too;
  declaring `file_types` replaces the default set wholesale.

  The cap carries a doctrine (issue #395): its purpose is
  agent ingestion. In Vira's words: 'It's to ensure documents
  stay under a size threshold that's easy for agents to
  ingest.' 'It's not to catch unexplained growth.' A file
  stays small enough for an agent to read whole — the
  10,000-byte default is that threshold, the demo BOT.md's
  ship floor — and the numbers move one way only: baselines
  ratchet down toward the floor, never up, and a file over
  its cap is answered by cutting the file, at zero assertion
  or functionality loss, never by raising the limit to fit
  it.

  What to *do* about a file the cap names is the bundled
  agent skill's subject: `gameright doc skills
  oversized-files` — whole-function moves behind a facade,
  no behaviour change, proved before and after
  ([skills.md](skills.md)).

  Under each type's cap sits the sweep band (issue #278, the
  demo's second tier): a file at or over the type's band floor
  and under its cap is listed as a `BAND` row — working
  pressure for a size sweep, never a failure, so the verdict
  stands exactly as it would without the band. A type declares
  its band floor with `band:`; undeclared, the floor is half
  the type's limit (the demo's 5,000 under the 10,000 floor),
  and a `--limit` override moves a derived band with it. A
  band at or over the type's limit names no files and is
  refused as a malformed declaration. Consumers — `status
  bot-status`'s size-sweep headline among them — read the
  band from these rows rather than recomputing it.

  The duplicate-basename rule counts in a per-type scope (issue
  #165), because what a shared basename *means* depends on how
  the language resolves names. The scopes are `roots` (a basename
  counts across the type's whole code-root set), `package` (it
  counts within one directory only), and `off` (no dupe check
  for the type); a type declares its scope with `dupes:` —
  `false` also spells `off` — and may name basenames the rule
  allows anyway with `dupe_allow:`. Undeclared, the scope
  follows the type's extensions: gdscript is `roots` (a
  `class_name` registers project-wide, so two same-named scripts
  anywhere are one hazard), python is `package` (modules resolve
  by dotted path — `attr.converters` and `attrs.converters` are
  different modules — so a basename only collides inside one
  directory, which is also why an `__init__.py`, one per package
  directory by construction, is never a dupe; no special case
  exists for it), and any other type is `roots`, the scope the
  check shipped with. A Godot tree's verdicts are therefore
  unchanged unless its declaration opts into another scope, and
  a Python tree's generated CI (the `setup ci` file-cap job just
  runs this check) is green out of the box. `--type NAME` runs
  one configured type; `--limit N` overrides that type's cap for
  the run (and is refused without `--type` — with independent
  limits a bare override has nothing to apply to). A malformed
  declaration is refused in plain words before anything is
  checked, and a run over no files at all is an INFO, never a
  vacuous PASS. This is the generic answer to the Godot
  toolset's `script-cap`, which stays Godot-shaped by design:
  file-cap has no stray-file rule — its universe is the tree's
  `code_roots`, full stop.
- `facade-graph` — the dependency graph of a tree's Python,
  judged in the units the tree's facade discipline actually
  ships (issue #1406). A per-module reachability read misjudges
  a split surface both ways: a piece imported only by its
  facade looks like a leaf, and — the failure that commissioned
  this check, from an early size sweep — connectivity alone
  certifies a wired-but-bloated whole as clean, because in a
  facade/registry tree everything is connected by construction.
  So the graph forms *units* first: a module whose every
  non-test importer is one front door (or another member of
  that door's unit, transitively) is a piece of that door, and
  the unit — facade plus pieces — is what gets a verdict. A
  module imported by two unrelated modules is a shared library
  and stands as its own unit; a package's `__init__` fronts its
  submodules by the same rule. Edges are imports plus *string
  edges*: a string literal naming a tree module, or a
  `module:attr` handler string, wires its target the way the
  registry wires command modules — a module can be fully live
  with no import edge pointing at it. Roots are the declared
  entry points (every `pyproject.toml`'s scripts and entry
  points), `__main__` modules and modules carrying a `__main__`
  guard, and the tree's test modules as test roots. Verdicts
  are per unit: `live` (a non-test root reaches it by imports),
  `string-reached` (only string edges reach it — reported,
  never dead), `test-only`, and `dead`; the check FAILs only on
  a dead unit, and `--all` prints every unit, not just facade
  units and findings. Beside the verdicts, each facade unit
  gets the shape reads a honing pass acts on — reported, not
  failed: `layered` (a piece that itself fronts further pieces
  inside the unit, the chain named), `hollow` (a piece defining
  no top-level names — a pure re-export layer), `duplicated`
  (normalized code blocks repeated inside the unit, scored at
  the repeated-block floor the Godot dupes judge uses), and
  `parallel` (function families sharing a name suffix across
  differing prefixes — one protocol implemented several times
  side by side — with the lines beyond the largest
  implementation stated beside the verbatim figure, the two
  never merged). The universe is the tree's declared
  `code_roots`, the same one file-cap judges; a tree with no
  Python under them is INFO. The check is a sweep instrument,
  invoked directly like the Godot dupes/unused judges; it is
  not part of the diff-driven umbrella's selection.
- `selftests` — run a target repo's own selftests: its `tests/`
  unittest suite plus any standalone `--selftest` scripts. A script
  declares itself with a `# gameright: selftest` comment line, which
  discovery reads directly; undeclared scripts are still found by
  the older flag-and-guard inference, so an undeclared tree's
  selftests keep running. A selftest declares its verdict with a
  `RESULT PASS` / `RESULT FAIL` / `RESULT SKIP` line, and the
  classifier reads declarations, not output shapes: a declared
  verdict rules (a `RESULT FAIL` at exit 0 is a failure), a suite
  that cannot start for a missing module is a SKIP, and output with
  no declaration the classifier can read fails in plain words as
  unclassifiable instead of being guessed at. Whether a missing
  executable is optional only the suite knows, so a suite that may
  skip for one declares `RESULT SKIP` itself. A sweep that
  changes the working tree fails. The dirty-tree guard reads git
  status, so it can only run in a git working tree — outside one the
  sweep says so in its result (`tree_guard=none`) instead of passing
  as if the guard had run.
- `prove` — diff-driven verification (the demo's `prove`): read the
  change set from git (the working tree, or `--range`), select the
  checks it needs — `.gd` → script-cap, a configured file type's
  extensions → file-cap (the `.gd` overlap stays script-cap's
  when the Godot toolset is installed; file-cap covers the rest),
  design/docs → load-graph + docs-size, `.py` → selftests (plus
  contracts/catalogs in a tools-shaped tree) — run them, and
  report one verdict. `--gates`
  adds the runtime gate below (gd-load) when scripts change.

  Among the selected checks are the diff-semantic detectors
  (issue #546) — the demo's prove judged the diff itself, and
  these are those judgements as checks, each reading its
  evidence from the diff and the tree, never from the change's
  prose about itself. They are umbrella-only (no standalone
  command), selected on the change set's own shape: any change
  selects `diff-drift`, a code change selects `diff-claim`, a
  `.py` change selects `diff-stale`.

  - `diff-drift` — what the diff removed that a surviving file
    still names: a deleted or renamed-away path, a function
    defined nowhere in the new tree, an argparse flag, a JSON
    data key — each finding cites the naming site and its line.
    Files under a `changelog` or `archives` directory are not
    scanned for surviving names (the historical record naming
    a removed thing is the record doing its job), and a naming
    the tree knows is deliberate is confessed in the ruleset
    (the diff-drift entry's `allow` list, below).
  - `diff-claim` — a comment or docstring line the change adds,
    in a code file, naming a module (a snake_case stem of a
    `.py` file in the tree) the diff did not touch: the comment
    claims a relationship the change does not have.
  - `diff-stale` — a module whose docstring or help text
    changed, and an untouched dependent that describes it
    repeating a distinctive token of the new prose in a
    paragraph naming the module: the dependent's description
    may now be stale, and the diff did not update it. The
    baselines' machinery record stands outside the judged
    text (issue #1873): files under a `baseline-records`
    directory are the ratchet's own record — their raise
    reasons quote the tokens of the growth they bank, by
    design — judged by the baselines judge's own currency,
    never prose standing for a reader, so a token they
    quote is not a dependent repeating it.

### Size baselines: the ratchet for standing debt

file-cap and the tiered docs-size budget FAIL on standing debt
the day they are switched on — a tree that adopts them carries
files and docs already over the floor, and a gate that demands
instant compliance gets its floors raised instead, which is the
debt winning. Both checks therefore ratchet against a size
baseline (issue #283), the warnscan discipline carried to the
size checks: a committed JSON file recording the standing
over-limit files with their byte sizes —
`design/file-cap-baseline.json` for file-cap,
`design/docs-baseline.json` for the docs-size tier judgement
(`--baseline` names another file; an empty value disables the
ratchet). A recorded file standing at exactly its recorded size
is standing debt: its rows are still listed and counted, and
the verdict stands down. Everything else fails — a file over
the limit the baseline never recorded (new debt), a recorded
file that grew past its recorded size (growth on baselined debt
is new debt), and a recorded entry that no longer stands (its
file shrank, or vanished), which fails — the baseline no
longer records the tree as it stands — so the file only ever
shrinks. `--save-baseline` writes the current standing debt
as the baseline; re-saving is the deliberate act that banks
a shrink or declares growth under the raise discipline
below, never a way to launder growth past review, because
the file is committed data whose diff is the record. The
declaration is a step of the change that causes the growth,
made in that change's own commits — a check's failure text
names the undeclared growth as the change's defect, never
the re-save as the red's remedy (issue #1243). The file is the
user's record, not the writer's schema: an entry may carry
extra keys of the user's own (a per-entry `note`, say), and a
re-save carries every standing entry's extra keys forward
untouched, updating only the measured sizes and paths
(issue #463). The form is the user's too: a re-save
preserves the existing formatting of every entry it does
not change — an entry standing as a single line stands as
a single line — so a baseline diff is exactly the save's
own deltas (issue #562). No baseline file, no
ratchet: the checks behave exactly as they did before baselines
existed.

The re-save itself enforces the ratchet's "never up" half
(issue #472): a re-save that would raise an entry — a recorded
file's new size above its recorded size, a recorded dupe at
more paths than recorded — or add an entry the baseline never
recorded is refused in plain words naming the baseline, the
entry, and the old and new values, and writes nothing. The
refusal's RESULT line names the remedy too — a `remedy` field
carrying the two flags, or the record shape a malformed
allowance must take — so the surface an agent reads at the
point of failure is self-sufficient (issue #561). A
deliberate raise lands only when the save carries
`--allow-raise "<reason>"` with `--raise-issue #<issue>`; the
authorised move is then written onto the entry it authorises
as a record in the entry's `raises` list (`from`, `to`,
`reason`, `issue` — `from` is null for a new entry), where it
rides the #463 carry on every later re-save while the entry
stands, and leaves with the entry into the baseline file's
committed history when the debt is paid off. The checks also
take `--baseline-base REF`, judging the standing baseline
against its version at a git ref: an entry that rose since
the ref must be covered by raise records chaining byte-exact
from the value at the ref to the standing value, the records
standing at the ref are append-only, and a record added with
no move under it fails — the half that catches a baseline
edited by hand. The base check judges size entries only, and
a baseline that does not stand at the ref is not judged: its
introduction lands whole in one reviewed change.

The base a tree judges against is declared per check in
its prove ruleset (issue #828): a `baseline-base: REF`
entry on docs-size, file-cap or script-cap — the only
checks that take the flag, beside their `limit`/`tiers`
— and the declaration stands in both forms the checks
run in. Under the prove umbrella each selected check
judges against its own declared ref (an umbrella
`--baseline-base REF` overrides every check's
declaration for that run). In CI, `gameright setup ci`
reads the same declaration and emits `--baseline-base`
on the generated file-cap and script-cap jobs, checking
out the full history there so the declared ref resolves
on pull requests and on pushes alike; docs-size rides
the prove job, whose umbrella reads the declaration
itself, and the prove job also carries the flag where
every declared baseline check agrees on one ref.

A baseline carried as branch content collides at the merge
whenever a sibling landing moved the same file — both
branches banked their growth honestly against the same
base, and the two files meet as a conflict. So a save may
instead be derived at landing (issue #661): with
`--save-baseline` and `--landing-with REF` naming the
incoming side of the merge (a branch, `origin/main`,
`MERGE_HEAD` while a merge stands uncommitted), the check
recomputes the baseline from the merged tree's own
measurements, judged against the union of the two
landings' recorded claims — the baseline's versions at
the merge base, at HEAD, and at the incoming ref, read out
of git, never from the working file the merge may have
left conflicted. An entry's ceiling is the greatest size
any version recorded for it (a dupe's, the union of the
paths any version recorded); its carried keys and raise
records are the union of what the versions carried, so no
landing's record is lost because the other landing
touched the same file. Growth the merged tree measures
beyond every claim — the merge itself combined two
changes into more than either landing measured — is an
upward move under the same discipline as any re-save:
refused in the standing words, or recorded on the entry
under `--allow-raise` with `--raise-issue`. A sibling
landing that moved a baseline is then an ordinary event,
not a conflict resolved by hand; the manual re-derivation
it replaces stands as the transition for trees that have
not adopted the flag. The committed form is unchanged —
only the derivation's inputs differ.

A baseline may instead stand in the records form
(issue #1747): its decisions version as individual
append-only record files under
`design/baseline-records/<baseline>/` — one file per
decision, naming its entry, the digests of the record(s)
it succeeds, and the entry's whole standing form after
the decision — and the baseline JSON becomes their
generated fold: unversioned, materialized wherever a
reader stands, its content at any tree state exactly the
fold of the committed records. Two branches recording
different decisions add different files, so a merge-up
carries concurrent raises on both sides with no baseline
conflict and no re-bank; two records for one entry that
neither chains into the other leave the entry forked,
and the fold refuses in plain words naming both heads —
the cure is a further record (kind `resolve`) chaining
from every head, never a side taken whole. Since issue
#1874 the derivation composes that record itself, in
its append act: the resolved form is the least form
under which every head's claim still stands — the
greatest judged value any head claims, every head's
raise records carried, a dupe's paths the union — so a
landing whose merged tree carries a forked chain is
cured by the derivation's own course, not by a seat's
hand at the baseline files. Only a union that cannot be
stated still refuses, in the cure's own words: a
discharge standing against a standing form (one head
removed the entry, another carries it) is a genuine
conflict, and a cycle with no head has no form to
resolve to. The fold itself never cures: a read judges
the records as they stand, and the cure is a write,
recorded like every other decision. Every read
above stands on the fold wherever records stand: the
loaders, a re-save (which appends one record per changed
entry and materializes the fold), the base and change
judgements (whose anchors read the base's records at the
ref — a change carrying a raised baseline JSON in its
own tree is judged against the base's recorded values,
its hand-written file never read), and the landing
derivation's claims. A baseline with no records stands
in the file form above, untouched; the records'
standing is the whole declaration, and the two forms
never mix for one baseline.

The cap checks' baselines also record duplicate basenames
(issue #338): a `{"dupe", "paths"}` record beside the size
records names a duplicate basename and the paths it stands at,
judged by the same split — a recorded dupe standing at exactly
its recorded paths is standing debt, a dupe the baseline never
recorded or a recorded dupe that gained a path is new debt,
and a recorded dupe whose paths shrank, changed, or resolved
is stale — the baseline no longer records it as it stands.
file-cap's baseline
carries both halves; the Godot toolset's `script-cap` ratchets
the same way against `design/script-cap-baseline.json`, over
its oversize scripts and duplicate basenames — its strays are
never baselined, because a stray is a placement error, not
standing debt.

### The component tier: budgets over a subsystem's total

The checks above judge files one by one, so a subsystem can
grow without any single file tripping its cap — growth
concentrates in the subsystem nobody totals. The component
tier (issue #748) is the total: a tree declares components —
named subsystems, each a package or directory set — and
file-cap and docs-size sum the bytes of each component's
files and judge the total as a whole, while every file stays
under its own cap. file-cap's components are declared in
`design/routes.yaml`, beside its `file_types`:

```yaml
file_components:
  prove:
    paths: [packages/gameright-prove/*]
```

docs-size's are declared in the prove ruleset, beside its
tiers, as a `components:` mapping whose entries carry only a
`when:` list. The patterns are fnmatch over tree-relative
paths, matched against the check's own file set; a file in
several components counts toward each, because components
are independent totals. The check prints each total as a
`COMPONENT` row, and with a baseline standing the total is
banked in the same baseline file as a
`{"component", "bytes"}` record and judged by the same split
as every entry: standing at its recorded total, new when a
declared component has no record, grown past its recorded
total, stale when the total shrank or the component is no
longer declared — and a re-save raises a component record
under exactly the size entries' discipline, refused without
`--allow-raise` and `--raise-issue` together and recorded on
the entry under the pair. The landing derivation derives
component records from the merged tree's measurements
against the claims the same way, with one composition the
plain re-save has no occasion for: a component rise the
claims' own per-file records cover in full — two sides'
recorded growth over a shared ancestor, the merged total
beyond either side's recorded total — composes at landing
without a pair (issue #1286), the composed record carrying
the union of the claims' raises for the component and no
synthesized one; a rise the claims do not cover refuses
for a pair exactly as a re-save's does. A component declares no
limit and there is no tree cap: the banked total is the
budget. (Atlas ADE's per-component budgets are the prior
art — its absolute caps are its own scar tissue, the size
of a collapse it rebuilt from, and are not imported; see
[credits.md](credits.md).) Two standing limits of the
machinery carry over by shape, as they do for dupe records:
the `--baseline-base` check and the growth ledger judge
size entries only, so component records are guarded where
they are written and judged where they are read. This
repo's own tree declares no components yet: the published
judge predates the tier and cannot read a baseline carrying
its records, so adoption waits for the release that carries
the build — the sequencing the stated roadmap states
(issue #757) set for surfaces like this one.

The whole re-save operation also stands as one command
(issue #725): `gameright prove baselines` judges every
baseline that stands in a tree in one read — file-cap
bare, docs-size under the ruleset's tiers, script-cap
through the Godot toolset — and classifies each as
CURRENT, BANKABLE, RAISE, DEFECT or UNJUDGED from the
owning check's own fields, printing the check's own
baseline rows under each verdict. With `--save` it
performs the protocol through the checks' own saves —
a raise saved only under the `--allow-raise` /
`--raise-issue` pair, without which the owning save runs
so its own refusal is the report — and re-judges every
saved baseline before calling it banked. It is the
mechanized form of the bundled re-save-baseline skill's
operation; the skill stands reduced to naming it,
reading its report, and supplying a deliberate raise's
authorization.

With `--save --landing-with REF` the same command derives
the baselines at landing (issue #735): every judged
baseline — CURRENT, BANKABLE and RAISE alike, and one
whose working copy the merge itself left unreadable,
whose claims the derivation reads out of git — is
recomputed from the merged tree's measurements, judged
against the union of the two landings' recorded claims
through its owning check's own save. The landing
derivation (#661) thereby stands on the ordinary landing
path, not only on the watcher's reconcile path: a PR no
longer hand-carries the baselines its own growth moves,
and a sibling landing is an ordinary event rather than a
re-derivation owed by hand. The discipline is unchanged —
growth beyond every claim refuses without the
`--allow-raise` / `--raise-issue` pair, or is recorded on
its entries under it — and each writer verifies its
derivation idempotent before writing: the payload is
derived a second time against itself standing as its
claims, and only an identical payload is written, so
deriving a landed baseline again changes nothing. That
verification is the property the landing checks: derived
content carries no decisions, so it pays no adjudication
— in the Author's words (2026-12-15), "Feels like there
shouldn't be a gate tax for programmatically determined
content."

A tree may also declare a growth ledger (issue #760):
`design/baseline-growth.json`, an append-only record of
every upward baseline move, one record per move carrying
the baseline, the entry's path, the size it moved from
and to, and the authored half — the reason and the issue
the raise records on the entry already state. The
derived half is a byte-exact function of the move
itself, so no landing authors it: `gameright prove
baselines` gains two modes, each its own act.
`--ledger-base REF` judges the standing ledger against
a ref — every upward move since the ref covered by the
records added since it, chaining byte-exact from the
value at the ref to the standing value; a record added
with no move under it fails; the records standing at
the ref are append-only. `--assemble-ledger REF`
performs the landing assembly against the ref: for
every upward move no standing record names, the record
is assembled from the verified move and the authored
half standing on the landed entry, and appended to the
ledger — textually, before its closing bracket, so the
standing records' bytes are history and stand untouched.
A move whose entry carries no covering raise record
refuses the assembly, as does a standing record the
judgement refuses, and nothing is written on a refusal.
A tree carrying no ledger is told nothing was owed: the
mechanism serves repos that declare one, and the
watcher's reconcile act runs the assembly at every
landing where one stands.

## The judging install: every verdict names its install

A check verdict is only as good as the install that produced it,
and installs differ — a prescribed venv, a working install, CI's
latest-always can stand on different versions with different
registries. So every prove-group verdict carries its judging
install on its RESULT line — `judged_by` (the distribution that
provides the check's handler module), `judge_version`, and
`judge_via` (`installed`: the distribution's recorded files carry
the module; `editable`: its `direct_url` names the source checkout
the module was imported from) — derived at run time from the
running interpreter's installed distribution metadata, never from
a string the caller supplies. The floor is nameability plus
coverage, not a minimum version: an older install that names
itself and carries the surface judges legitimately, beside CI's
latest-always. Code no installed distribution carries — a bare
source tree on `PYTHONPATH`, a broken install — issues no verdict
at all: the gate refuses in plain words before the check runs
(`RESULT FAIL error=judge-unnamed`), so no PASS can be minted by
code nobody can name. The doc roadmap check — the verdict
DepthDriver's `tools/roadmap_check.py` wrapper locates an install
to consume — carries the same gate in its handler. The group's
`about` listing judges nothing and is not gated. The machinery is
`gameright.core.judge` (issue #515).

A named judge can still stand behind the tree it judges: an
install built from a checkout (the land-and-review form records
the checkout as the distribution's `direct_url` source) judges a
newer tree with yesterday's readers, and a reader-format landing
— a new ruleset setting, a new baseline form — turns that lag
into a misjudgement that reads as a defect in the tree. So the
baselines read weighs its judge's currency and carries it on its
RESULT line (issue #1761): `judge_currency` — `current` (the
source head is the tree's head, or ahead of it; the readers read
older declarations by design), `stale` (the source head stands
behind the tree's head on the tree's own line), or `unknown`
(either head unreadable, or the two on lines neither contains —
provenance the read cannot establish is named, never silently
weighed as current) — with `judge_source_head` and `tree_head`
carried where the heads can be read. A stale read's member
verdicts stand exactly as measured, and the line after them
names the finding the instrument's, not the tree's: a consumer
weighing the read — the size-sweep trigger is the standing one —
treats a stale verdict as an instrument finding and never fires
a baseline defect on a stale judge's word. The cure for a stale
judge is the refresh: reinstall the judge from its source
checkout at that checkout's current head.

## The prove ruleset: `design/prove_rules.yaml`

The selection above is the *default* ruleset. A tree can declare
its own in `design/prove_rules.yaml` (issue #277 — the demo kept
its prove ruleset as data, `tools/data/prove_rules.json`; this is
that mechanism in this repo's declaration shape, parsed with the
same subset discipline as `design/routes.yaml`). The file's
`checks:` mapping overrides the default per check; an absent
check, or an empty entry, keeps its default. Each entry takes:

- `enabled: false` — the check never runs under the umbrella.
- `always: true` — the check stands in the tree's always-run
  set (issue #747): it runs on every umbrella run, whatever
  the change set carries, the trigger — built-in or `when` —
  no longer deciding. `enabled: false` still stands it down,
  and gd-load still needs the umbrella's `--gates` switch on
  top: `always` is a selection stated form, not the
  operator's say-so for a runtime gate. The run's face names
  the always-run checks it selected.
- `when: [patterns]` — replaces the check's built-in trigger with
  fnmatch path patterns over the changed paths (`*` spans
  folders, as in the demo). gd-load keeps the umbrella's
  `--gates` switch on top of either trigger: the flag is the
  operator's say-so for a runtime gate, not a path condition, so
  a ruleset cannot switch it on by itself.
- `classes: [...]` — the failure classes the check's failures
  carry (below). A failing check's verdict line then reads e.g.
  `check catalogs: FAIL (drift, stale)`, and the umbrella's
  result fields name the classes that failed (`failed_classes`).
- `limit: N` — docs-size only: its byte limit for this tree. (The
  caps' limits are not the ruleset's to tune — they already live
  in `design/routes.yaml`'s `file_types`.)
- `allow: [...]` — diff-drift only: `file|symbol` pairs the
  check does not report — a surviving naming the tree knows is
  deliberate, as a test fixture naming the old form to reject
  it (the demo carried the same confession as `drift_allow` in
  its rules file).
- `tiers:` — docs-size only: named budgets by kind of doc, the
  demo's door / sibling / hard-stop discipline as data. Each tier
  is a mapping with a `limit` and a `when:` list of path patterns
  claiming its docs; a doc is judged under the first tier that
  claims it, and the check's `limit` judges the rest (the default
  tier). Declaring tiers makes docs-size a budget under the
  umbrella: it FAILs while a doc stands over its tier, and each
  listed row names the tier. Undeclared, docs-size stays the
  flat INFO sweep it has always been.
- `components:` — docs-size only: the component tier's
  declaration (issue #748, below). Each component is a mapping
  with only a `when:` list of path patterns claiming its docs —
  a named subsystem whose docs the check totals and banks.
  A component carries no limit: its budget is the total banked
  in the size baseline. file-cap's components are declared in
  `design/routes.yaml` instead, beside its `file_types`.
- `change-base: REF` — docs-size / file-cap / script-cap only:
  the change judgement's anchor (issue #873). With it declared,
  the umbrella and the CI jobs `gameright setup ci` generates
  judge a change against the check's baseline as it stands at
  the ref, the working baseline file read only as claims: an
  upward claim applies where its raise records cover the move,
  new and grown debt against the ref's baseline fails, and
  stale is reported, never taxed, because the baselines
  re-derive at landing. The claim judgement is scoped to the
  change's own moves (issue #1243): the ref moves while a
  change stands open, so a claim's records cover where they
  chain continuously from any waypoint of the entry's own
  recorded history — the ref's value, the merge base's, or
  any from/to the standing records name — to the claimed
  value, and the append-only leg judges the claim against
  the records that stood at the merge base of the change and
  the ref, so a sibling landing's banked raise neither breaks
  an honest claim's chain nor taxes it for records it never
  saw; a record that stood at the merge base and is missing
  from the claim remains the pardon problem, and where no
  merge base can be read the strict rule stands. This tree
  declares `change-base: origin/main` for all three checks
  (issue #912), so no branch banks a baseline here: a change's
  growth stands as a claim under its issue, and the landing
  derivation writes the landed baseline.
- `gate: off` — docs-size / file-cap / script-cap only: the
  check's gate stood down by configuration (issue #1751).
  The check still runs everywhere it ran and reports in
  full — measurement stays on — and its failure fails no
  run: the umbrella carries it apart from its tally and
  names it on the verdict line, the standalone commands
  report it as measured-not-blocking, the baselines read
  carries a stood-down member's non-currency the same way,
  and `gameright setup ci` wires the check's plain job as
  continue-on-error under a comment naming the
  declaration. It is the temporary form, declared for a
  window the tree names (a design recreation, say):
  standing the gate back up is the flip to `gate: on` (or
  removing the key) and a regeneration. A defect — the
  check unable to judge at all — still fails: the setting
  stands down size verdicts, not the instrument. This tree
  declares `gate: off` for all three checks for the design
  recreation's window (the Author's direction, 2026-12-21);
  its own ruleset header carries the window's terms and
  the re-enable.

```yaml
checks:
  catalogs:
    classes: [drift, stale]
  selftests:
    enabled: false
  docs-size:
    limit: 12000
    tiers:
      door:
        limit: 4000
        when: ["README.md", "docs/README.md"]
      reference:
        limit: 20000
        when: ["docs/reference/*.md"]
```

The failure classes are the demo's (its `check_prove.py`): verdict
vocabulary, not severities — they say what *kind* of disagreement
a failure is, so a reader or another agent's procedure can key on
the kind.

- **drift** — a derived surface no longer matches the source it
  derives from: generated files stale against the registry,
  routes naming docs that are not in the tree, the CLI parser
  missing a registered command.
- **claim** — a doc's claim about itself disagrees with its own
  record: a lifecycle declared not-started over a body carrying a
  settled decision, a status word outside the vocabulary the
  tree's indexes declare.
- **stale** — a surface goes on naming a thing that has been
  superseded or retired: docs invoking a `gameright` command that
  no longer exists.

The diff-semantic checks (issue #546) carry the classes in the
demo's original diff sense, one each: diff-drift → drift (a
removed name still named in the tree), diff-claim → claim (a new
comment naming a module the diff did not touch), diff-stale →
stale (an untouched dependent repeating a changed docstring's
words). The two senses share the words because they share the
shape — a surface disagreeing with its record — judged over
different surfaces.

The default mapping gives the classes to the checks whose failures
are those disagreements — contracts → drift; catalogs → drift,
stale; load-graph → claim, drift; the diff checks as above — and
none to the size caps, the selftests, or the runtime gate: a size
failure is a plain failure, and dressing it in a class would claim
a semantics it does not have. A tree's ruleset can reclass any check's failures (the
classes are the tree's vocabulary to assign), but the class
*names* are closed: an entry naming an unknown check, an unknown
class, an unknown setting, a `limit` on a check that has none, or
any other shape the format cannot carry is refused in plain words
before anything runs — the umbrella reports the unusable ruleset
itself rather than run a selection the tree did not declare, and
rather than silently fall back to the defaults the file meant to
override. A tree with no ruleset file gets exactly the
long-standing selection and output; the classes ride only a
declared ruleset. This repo's own `design/prove_rules.yaml`
declares the default selection and mapping it runs under,
and `gameright setup starter` lays that same default
selection down for a new adoption (issue #274), so an
adopting tree runs the umbrella under a declared ruleset
from its first day.

Beside the classes, every verdict line carries its owning
address where the tree's routes state one (issue #1008):
`check load-graph: FAIL (claim, drift, door: prove.static-checks)`,
`check file-cap: PASS (door: prove.static-checks)`. The
address is the one the row→door join in `design/routes.yaml`
names — a door's `systems:` list governs the code-map row
the verdict answers to: for a check, the package that
implements it (the generic half is gameright-prove's,
script-cap and gd-load are gameright-godot's); for a case,
the rows its `covers` name. The stamp carries the whole
`door.job` where the joined door carries the job the work
answers to (issue #1227) — for a check, the job of prove's
own division (the static checks, the selection's diff
detectors, script-cap under its own name on the Godot side,
gd-load among the runtime gates); for a case, the cases
job — and the door alone where the door carries no such
job: the address is checked against the map at the read,
never asserted past it. The ledger rows a case's verdict
records carry the same address. The stamp is read from the
routes at the run, not declared in the ruleset, and it is
independent of the classes: it rides PASS and INFO lines
as well as FAIL, ruleset or no ruleset. A verdict whose
row the join does not govern — no routes file, no join
declared, a doorless or undecided row — carries no
address: the owner is the tree's stated form, and an
unstamped line says the tree has not made it, never a
guessed address. A report (the triage report, a desk)
routes a verdict from the line itself, without joining
check → package → address by hand.

The selection itself can key on the address (issue
#1227): `gameright prove prove --job prove.selection` runs
the checks and cases whose verdicts carry that address —
a bare door (`--job prove`) runs every address under it —
and reads no change set. The work at an address is derived
from the same join the verdicts stamp, so the work a
verdict names is the work the address runs. An address the
routes do not carry is refused in plain words before
anything runs; an address that resolves but stands over
no prove work (a door's documentation job, say) runs
nothing and says so, an INFO rather than a vacuous pass.
gd-load keeps its `--gates` switch over this selector too:
naming the gate's address selects it without switching it
on, and a run that cannot start it for want of `--gates`
names it unrun on its face. `--job` and `--case` name two
different runs; given together they are refused.

## CI classification: `gameright prove classify`

The one classification derivation both workflows invoke
(issue #1966): no copied classify script stands in any
workflow, so the derivation a tree's board runs is the
derivation the tool carries.

```
gameright prove classify [--root <tree>] [--base <ref>]
    [--event <name>] [--files <a,b,...>]
```

- **The inputs** are the pull request's changed paths —
  derived from the base ref's merge-base diff, or named
  outright with `--files` — and the tree's own affected
  declaration, read through the same loader the selection
  uses (`design/affected.yaml` over prove's defaults).
- **The outputs** are the GitHub step outputs the
  workflows gate on: `tests` (the affected declaration's
  verdict over the change set), `wheels` (a package path
  stands in the set), `wheelhouse` (a package, the
  workflow itself, or the package-listing surface moved),
  and `indep` (the comma-joined short names of the
  packages whose declared dependency closure the change
  reaches). The classification itself is written to the
  step summary.
- **Every doubt stands the full run**: a non-pull-request
  event, an underivable or empty change set, or a change
  to the gating's own inputs (a full trigger) classifies
  everything true.

## Affected-test selection: `gameright prove affected-tests`

Given a change set, select the tests the change actually touches
(issue #844) — the coupled form of the placeholder every coupled
tree carries as its local `tools/affected_tests.py`, whose
answers (one tree's test tree, always-run set and guard registry,
hard-coded) every adopter copies and drifts.

```
gameright prove affected-tests [--root <tree>] [--base <ref> | --files <a,b,...>]
    [--pr] [--all] [--run] [--guard <name> | --guards] [--e2e-needed]
    [--emit-ci <path>] [--suites-out <path>]
    [--misses --failed-suites <a,b,...> [--misses-out <path>]]
```

- **The declaration** is the tree's `design/affected.yaml`, in
  the routes subset shape: `test_roots`, `full_triggers` (paths
  whose change selects the whole suite), `always_run` (tests
  whose verdict depends on the tree as a whole), `no_tests`
  (words and generated surfaces), `e2e` patterns, `guards`
  (each guard's name mapped to the inputs that can stale it),
  and the door keying (issue #1563): `suites` (a test root's
  stated door/job addresses), `paths` (path patterns keyed to
  addresses) and `always_suites` (suites the PR selection
  unions whole). No declaration: the test roots are discovered
  on disk and the standing defaults stand. A declaration that
  cannot be read is refused in plain words, never silently
  defaulted past, and a keying address the routes map does
  not carry is refused the same way.
- **The scope** is the tree's own tests: discovery does not
  claim a `tests` directory inside a nested tree — a subtree
  carrying its own project marks (its own `pyproject.toml` or
  its own `design/` directory) that is not one of the tree's
  packages or the tree root itself. A staged copy of another
  project (a benchmark subject's `tree/`) has its own suite,
  run in its own context; the selection names every nested
  tree it passed over, so the scope stands on its face
  (issue #914).
- **The derivation** is the tree's own import graph: a changed
  module selects the tests that reach it through the graph,
  transitively, and every selected test is named with its
  derivation — the changed file and the import chain reaching
  it — so the selection can be judged, not trusted.
- **The door keying** (issue #1563) answers where the graph
  is silent. Suites are keyed by door/job from the routes
  map: a suite's key is the door(s) `design/routes.yaml`
  joins to its system (its package), derived from the map,
  or the declaration's stated `suites:` addresses where the
  tree states them — each address checked against the map at
  the read, a `door.job` the map does not carry refused. A
  changed file no test imports keys to its doors — by the
  declaration's `paths:` patterns, by its package, by its
  suite — and selects those doors' suites whole: a baseline,
  a rules file or an unimported module earns its door's
  suite instead of the corpus. The root suite keys to no
  door: the map declares it doorless, a verdict on the whole
  tree, and a tree carries it as an `always_suites` entry
  when it wants that verdict on every PR.
- **The safe default:** a full trigger, an unmapped path, or
  a code change no test imports and no door keys selects the
  whole suite; a new module with no test must not pass by
  running nothing. Words-only changes select nothing of
  their own.
- **The modes** mirror the placeholder's: `--pr` unions the
  always-run set, `--run` runs the selection in the suites'
  own shape — grouped by test root, one fresh unittest child
  per suite directory with that directory on the child's
  path, so a selected test imports exactly as it does in its
  own suite (issue #914) — `--guard`/`--guards` answer the guard gates, `--e2e-needed`
  the e2e gate, and `--emit-ci` writes the generated GitHub
  Actions workflow (the affected job plus one gated job per
  declared guard) an adopter's CI runs instead of a copied
  selector.
- **The run plan** (issue #1563) is the spec the selection
  serves: a pull request runs its partial selection only;
  the full corpus runs on the default branch. The `--pr`
  output states the plan at suite grain — the suites that
  run, the always-run suites named apart — and its
  **precision figure**: the selected suites that touch the
  change (by the pure import reach, kept as the yardstick)
  against the touched suites the plan covers, printed as
  counts in the same bounded lines, so the plan's aim is
  measured on its face. `--suites-out <path>` writes the
  plan's suite directories for a board run to execute —
  this repo's own CI runs exactly that list through its
  aggregated suite runner, so the subset is the ordinary
  path. On the branch, the full run is a **completion
  loop**: a merge landing while a full run runs neither
  interrupts it nor queues its own run — when the run
  completes, it runs once more against the latest head if
  merges landed under it, and not otherwise; at most one
  in flight, at most one owed. And when a full run fails a
  suite the merged range's selection never ran, the miss
  is named a **selection defect** against the keying:
  `--misses --base <last full head> --failed-suites <dirs>`
  reads the range's selection and names the misses, and
  the board files them against the map, not against the
  change that landed — the loop that keeps the keying
  honest.
- **Standing verdicts** (issue #1652): the tests context
  consumes the selection as its verdict source, and a
  verdict already standing is not re-earned. On a pull
  request this repo's CI reads the composed head before
  the install chain: a commit's verdict stands when a
  settled green `tests` run names the commit itself, when
  its tree is byte-identical to a commit whose verdict
  stands (the byte-identical re-push runs nothing again),
  or when it is a clean composition — a merge introducing
  no content of its own, every path standing exactly as
  one of its two parents held it — of two parents whose
  verdicts stand, read to a bounded depth. A merge-up of
  two settled-green parents is the standing specimen: the
  head carries no content a parent's round did not judge,
  so the context reports in the trivial form (issue
  #1416), the standing sentence on its face, and no suite
  re-runs. Any read that cannot settle the question — a
  parent unjudged, a merge carrying content of its own
  (a spliced resolution is new content, and a side taken
  whole is a composition the parents' verdicts do not
  document), a history past the bounded read — closes the
  road and the selection runs exactly as before: the
  failure mode is a duplicate run, never a missed
  verdict. The full corpus on the default branch is
  untouched — a landing's verdict is earned on main,
  under the completion loop.
- **The generated workflow carries its provenance:** every
  job it emits installs the latest published gameright at
  run time, names the build it resolved on its face, and
  asks that build whether it carries the selection command
  before running it. A build predating the command stands
  the job down named and green — the installed build, the
  missing command, and the reason on the job's face — and
  the job activates itself on the first run whose installed
  release carries the command (issue #901).

## Caption correspondence: `gameright prove caption-correspondence`

Exhaustive rendered-vs-stated text equality over a built
artefact (issue #640). Where the checks above judge a tree,
this one judges a *built surface*: every card the artefact's
card texts name must be presented, exactly once, with
equal text — over the whole population, never a sample. The
gap it closes is the sampled correspondence read: a defect
whose shape is runs (86 blank cards in a row) is invisible to
a sample, and was found in practice by a human count one full
pass late (234 of 384 presented cards blank at one stop of
the theoviralogy Session 8 pair-15 screening).

```
gameright prove caption-correspondence --artefact <file-or-dir> --card-texts <file.json> [--card-attr data-card] [--population]
```

- The artefact is one HTML file, or a directory whose
  `.html` files are all read. A *card* is an element carrying
  the card attribute (`--card-attr`, default `data-card`):
  the attribute's value is the card's identity, and its
  rendered text — its subtree's text, script and style
  subtrees excluded, block boundaries read as word
  boundaries — is what the card presents.
- The card-texts file is JSON: a list of
  `{"card": <id>, "text": <text>}` entries, the artefact's
  own record of what each card is stated to say.
- Equality is judged on the whitespace-collapsed form of
  both sides (rendering collapses whitespace; nothing else
  is normalized — case and punctuation are the text).
- Every mismatch is reported with its card identity, in five
  shapes: `blank` (stated text non-empty, presented
  text empty), `mismatch` (both texts shown), `unpresented`
  (stated, never presented), `unstated` (presented
  with no stated text — judged only under `--population`,
  which joins the presented cards to the population) and
  `duplicate` (an identity standing more than once on either
  side). Any mismatch fails the gate.
- A run that examined no cards is INFO, never a vacuous
  pass; an input the caller named that cannot be read or
  parsed is refused in plain words as a FAIL.

A build pipeline runs it — with `--population` — as a
shipping gate before any review pass is convened: a build
with any blank or mismatched presented card does not reach
the reviewers. It is a standalone command, not an umbrella
selection: its trigger is the build, not a diff, and its
failures carry no drift / claim / stale class.

## Triaging a red umbrella: `gameright prove triage`

The speciation of a red umbrella, performed as machinery
(issue #728; the retired triage-prove-failures skill's
protocol). Triage runs the umbrella the way the failure
arrived (`--range`, `--gates` and `--timeout` as the
umbrella's own), reads each failing check's own lines,
and names every failure's species over a closed four:

```
gameright prove triage --range origin/main...HEAD --root ~/path/to/game-repo
```

- **Real defect** — the check names something the change
  set itself broke: a contract the code violates, a doc
  claim its own record contradicts, drift the diff
  introduced. A failed or unrunnable prove case speciates
  here too, as does a size check's stray (a placement
  error, never baselined) and a size failure with no
  baseline standing to bank against. The remedy is the
  change set's fix; no banking, regeneration, or ruleset
  edit answers it.
- **Baseline banking** — a size check (file-cap,
  docs-size, script-cap) whose ratchet moved, stated
  by its rows: stale entries bank on a plain re-save
  through the owning check's own `--save-baseline`; new
  and grown debt is unbaselined — pay it down, or bank it
  only as a deliberate raise with `--allow-raise` and
  `--raise-issue` recorded on the entry. A baseline JSON
  is never edited by hand.
- **Stale generated surface** — catalogs names a
  `generated/` file stale against the registry. The
  remedy is regeneration with the owning command, never a
  hand edit and never a hand merge; on a branch, on the
  merged tree.
- **Registry divergence** — the tree's generated catalog
  states commands the running build's registry does
  not carry: the running build lags the tree's registry,
  so its catalogs verdict cannot judge the change set.
  The remedy is the tree build's reproduction — its
  verdict judges (the prove job's registry-divergence
  fallback performs it in CI); if the tree build fails
  too, it is not divergence, and its own lines reclassify.
  The surfaces are never regenerated with the lagging
  build, which would stamp them with the smaller registry.

A failure no tell names is reported **indeterminate**,
its lines carried verbatim and no remedy invented.
Triage performs no remedy itself: the remedies are the
owning surfaces' acts, and the report closes with the
discipline the skill carried — a red prove is never
answered by disabling a check, widening a ruleset trigger,
weakening a cap, or banking a raise without its record,
and the close-out is a whole-umbrella re-run. The verdict
mirrors the umbrella's: FAIL while any failure stands
speciated, the umbrella's own status when there is
nothing to speciate.

## The prove cases: `design/prove_cases.yaml`

The ruleset tunes the built-in checks; the *cases* are the
tree's own (issue #545 — the prove programme). A tree declares
its cases in `design/prove_cases.yaml`, a sibling of the
ruleset written in the same routes-subset YAML and held to
the same refusal discipline: a declaration the format cannot
carry is refused in plain words before anything is read from
it, never partially applied and never silently replaced by a
default. A case's name is one word — letters, digits, hyphens
(`guard-action-lands`, `boot-clean`): a kind rides inside the
word (`shot-pause`), never across a colon, because the
declaration grammar reads a colon as the split between a key
and its value. Each case names:

- `covers: [areas]` — the `design/code-map.md` systems-table
  areas the case stands for. An area the code map does not
  declare is a refusal, not a finding: the declaration and
  the map disagree about the tree's own vocabulary. The
  areas are also a route (the reached set, below): a change
  set carrying a path inside an area selects every case
  covering that area, beside the cases' own routes.
- `when: [patterns]` — the case's route: fnmatch patterns
  over the tree's paths, `*` spanning folders. `when: ["*"]`
  is the always class: it fires on every change set, the
  empty one included. A case with no route at all is not a
  refusal — it is a coverage finding (below).
- `when_status: [D, R]` — git-status triggers for changes no
  path pattern can name: `D` a deletion, `R` a rename.
- `run:` — what runs: either the name of a registered prove
  check (`catalogs`, `contracts`, …) or the project's own
  command line. A bare word naming neither is refused.
- `judge:` — how the run is judged, from a closed vocabulary:
  `exit` (the exit code alone), `result` (the command's own
  RESULT verdict), `expect` (lines the output must or must
  not carry, via `expect_present:` / `expect_absent:`), and
  `shot` (a shot flow, named by `flow:`; the flow runs
  through the shot machinery and its marks, its frames and
  the states it stands for are the evidence).
- `why:` — the claim the case proves, in the tree's own
  words.
- `classes: [...]` — the failure classes (above) a failure
  of this case carries.
- `enabled: false`, or `skip:` with its reason — the never
  classes. A skip without a reason is refused: an unexplained
  skip is exactly the hole coverage exists to name.

Declaration order is run order.

Not every case is declared. A tree's shot flows are a
registry it already maintains, so each flow on disk
(`tools/data/shot-flows/*.json`, the states file aside)
derives a case of its own: `shot-<flow>`, judged by shot
over that flow, routed on the flow's own definition file
(issue #545, slice S4). A derived case covers no code-map
area — which area a flow belongs to is what derivation
cannot know — so it earns no area credit until a
declaration says so; its states count toward the
shot-states zero like any shot case's. The declaration
composes with derivation by identity: declaring a case
named `shot-<flow>` replaces the derived one wholesale —
its covers, its route, its classes — and declaring it
with `skip:` and a reason is how a tree stands a derived
case down. A declared case naming the same flow under a
different name is the tree's own addition, not an
override: both stand, and the routing table marks the
derived one DERIVED so the doubling is on the face.
Derivation reads the flow files' existence, never their
contents — a flow that cannot run derives a case whose
run answers UNRUNNABLE with the reason.

Two reads ship with the declaration; neither runs anything:

- `gameright prove cases` — the routing table as a view:
  every case in the universe — declared, and derived as
  above — with its areas, its route, its judge and what
  runs, skips and disables named as such.
- `gameright prove coverage` — the universe counted
  against the tree and its verdict ledger (below): per
  code-map area the live, skipped and disabled cases
  standing for it; the uncovered areas; the unrouted cases
  (no route that can fire in this tree); the unproved cases;
  the judge kinds in use; and the shot states. Full
  coverage is four zeros — uncovered areas, unrouted cases,
  unproved cases, unreached shot states without a reason —
  and this read counts all four. The shot states are the
  ones the tree declares in its shot-state sources
  (`tools/data/shot-flows/states.json`): a state counts
  reached when a proved shot case's flow stands for it,
  skipped when a reason is recorded for it (the states
  file's `ignore` entry, or the skip of a case whose flow
  stands for it), and unreached otherwise, named with the
  file that declares it. A tree with no declaration, or no
  readable code map, gets an unverified INFO — never a
  vacuous full-coverage claim.

## Running the cases: the runner and the verdict ledger

The umbrella runs the cases beside the built-in checks
(issue #545, slice S2). Over the same change set it selects
the built-ins from, a case is selected by its own route — a
`when` pattern matching a changed path, or a `when_status`
trigger the change set carries — by the always class (a
route carrying the bare `*`), or by the reached set (issue
#747): the tree's code map says which area each path in the
tree belongs to, so the change set's paths name their
areas, and every case covering a reached area is selected
beside the routed ones. The map's coverage is its own —
a listed file, or a folder tick claiming every path under
it — read exactly, never by spelling tolerance, and by
path rather than by existence: a deleted file's path still
names its area, and the cases standing for the area a
change removed code from are exactly the ones the change
must answer to. A tree with no readable code map reaches
nothing; the map's own check names that defect on its own
surface. The selected cases run
after the checks, in declaration order, with `exclusive`
cases serialized last. One named case also runs alone,
whatever the change set selects:

```bash
gameright prove prove --case <id>
```

That single-case form is the Verify discipline's tool: the
cheapest check that would fail, one corrective edit, one
rerun — not a whole umbrella pass.

A case's `run` executes as declared: a project command line
runs without a shell in the tree root, stdin closed; a
registered check name invokes that check with the
umbrella's own arguments. The case's judge kind reads the
evidence — `exit` (the exit code, or a check's status),
`result` (the run's own RESULT line, or a check's status),
`expect` (the named lines present or absent in the output).
A run that cannot start — a command that does not exist, a
timeout, a check that answers without judging — is
UNRUNNABLE, its own verdict class: never a pass, never a
silent skip. A skipped or disabled case whose route fires
is recorded as skipped with its reason and does not run.
A shot-judged case runs its named flow through the shot
toolset's case-runner adapter (issue #545, slice S3): the
verdict is the flow run's own — clean, failed on its error
lines or its frames, or UNRUNNABLE when the flow cannot
run (not found, unreadable, misshapen, or no Godot to run
it). A flow whose declared covers names a state the tree's
shot states do not declare fails on its face, before any
launch. Nothing about the shot protocol or the flow format
changes: the adapter is a caller of the shot machinery,
not a second flow system.

Two more pieces of the run discipline stand over the
outcomes (issue #747, the borrowable core of Atlas ADE's
test stage). A failed case is rerun once, identically —
the same case, the same fingerprint, the same tree — and
a pass on the rerun is the recorded outcome, marked
**flaky** on its row and on the run's face: the case did
not pass clean, and the record says so rather than
dressing the rerun as a first-try pass. A failure that
stands the rerun is probed against the change set's base
— the merge-base of an `A...B` range, `A` of an `A..B`
range, `HEAD` for the working tree — in a scratch
worktree checkout the umbrella makes for the probe and
removes after it: a failure there too is red on main,
marked on its row and **carried** by the run — counted
apart (`cases_carried`), never in the run's failure tally
and never in its failure classes — because the change did
not make it and is not taxed with it. The row's verdict
stands FAIL: the case is red, and the record does not
pretend otherwise. A probe that cannot be taken — no
resolvable base, a case that cannot be fingerprinted or
started there — carries nothing: the failure stands
taxed, exactly as it did before the discipline.

Every outcome is appended to the tree's verdict ledger,
`design/prove-ledger.jsonl` — one JSON row per outcome
naming the case, the verdict, the judge kind, the judging
install (the same stamp the judging-installs gate puts on
every prove verdict; the runner refuses before anything
runs when no judge can be named), the instant, and the
judge's evidence line. A row also names the case's origin
— declared, or derived — and, on a failure, the failure
classes the verdict carried: the classes ride on the
verdict itself (issue #545, slice S4), so coverage's
standing-fail reason names them from the record and the
umbrella's `failed_classes` aggregate joins them beside
the ruleset checks' own. Since the run discipline landed
a row also carries its mark, where the discipline made
one — flaky or red-on-main; rows written before it carry
no mark and read as unmarked. Each row also carries the case's
**fingerprint**: a hash over its declaration, the bytes of
its inputs (the files its `when` patterns match — or the
whole tree, for a case with no path patterns), and its
judge kind and parameters. A shot case's inputs always
include its flow's definition file, whatever its route
matches: the flow's bytes determine the states it stands
for, so a flow edit stales its verdict. That fingerprint is what makes
coverage's third zero a measurement instead of a claim:
`prove coverage` recomputes each live case's fingerprint
and counts the case unproved unless a PASS verdict stands
in the ledger over the fingerprint it has now — a case
that never ran, whose inputs moved since its last verdict
(stale, and named stale), or whose standing verdict is a
failure is unproved, with the reason printed. The ledger
is append-only and machine-written; a line the reader
cannot use refuses the coverage read in plain words rather
than judging cases against a partial record.

## Armed strings in commit messages: `gameright prove message-scan`

A commit message is a public surface with one armed reader:
the CI host reads the head commit's message for skip
directives — the bracketed verb/target forms and the checks
trailer — and suppresses every workflow run when one stands
there, while the suppressed state reads green. The directive
is an unauthenticated off-switch that travels in ordinary
prose, so `message-scan` (issue #839) refuses it before the
history lands or publishes, alongside whatever private
strings an adopter's own history must not carry. It is the
coupled form of DepthDriver's local `tools/message_scan.py`.

The check judges the commit messages of a git range, and the
verdict is named per commit: each commit in the range reads
PASS, or FAIL with the refused classes it carries named
beneath it. With `--range` unnamed, the head commit alone is
judged — the pre-PR gate shape, since the armed reader reads
exactly that message; a PR range (`origin/main...HEAD`)
judges the whole change, and the same command judges a
landing range. An empty range is an INFO, never a vacuous
pass, and a range git cannot read refuses in plain words.

A refused class is a name plus what it matches: needles,
substrings matched case-insensitively, and line patterns for
the forms that only count standing as a line. The built-in
registry carries the CI-skip directive in its bracketed and
trailer forms. An adopter adds its own classes in
`design/message-scan.toml`:

```toml
include_defaults = true        # optional; the built-ins judge

[[class]]
name = "the freeze word"
needles = [["fr", "eeze"]]
line_patterns = ["^signed-off-by:"]
```

A needle given as a list is joined from its fragments at
load, so a public tree can carry a class without the literal
ever standing in it; a needle given as a string stands as
written, for configs an adopter keeps private. Setting
`include_defaults = false` leaves only the adopter's own
classes judging. A malformed config — a class with no name,
a needle of no usable shape, a pattern that does not
compile — refuses in plain words and judges nothing: a
partial armed list silently at work is worse than no
verdict, and a `--config` naming a file that cannot be read
refuses the same way.

The refused strings are never written literally in the
check, its tests, these docs, or its output: the built-in
needles are assembled at runtime from fragments, a hit names
its class only — never the string — and a carrying commit
subject is quoted redacted, its refused spans replaced by
their class names, so the report does not become a fresh
carrier of the string it names.

## Banned words in hand text: `gameright prove word-ban`

A banned word family is a ruling about text, and text is
where it recurs: a scrub sweeps once, and the word lives on
in the surrounding prose new work copies, so it re-enters
until something stands watch. `word-ban` (issue #1900) is
that watch — a census of the tree's hand text against the
banned classes the tree declares, in the same class form
`message-scan` carries for commit messages.

The classes stand in `design/word-ban.toml`:

```toml
excludes = ["design/baseline-records/*", "CHANGELOG.md"]

[[class]]
name = "the banned word family"
needles = [["den", "ominat"]]
reports = ["packages/*/tests/*", "docs/signal.md"]
```

A needle is a literal, or a list of fragments joined at
load, so a public tree carries a class without the literal
ever standing in it. The census reads the tree's hand text
whole — a file that does not decode as UTF-8 is not text
and is counted as skipped — and judges it in three
terrains, stated on the check's own face:

- **Judged** text fails on an occurrence. A class with no
  `judges` patterns judges every in-scope path outside its
  reported ground; with patterns, only the paths they name.
- **Reported** ground (a class's `reports`) is terrain a
  standing card owns: censused and printed under that
  ground, never failing here — this tree reports the
  packages' tests and `docs/signal.md`, GR #1841's ground.
- **Excluded** ground (the config's `excludes`) is never
  read: banked baseline records (data the derivation
  banks, not prose — a hand cure would falsify them),
  shipped changelog history, benchmark records and subject
  trees, and generated surfaces, which are derived content
  judged at their sources.

A hit names its class and its file only — never the string,
never the carrying line — and the refused strings are never
written literally in the check, its tests, these docs, or
its output. A tree declaring no classes stands INFO, never
a vacuous pass, and a malformed config refuses in plain
words and judges nothing. Under the umbrella the check is
selected by any non-empty change set: it censuses the
standing text, not the diff, because any change can carry
a banned word in.

## Language-version floors: `gameright prove floor-check`

A floor is a promise a tree makes in its own declarations —
`requires-python` in a pyproject, the feature version in a
project.godot — and `floor-check` (issue #843) judges whether
the tree's surfaces honor it. It is the coupled form of
DepthDriver's local `tools/floor_check.py`. PR CI habitually
runs the newest interpreter only, so a call the floor does
not have passes every PR gate and fails a day later on the
floor leg or the nightly; this is the PR-time gate that
names it, per surface:

- **python** — every .py file is parsed on its governing
  floor's grammar (the nearest declaring pyproject wins: the
  root's floor for the root's files, a package's for its own)
  and scanned for the catalogued stdlib names and kwargs
  added after that floor. A name is a violation only when
  its version stands *above* the floor judging it — the
  floor's own stdlib is its own.
- **ci** — the workflow files' version pins: a
  `python-version` below the tree's *lowest* declared Python
  floor verifies nothing the tree declares, and a Godot pin
  below the lowest declared Godot floor runs an engine the
  tree does not declare. Versions between the lowest and
  highest floors are the tree's own matrix business — a
  floor leg is deliberate, and the check does not
  second-guess it.
- **godot** — a project.godot's `config/features` declares
  the floor for its subtree; GDScript carries no grammar a
  stdlib parser can hold against a floor, so the surface's
  judged content is its pins, and the floor itself is
  reported.

A pyproject whose `requires-python` stands but names no
`>=` floor is named as a declaration that cannot be honored
as read. A tree declaring no floor anywhere stands INFO —
nothing judged, never a vacuous pass. The check stands in
the prove umbrella (selected by a .py change, a declaration
change, or a workflow change) and, for a tree declaring a
floor, as a generated job from `setup ci`. It reads only;
over MCP it classifies as a **read**.

## The delta-scoped re-gate: `gameright prove re-gate`

A seat proves its branch, main moves, and the seat
re-proves — historically the whole branch, every
time, though most of the range never changed.
`gameright prove re-gate` (issue #1480) scopes the
re-gate to what actually moved. The point is named
by `--since`, or read from the marker the previous
green re-gate left at `gameright-regates.json`
beside the tree's git dir; neither standing is a
refusal naming the remedy, never a silent full
re-prove. `--main` names the main-side ref,
default `origin/main`.

The marker carries two points — the last-gated
head and the main point it was gated against — and
with both standing, the delta since the marker
separates (issue #1544) into the branch's own
advance, main's advance, and the intersection: the
paths main's advance shares with the branch's own
change, with the gate-sensitive shared surfaces —
the changelog fragments under
`changelog/unreleased/` and the growth ledgers
(`design/baseline-growth.json`,
`design/baseline-growth.d/`) — counted as
intersecting whenever main's advance touches them.
Base-side material is the base's own, judged at its
landing; the delta judgment never reads it as the
branch's change. A delta that is main-side only
and disjoint — the merge-up that touched nothing
the branch changed and no shared surface — needs
no run: the marker's verdict carries, the marker
advances to the new head and main point, and the
re-gate answers in seconds. (The byte-identical
delta is this carry's degenerate case.) Any other
delta is judged over the branch-side span
`<main>...HEAD` — the same span the PR-range check
reads, so a post-marker cure's changelog entry is
neither demanded nor forbidden by a second span
definition — with the umbrella's selection scoped
to the branch's own advance plus the intersection,
and the run's face naming the counts and any shared
surface hit. A span that cannot be separated — a
marker with no main point, a main point the
current main does not descend from, a main not yet
merged into HEAD — falls back to the union range
`<since>...HEAD` for that run, named as the
fallback it is; a green verdict writes the main
point the next run separates against.

The verdict itself is not weakened or
re-implemented: it is `prove prove`, the umbrella's
own diff-driven selection, always-run set and safe
defaults untouched. The marker advances to HEAD
only on a green verdict — a red one leaves it
standing, so the next re-gate re-covers the
unproven span — and a marker that cannot be
written after a green run keeps the PASS and says
so. Over MCP it classifies as a **read**.
