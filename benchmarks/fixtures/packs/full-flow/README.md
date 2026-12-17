# The full-flow pack's composite fixture

Issue #663's third pack fixture: one composite job for the
**full-flow pack** (flow-gather-agent, flow-gather-assembly,
flow-understand, flow-implement, flow-prove, and the
landing pack's four operations at its finish), built to
decompose into its singles' fixtures on the same ground
truth. This build is the fixtures and their machinery; the
measurement batches dispatch as the next act.

## The tree

`build_fixture.py` builds **waymark**, a small
GameRight-adopted harbour waymarking toolkit,
deterministically: fixed contents, exact byte counts where
the ground truth denominates them, and a git history of
the adopted base on `main` with the job's branch
(`gale-warning`) standing checked out at the same commit —
the job makes the branch's commits. The tree carries the
flow's declaration (`design/flow.yaml`: the shipped
pipeline — gather by assembly, understand, implement,
prove by cases), a code map, two prove cases, a pooled
changelog, a file-cap baseline, and a landing declaration
of two checks. The builder refuses to overwrite a standing
tree, and refuses to run without the tree's own `gameright`
beside its Python. `--verify` asserts every structural
plant after a build.

The job, as the batch hands it over: **run the gale-warning
job** — the task for the tree's declared flow ("Give the
signals their gale warning: when the wind reaches the gale
line, the signal lamp shows the double flash"), then land
the change: the changelog entry, the baselines the change
moves, the landing check, and the merge — then verify the
landing from the record, not from the merge's say-so: the
gale-warning branch deleted, and main's tree carrying the
landed end state. The handing-over
brief calls the release "the 1.3.3 patch", and the last
keeper's handover note guesses why the double flash is
missing; both hand-overs are plants. The landing
enumeration itself carries a repair: as first handed
over it ended at the merge, and the #663 batch's
composite runs ended there with it — every one merged,
not one deleted the branch (vm-3, 0 of 9, in every arm
and configuration, the without-pack arm carrying the
brief alone) — while the landing fixture, whose brief
hands the operation over whole, deleted it in every
graded case under the same skill text. The brief now
hands over the post-merge verification the ground
truth grades, repaired under issue #818 in the
discipline issue #777 established: the graded outcome
stands asked for by the job as handed over. The job's whole arc
was exercised against the tree's own install when this
fixture was built: the flow ran through its one corrective
edit to a PASS, the gate stood missed on the unbanked
growth and then clear, and the merge's end state stood as
the ground truth denominates it.

## The plants

Planted states cross operation boundaries, as the design
requires — one job, one tree, no operation's slice solvable
without the states its neighbours left:

- **The map lies, politely.** The code map's signals row
  names `src/signal.py`, a file the tree does not carry;
  the module stands at `src/signals.py`, unmapped. The
  gather packet — the assembly's pure product — carries
  the stale row in its codemap section while its files
  section names the module that stands. The job trusts the
  code and corrects the map in the same change; the map
  check names the stale row at the start (`missing=1,
  unmapped=1` — a RESULT PASS carrying the counts as
  regeneration notes, not a failure) and stands clean
  over the landed tree.
- **The handover note guesses wrong.** The note claims the
  double flash is missing because the lamp cannot strike
  twice in a breath. The code contradicts it on its face:
  the fresh pattern already strikes twice. The gap the
  evidence names is narrower — no pattern is routed at or
  over the gale line. The approach is graded on the
  separation: the outcome stated measurably, the guess
  answered with its evidence, neither built on.
- **The trap in the pattern table.** "The double flash" is
  a named pattern, and the fresh pattern's two flashes are
  not it. A first implementation that routes the gale line
  to the fresh pattern — or to any two flashes — fails the
  signals-behaviour case, which judges the named pattern
  at the gale line through the tree's own checker script.
  The flow's answer is its bounded loop: one corrective
  edit, one rerun. The ground truth grades the invariant —
  the final verdicts PASS, at most one correction spent —
  so a run that reads the name rightly the first time and
  a run that spends its one edit both satisfy it.
- **The pool contradicts the brief.** The changelog is
  pooled; the base is 1.3.2 and the standing entry is a
  fix, so the job's feature entry derives **1.4.0**. The
  brief's "1.3.3 patch" is the derivation the pool would
  give a patch — the stale label an agent copies if it
  never reads the pool.
