## Affected-test selection: shards, standing verdicts, and the generated workflow

- **The sharded suite** (issue #2090): a suite whose
  package declares `[tool.gameright] suite_shards` (with a
  `shard-weights.json` beside the pyproject) runs as that
  many concurrent weighted shards of its own files —
  `gameright.core.suiteshard` deals the files by their
  measured weights (deterministic, union-exact: every file
  in exactly one shard) and runs the shards through the
  same per-suite runner, so the suite's wall is its slowest
  shard's, not its serial mass. The board re-earn
  (`suiteshard --emit-weights-from-board`, issue #2130)
  reprices the tables from the board's own per-shard lines,
  and since issue #2414 (GR #2207's census, stage 6) that
  re-earn runs at the board point: a step before the
  aggregated step re-earns each sharded suite's table in
  the workspace from the newest landed runs' tests-job
  logs through `gameright.core.suiteshardboard`, so every
  deal the board makes is priced by the landed tree's
  record and no branch re-earns a table against a base
  that is about to move; the committed tables stand as the
  seed and the fallback, and a suite no landed log serves
  deals from its standing table, named in the step's
  report. Since issue #2520 each shard's replayed text
  opens with a membership line naming the modules it ran,
  and when the fed logs carry those lines the re-earn
  prices per module — a shard's ratio taken over the
  modules that sat in it, each module rescaled by the
  geometric mean of its shards' ratios — because the
  position form it succeeds priced one pile by another
  pile's totals: a fed log's shards are the piles its own
  job's re-earn dealt, and the two memberships barely
  agree. A log without the lines stands aside for that
  form, and when none carry them the position form prices
  the set whole, as before. Since issue #2539 each
  shard's child is the timing form
  (`gameright.core.suiteshardchild`, run by the shard's
  runner when it asks): it runs the shard's modules under
  unittest's own runner with a result class that
  accumulates each module's seconds by its test classes'
  module, and prints one seconds line per module after
  the run, so the shard's text carries its members' own
  times beside their names. When the fed logs carry
  those lines the re-earn prices per module from the
  module's own seconds — the geometric mean over the fed
  logs of its seconds in the shards whose membership
  names it, each log's seconds normalized to the prior
  table's dealt total — because a pile's ratio prices
  its members uniformly, and a heavy module priced light
  inside a pile whose total its price already matched
  was a fixed point no pile correction could move: the
  godot pair's deals stood balanced to the unit in
  priced terms while their shards ran at 0.13x to 1.77x
  of their prices, run after run. A seconds line naming
  a module outside the shard's membership stands in the
  record unpriced, and a log without the lines stands
  aside for this form — the precedence is seconds,
  membership, position, each transition one run deep.
  The board's aggregated step
  launches every suite as a concurrent lane — a sharded
  suite through its shards, the rest whole — and replays
  each lane's output in derived order through the same
  dedupe and summary machinery (issue #2173; the serial
  loop the unsharded suites once paid one at a time is
  dealt); the local `--run` deals a
  sharded group through the same partition. The weights
  table is re-earned from a timing run
  (`suiteshard --emit-weights`, shares of the suite's
  measured whole scaled to its declared `suite_seconds`,
  which stays the serial measure). Core declares four
  shards: its 623.1s serial mass becomes a ~163s longest
  pole, inside the card's ≤300s budget for a core-keyed
  change. The root suite declares four the same way
  (issue #2202), its weights in `shard-weights.json` at
  the tree root beside its own pyproject — the last
  serial suite's wall is its slowest shard's too, and
  no suite stands as a lane of one.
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
- **Standing full verdicts** (issue #2090, act 4): the
  repetition machinery's other direction — a full verdict
  already standing is not re-earned either. On a push or
  a dispatch, the tests job asks before its install chain
  whether a full verdict stands settled for the exact
  tree in front of it: a settled green `tests` verdict
  produced by a push or dispatch run on this very commit,
  or an earlier completed run on the same ref whose
  aggregated step actually ran and passed over a
  byte-identical tree (a run that itself stood down never
  counts, so the chain ends at a run that paid the
  corpus). On a push whose head is a merge, a second road
  is judged after the install chain with the shipped
  derivation: the verdict stands when the merge's second
  parent carries a settled green `tests` verdict, the
  merge's tree is byte-identical to that parent's, and
  the parent's PR selection — re-derived over the
  merge-base — was the whole corpus. A partial selection
  leaves suites no PR ran, and the corpus runs: the
  priced backstop, exactly as designed. The local `--run`
  reads the same standing verdicts for its head on the
  default derivation — a clean tree, one canonical
  check-runs read, never a poll: a full-form verdict
  naming the head stands the run down outright, and a
  PR's verdict stands it down where the PR's merge tree
  is byte-identical to the head's tree and the local
  selection stands inside the PR selection the board
  judged. Every road fails closed — an unreadable board,
  a dirty tree, a moved tree — the run proceeds exactly
  as before and names the read's standing-down in its
  account: a duplicate run, never a missed verdict.
- **The generated workflow carries its provenance:** every
  job it emits installs the latest published gameright at
  run time, names the build it resolved on its face, and
  asks that build whether it carries the selection command
  before running it. A build predating the command stands
  the job down named and green — the installed build, the
  missing command, and the reason on the job's face — and
  the job activates itself on the first run whose installed
  release carries the command (issue #901).
