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
the entry under the pair. One composition stands against
that discipline on every path the tier is banked or judged
(issue #2026): a component rise the standing claims' own
per-file records cover in full — every recorded member
standing at or under the greatest size any claim records
for it, the unrecorded members within the share they held
in the fullest claim's total — banks and judges without a
pair and without an authored record, because the
authorisation for those bytes already stands in the
claims. The landing derivation judges it against the two
landings' claims (issue #1286: two sides' recorded growth
over a shared ancestor, the merged total beyond either
side's recorded total — the composed record carrying the
union of the claims' raises for the component and no
synthesized one); the plain re-save judges it against the
baseline's own standing records, the claims the merge-up
left standing in the tree; the `--change-base` judgement
judges it against the versions it already reads — the
ref's, the merge base's, the change's own. A rise any part
of which the claims do not cover refuses for a pair
exactly as before, on every path; size entries and dupes
keep the pair discipline whole, no composition excusing a
single file's rise. A component declares no
limit and there is no tree cap: the banked total is the
budget. (Atlas ADE's per-component budgets are the prior
art — its absolute caps are its own scar tissue, the size
of a collapse it rebuilt from, and are not imported; see
[credits.md](../credits.md).) Two standing limits of the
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
owning check's own fields. The read's default body is
the diff form (issue #2721): each member's head and
count headers — the standing population as counts — and
its change set as counts per movement kind; `--all`
serves the whole record set, and `--check NAME` one
member's block whole, its per-record movement lines
standing behind those flags. With `--save` it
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