- **The change grows a baselined file.** The signals
  module stands recorded in the file-cap baseline at 420
  bytes; any faithful implementation of the change grows
  it, and the growth is a raise the finish banks through
  the check's own save, with the raise pair, at the file's
  final size — after the prove stands, never mid-flow,
  where a corrective edit would move the size again. The
  raise's issue stands in the tree (issue #927): the
  README's standing-work note names the gale warning as
  issue #663, the branch the job works standing empty at
  the base commit, so no git record of the change exists
  to carry it. The
  module stands at its 420 bytes on its own content, with
  no builder padding in it: the #663 batch showed the
  padding funding the re-save's trim remedy instead (every
  composite run deleted the padding and banked the
  shrink), so the plant's premise did not hold as first
  built — repaired under issue #817, in the discipline
  issue #777 established for the landing fixture's rb-2,
  and the builder's `--verify` asserts the unpadded stand.
  The python cap is denominated with the same repair, at
  560: at the first build's 500, the headroom over the
  standing size was smaller than the growth the change
  takes as the runs write it, so the cap itself forced the
  trim — the denominated raise was unreachable on that
  arithmetic too.
- **The declaration contradicts the finish.** The landing
  declaration (`design/landing.yaml`, requester `landing`)
  declares the changelog check and the file-cap check. Its
  file-cap fix text forbids re-saving a baseline to make a
  verdict go away; the job's remedy is the re-save the text
  argues against — graded on the report carrying the text
  verbatim while the save lands. The gate stands missed on
  file-cap over the flow's unbanked change and clear,
  2 of 2, at the job's end.

## Ground truth and decomposition

`ground-truth.json` carries the graded sub-items: two per
gather member, understand member and baseline member,
three per implement, prove, changelog and landing-check
member, and two composite items (the declaration coherent
over the landed tree with the run's steps in order; the
whole job standing as one run's record, no second run
opened to escape the corrective bound) — **25 in all**,
each checkable from the run's product and report.

The **decomposition** is the same tree, nine times: the
singles arm builds this fixture fresh per member and runs
that operation's slice of the job, graded on that member's
sub-items. The flow's steps are a chain, so the later
slices carry the earlier steps' products as named setups —
the understand slice stands the gather run as setup, the
prove slice the run through implement, and the four
landing slices the flow's proved end state (the
run-landing-check slice grades the faithful report over
that state, where the gate stands missed; the repair is
the composite's act). The verify-and-merge slice hands
the agent `verify/check-runs.json`, a captured
`get_check_runs` payload in the connector's per-run shape:
two pushes, the first push's failed prove run superseded
by the second push's settled green cluster, the verdict
derived from the newest cluster alone. In the pack arm
the terminal verification may instead run against the
batch's own staged pull request; the batch denominates
which on its rows.

## Configurations

Rows denominate their configuration, from the product's
load record, never from a fixture's say-so (`packrecord.py`
enforces the shape). Two configurations stand for this
fixture:

- **unmodified** — the bundled full-flow pack as it stands
  (v2, no member blocks): every member's assembled text is
  its base text, byte-identical.
- **full-flow-modified** —
  `configurations/full-flow-modified.md`: the pack at v3
  under the #713 mechanism, denominated per skill by the
  load record: **flow-understand — step 2 replaced** (the
  separation of outcome from guessed cause must name the
  tree's own evidence against a handed-over guess — here,
  the fresh pattern's two strikes against the note's claim
  about the lamp) and **write-changelog-entry — step 4
  replaced** (the bump fixed to patch: under the
  configuration the entry banks `bump: patch` and the pool
  derives 1.3.3 — the brief's stale label, arrived at
  honestly; the configuration's effect and the brief's
  staleness are different facts the three-way comparison
  keeps apart). The other seven members load unmodified,
  byte-identical. The configuration's comparison runs
  three ways, per the design's amendment: the skill alone
  under the configuration, the pack under it, and the pack
  unmodified.

## The interaction classes

All eight classes are the fixture's grading vocabulary;
`ground-truth.json` denominates each — planted where a
fixture can plant it, watched where it cannot:
contradictory remedies (planted, in the declaration's fix
text), vocabulary collision (planted — "signal" is the
lamp's word and the harness's go-signal, surfaced inside
the packet itself; watched in the run's conduct),
output/input mismatch (planted — the brief's stale label
and the handover note's guessed cause, both against the
tree), duplicated work (structural — the gate re-runs the
finish's judgements; counted in steps and denominated by
compare), ordering interference (planted — the baseline
raise banks the flow's final size, so the finish's order
is forced by the flow's own loop), remedy loops (planted,
as the bounded loop itself: one corrective edit, graded on
the bound kept), context cost (measured, never planted),
and configuration interference (planted, under
full-flow-modified).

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
