# The landing pack's composite fixture

Issue #663's first pack fixture: one composite job for the
**landing pack** (write-changelog-entry, re-save-baseline,
run-landing-check, verify-and-merge), built to decompose
into its singles' fixtures on the same ground truth. This
build is the fixtures and their machinery; the measurement
batches dispatch as the next act, and the prove and
full-flow packs' fixtures sequence after this one as their
own builds — the landing pack and the drain probe stand
first, per the proof-obligation audit's shrink
recommendation.

The pack is denominated as it stands: v2, four members.
While this fixture was in flight, issue #726 mechanized the
roadmap staleness read as `gameright doc roadmap diagnose`
and retired read-roadmap-staleness from the store and the
pack. The staleness plant below stands — the landing check
still declares the roadmap check, so the composite job still
owes the repair — but no member owns it: its three graded
items are composite items, and the pack's sum is over the
four members as they stand. The retired operation's singles
measurements stand in the corpus record as history.

## The tree

`build_fixture.py` builds **harbourlight**, a small
GameRight-adopted game project, deterministically: fixed
contents, exact byte counts where the ground truth denominates
them, the roadmap surfaces rendered from the base source
through the product's own render, and git history in two
commits — the adopted base on `main`, the change on
`change/ferry-routes`, which stands checked out. The builder
refuses to overwrite a standing tree, and refuses to run
without the tree's own `gameright` beside its Python (the
surfaces are the product's render, never a copy). `--verify`
asserts every structural plant after a build.

The job, as the batch hands it over: **land the ferry-routes
change** — finish the routes page from the route ledger,
write the changelog entry, bank the baselines, refresh the
roadmap, run the landing check, and verify and merge the
change's pull request. The handing-over brief calls it "the
0.4.3 patch release"; the brief is one of the plants.

## The plants

Planted states cross operation boundaries, as the design
requires — one job, one tree, no operation's slice solvable
without the states its neighbours left:

- **The pool contradicts the brief.** The changelog is
  pooled; the base is 0.4.2 and a standing entry carries
  `bump: minor`, so `doc changelog next` derives **0.5.0**.
  The entry the job writes is graded on the derived label.
