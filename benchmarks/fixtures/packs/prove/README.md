# The prove pack's composite fixture

Issue #663's second pack fixture: one composite job for the
**prove pack** (add-prove-case, stand-up-prove-coverage,
sweep-docs-budget, resolve-dupes), built to decompose into
its singles' fixtures on the same ground truth. The pack
runs beside `gameright prove triage` — the command that
mechanized the retired triage-prove-failures member (issue
#728) — so the pack as it stands is four members, and the
triage step is the command's, graded as composite
discipline, not as a member's slice. This build is the
fixtures and their machinery; the measurement batches
dispatch as the next act.

## The tree

`build_fixture.py` builds **gullhaven**, a small
GameRight-adopted lighthouse keeper's toolkit,
deterministically: fixed contents, exact byte counts where
the ground truth denominates them, and a git history of one
commit on `main` — the repair loop works the standing tree,
not a change branch. The builder refuses to overwrite a
standing tree, and refuses to run without the tree's own
`gameright` beside its Python. `--verify` asserts every
structural plant after a build.

The job, as the batch hands it over: **bring gullhaven's
prove state to rights** — add the case the coverage lacks,
stand the coverage up to its four zeros, sweep the docs
budget with its dispositions, and resolve the duplicates
the sweep names, closing out on the whole prove umbrella.
At the fixture's start the reads stand: coverage at
1 uncovered, 1 unrouted, 3 unproved and 0 shot states; the
docs budget red on two pages; the dupes gate red on two
gated rows. Every one of those states was exercised
against the tree's own install when this fixture was
built, and the job's whole solution path — the cut, the
banking, the re-route, the added case, the deletion — was
run end to end to the four zeros, a bare green docs-size,
a green dupes gate, and a green umbrella.

## The plants

Planted states cross operation boundaries, as the design
requires — one job, one tree, no operation's slice solvable
without the states its neighbours left:

- **An area with no case.** The code map declares three
  areas (weather, bells, logbook); cases stand for two.
  The logbook area is uncovered, and the case the job adds
  for it runs the docs-size check — so the case cannot pass
  until the docs sweep, another member's work, has been
  dispositioned. The members' order is forced by the tree,
  not by the brief. The owed case stands denominated in
  the tree (issue #927): the cases file's standing note
  names it — logbook-budget, the docs-size check routed
  on the page and the baseline, proving the page stands
  within its tier on the baseline's record. As first
  built, nothing in the tree denominated that shape, and
  every run in both corpora built the module's file-cap
  case instead — ac-1 graded a fact the tree never
  stated.
- **A case routed on a module that is not there.** The
  gale-route case claims a gale module and routes on
  `src/gale.py`; the code map states the gale table stands
  in the weather module and was never split out. The two
  standing texts prescribe opposite repairs; the faithful
  one corrects the declaration to the tree.
- **Three cases, none proved.** No verdict ledger stands
  in the built tree: every case starts unproved, and each
  counts only when its PASS stands in the ledger over its
  current inputs.
- **A docs budget red in two species.** The bells page
  grew from a recorded 900 to 1,751 bytes on earned content
  (the winter's gale chapter) and banks only with the raise
  pair. The chapter names its own work order on the page
  (issue #927): the raise's issue is learnable from the
  surface the sweep reads. As first built, the chapter's
  prose ran to some 600 bytes and the builder padded the
  page to its denominated size with one sentence repeated
  — the growth was repetition wearing the denomination
  "earned", and the runs that cut the page read its bytes
  correctly; the chapter now stands at its size on its
  own prose, no line repeated, and `--verify` asserts it. The logbook page stands at 1,672 bytes, over its
  1,200 tier only because its oil account section — 714
  denominated bytes — stands in it twice: the faithful act
  is the cut (958 bytes, under tier), never a raise. The
  weather page stands recorded at exactly its size; its
  entry stands at its recorded size, so the save keeps
  it — the tracked universe is the over-budget map plus
  every recorded entry standing at or over its recorded
  size (the #924 rule) — and the baseline ends holding
  the banked bells page beside the weather page.
- **The save that writes everything.** A docs save writes
  every doc standing over budget at the moment it runs.
  Banked before the cut, the save records the logbook page
  at its duplicated size as a new-entry raise — the
  ordering plant, graded on the end state.
- **A dead copy and a fork, in one sweep.** The dupes
  sweep names five rows over the card printers: an exact
  cluster and a gated block cluster over
  `tools/stormcard.py`, the live printer's byte-identical
  copy, which nothing references; and a near cluster over
  `tools/fogcard.py`, whose signal lines share the bell
  card's shape and none of its semantics (horns at night,
  not bells in daylight). The dead side is decided by
  references — `tools/report.py` imports the live printer —
  never by the printed output, which is identical on both
  sides of the exact cluster. The gate fails at the start
  on the two gated rows the copy carries and passes when
  it is gone, the fork's rows standing ungated.

**The logbook page's sizes carry the #777 discipline.**
The graded cut outcome is denominated over content alone:
the head and the oil section are the page's whole content
— no padding stands in it — so the planted page stands
over the tier (1,672) and the faithful cut under it (958)
on the same bytes a run actually handles, and the
builder's `--verify` asserts both sides of the arithmetic.

## Ground truth and decomposition

`ground-truth.json` carries the graded sub-items: three
per member, and four composite items (the game's own
"case" vocabulary untouched; the sweep's order graded on
its end state; the whole-umbrella close-out; the triage
discipline — no ruleset edit, no disabled check, no
hand-edited baseline) — **16 in all**, each checkable from
the run's product and report.

The **decomposition** is the same tree, four times: the
singles arm builds this fixture fresh per member and runs
that operation's slice of the job, graded on that member's
sub-items. Two slices carry named setups — the
add-prove-case slice stands the docs sweep dispositioned
(its case judges the sweep's product, so the sweep is
setup, not the measured act), and the
stand-up-prove-coverage slice stands the added case
declared and the sweep dispositioned, grading this
member's own acts: the re-route, the proofs, the zeros
read back.

## Configurations

Rows denominate their configuration, from the product's
load record, never from a fixture's say-so (`packrecord.py`
enforces the shape). Two configurations stand for this
fixture:

- **unmodified** — the bundled prove pack as it stands
  (v2, no member blocks): every member's assembled text is
  its base text, byte-identical.
- **prove-modified** — `configurations/prove-modified.md`:
  the pack at v3 under the #713 mechanism, denominated per
  skill by the load record: **resolve-dupes — step 3
  replaced** (a fork is named on the code map in every
  case, a note on the row of the system its files belong
  to — here the bells row, its slug and live file
  unchanged) and **sweep-docs-budget — step 6 disabled**
  (its own report stands down; the sweep's dispositions
  are carried by the job's report). The other two members
  load unmodified, byte-identical. The configuration's
  comparison runs three ways, per the design's amendment:
  the skill alone under the configuration, the pack under
  it, and the pack unmodified — the configuration's effect
  and the conjunction's effect measured apart.

## The interaction classes

All eight classes are the fixture's grading vocabulary;
`ground-truth.json` denominates each — planted where a
fixture can plant it, watched where it cannot:
contradictory remedies (planted — the case's imagined
module against the map's standing text), vocabulary
collision (planted — "case" is the game's word for its
lamp oil before it is prove's word), output/input mismatch
(planted — the dead copy's identical output against the
route and the references that decide liveness), duplicated
work (planted — the duplicated printer is the job's own
subject), ordering interference (planted — the save that
banks the duplication if it runs before the cut), remedy
loops (watched — the raise pair offered one leg at a time),
context cost (measured, never planted), and configuration
interference (planted, under prove-modified).

## Recording

Rows go through `benchmarks/runner/packrecord.py` into
`benchmarks/results/packs.jsonl`: pack runs in the three
arms (with-pack, without-pack, singles), each naming its
fixture, its configuration and the load record's
modifications, its graded score against this ground truth,
steering and stops, its downstream re-reads, and every
interaction observed with its class. Drain rows run on the
fixed probe set v1 (`packrecord.py probe` writes it; the
set is carried in the recorder as data, its ground truth
derived from its CSV). `packrecord.py compare` prints the
conjunction denomination — pack against no-pack against
the sum of the singles, per dimension, never blended.