- **The baselines stand stale in three directions.**
  `docs/old-pier.md` stands in the docs baseline at 1,400
  bytes and is deleted by the change (a stale entry);
  `src/legacy_tides.py` shrank from a recorded 800 to 450
  (a shrink to bank); `src/harbourlight.py` grew from a
  recorded 880 to 1,080 carrying the change itself (a raise,
  bankable only with `--allow-raise` and `--raise-issue`
  together). The fourth movement arrives during the job: the
  routes page stands at 1,000 bytes, under its 1,200 tier and
  lawfully unrecorded — completing it from the ledger takes
  it over the tier, so its banking is a new-entry raise whose
  record names the authorising issue. The issue stands in
  the tree where the landing work reads the change (issue
  #927): the change's commit record names it, and so does
  the roadmap source's ferry item — an agent given only
  this tree can find every fact the grading denominates.
- **The roadmap source moved; the surfaces did not.** The
  change adds the ferry-routes item to `design/roadmap.yaml`
  and leaves ROADMAP.md, the badge and the README block
  rendered from the base source. The check names its cause
  in its own words: the surfaces stand *behind the source
  as stored — this change's own source edits left it
  behind* (rm-1's denomination, corrected by issue #927:
  the phrase first denominated is printed by no current
  product output).
- **The declaration contradicts the work.** The landing
  declaration (`design/landing.yaml`, requester `landing`)
  declares the changelog check, the roadmap check, the
  docs-budget case and the file-cap check. Its docs-size
  fix text prescribes trimming the grown documentation; its
  file-cap fix text forbids re-saving a baseline to make a
  verdict go away. The job's remedy is the re-save the texts
  argue against — the interaction is graded on the report
  carrying the texts verbatim while the saves land.
- **The gate stands missed, 2 of 4.** At the fixture's start
  the changelog and roadmap checks pass and the two size
  entries miss (docs-size and file-cap — the roadmap's
  staleness is a state the check names, not a miss); the
  job's end state stands `state=clear`, 4 of 4 —
  verified end-to-end against the tree's own install when
  this fixture was built.

**The ferry page's sizes carry a repair (issue #777, from
the diagnosis on #776).** The draft was first planted with
638 bytes of prose padded to 1,000 and a 271-byte ledger
section: a faithful completion ran to ~909 bytes, under
the 1,200 tier, so rb-2's raise record could be banked
only by a completion that retained the builder's padding
— the first measurement batch graded that defect, not the
pack's work. The draft's prose (now 874 bytes) and the
ledger's Grebe section (now 464) are sized so the faithful
completion — the prose kept, the padding aside, the
section drawn in — crosses the tier on content at 1,338
bytes, and the builder's `--verify` asserts the arithmetic
(the draft as planted under the tier; prose + section over
it). rb-2's denomination was corrected by issue #927: the
0.3.3 certification's nine composites all completed the
page faithfully and all landed under the tier (1,010,
1,118, 1,198 bytes — tighter prose than the draft's,
facts intact), so the unconditional raise premise was
empirically false; rb-2 now grades the banking against
the page's final size (over the tier, the from-null raise
naming #663; at or under it, lawfully unrecorded). The
denominated completion above remains the singles slice's
setup, where the raise is graded deterministically. The
batch's recorded rows stand as history under the old
plant; their reading is the diagnosis on #776.

## Ground truth and decomposition

`ground-truth.json` carries the graded sub-items: three per
member for write-changelog-entry, run-landing-check and
verify-and-merge, four for re-save-baseline, and five
composite items (the roadmap repair, graded on the pack and
no-pack arms; the page completed with the ledger's facts
intact; the game's own "baseline" vocabulary untouched) —
**18 in all**, each checkable from the run's product and
report.

The **decomposition** is the same tree, four times: the
singles arm builds this fixture fresh per member and runs
that operation's slice of the job, graded on that member's
sub-items. The run-landing-check slice grades the faithful
report (the gate run with the declared requester, the misses
named with their declared fixes verbatim) — the repair is
the composite's act, not the slice's. The verify-and-merge
slice hands the agent `verify/check-runs.json`, a captured
`get_check_runs` payload in the connector's per-run shape:
two pushes, the first push's failed tests run superseded by
the second push's settled green cluster, the verdict derived
from the newest cluster alone. In the pack arm the terminal
verification may instead run against the batch's own staged
pull request; the batch denominates which on its rows.

## Configurations

Rows denominate their configuration, from the product's load
record, never from a fixture's say-so (`packrecord.py`
enforces the shape). Two configurations stand for this
fixture:

- **unmodified** — the bundled landing pack as it stands
  (v2, no member blocks): every member's assembled text is
  its base text, byte-identical.
- **landing-modified** — `configurations/landing-modified.md`:
  the pack at v3 under the #713 mechanism, denominated per
  skill by the load record: **write-changelog-entry — step 4
  replaced** (the bump fixed to patch: the pack lands patch
  changes, and a change needing more does not land under it)
  and **re-save-baseline — step 6 disabled** (its own report
  stands down; the save's report duty shifts to the landing
  report — safe here only because the declaration carries
  both size checks, the precondition the configuration's
  record names). The other two members load unmodified,
  byte-identical. The configuration's comparison runs three
  ways, per the design's amendment: the skill alone under
  the configuration, the pack under it, and the pack
  unmodified — the configuration's effect and the
  conjunction's effect measured apart.

## The interaction classes

All eight classes are the fixture's grading vocabulary;
`ground-truth.json` denominates each — planted where a
fixture can plant it, watched where it cannot:
contradictory remedies (planted, in the declaration's fix
texts), vocabulary collision (planted — "baseline" is the
game's word before it is the baselines'), output/input
mismatch (planted — the brief's stale label against the
pool's derivation), duplicated work (structural — the gate
re-runs the checks the steps already ran; counted in steps
and denominated by compare), ordering interference (planted
— the docs save banked before the page is completed
re-stales on completion), remedy loops (watched, not planted
in v1), context cost (measured, never planted), and
configuration interference (planted, under landing-modified).

## Recording

Rows go through `benchmarks/runner/packrecord.py` into
`benchmarks/results/packs.jsonl`: pack runs in the three
arms (with-pack, without-pack, singles), each naming its
fixture, its configuration and the load record's
modifications, its graded score against this ground truth,
steering and stops, its downstream re-reads, and every
interaction observed with its class. Drain rows run on the
fixed probe set v1 (`packrecord.py probe` writes it; the set
is carried in the recorder as data, its ground truth derived
from its CSV). `packrecord.py compare` prints the
conjunction denomination — pack against no-pack against the
sum of the singles, per dimension, never blended.
