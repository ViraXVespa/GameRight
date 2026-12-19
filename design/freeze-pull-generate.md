# Freeze, pull, generate — the generated-surfaces design record

The decision record for GR #1403, written at the GameRight desk from the
Gather packet on that issue's face (2026-12-19). The packet is the
evidence; this record is the weighing. The Author's two sentences govern:

- "The fuck would it have to judge against the old one for? It should
  just be a freeze, pull, generate flow." (2026-12-19 10:13 CST)
- "Can't we just have the CI trigger a render in place (with commit) in
  the signal system without having to bring any agents or new PRs into
  this?" (2026-12-19 10:16 CST)

## The decision

Generated surfaces stop being committed artifacts whose staleness is
policed. The paradigm is freeze, pull, generate:

1. **The freeze is the merge.** A merge to main fixes the source tree.
2. **The pull is the render's own checkout** of that tree.
3. **The generate is a standing act, not a seat's errand:** a workflow
   fired by the push to main regenerates every generated surface in
   place on the merged tree and commits the result to main itself. No
   agents, no regeneration PRs. The signal system's part is the record:
   the render act and its outcome stand in the journal like any other
   movement, so a failed render is a signal, not a silence.

There is no old one to judge against. Staleness is not a state that can
exist; the only fact to check is that generation ran on this freeze.

## What retires

- `setup verify`'s generated-surface read, whole — its handler is the
  freshness read alone (packet Q4), and with freshness gone it has no
  subject. The CI `generated:` job goes with it.
- The scratch-worktree comparison and the scoped `--diff` form (GR
  #1399's cure of the same paradigm — it stands as built for the
  paradigm it served; the paradigm is what retires).
- The landing derivation's chain composition for the baselines, and
  with it GR #1407's walked-path fork class: baselines are regenerated
  from the merged tree, never composed across a merge.
- Hand cures of generated surfaces inside PRs. A PR's generated files
  are whatever generation last wrote; nobody cures them by hand again.
- GR #1213's "CI never authors" clause. It is retired on the Author's
  word, named plainly: her proposal is a machine-authored commit, and
  the morning's evidence (the fork class, the hand cures, the scoped
  verify's cost) is the price the clause charged. The rest of #1213
  stands: generated files stay seamless — nobody thinks about them,
  which is what this flow is for.

## What survives

- The settle judgment. A render whose output is not a fixed point is a
  render defect: the double render runs inside the render act, and a
  non-settling render fails the workflow and commits nothing.
- The refusal judgments (the baselines beyond-claim refusal and its
  kin), which already run against live trees in the hook and the
  resolver; they run in the render act the same way.
- The pre-commit hook's regeneration into the author's own commit, as
  a convenience of authorship — a PR's diff stays readable. It polices
  nothing; CI no longer checks its result.
- The Pages form, which already deploys a fresh generation of the
  landed tree and states that the committed copy's freshness is not
  the gate — the standing proof this shape works.

## The guards

- **Loop safety.** The render commit does not re-trigger the render:
  the workflow triggers on pushes whose changed paths exclude the
  generated surfaces, and the settle property bounds the rest — a
  render of a tree whose generated surfaces are current produces an
  empty diff and no commit.
- **A failed render lags surfaces, never breaks sources.** The merged
  source tree stands regardless; the generated copies sit one merge
  behind until the render is cured, and the failure stands on the
  workflow and in the journal where it is seen. Consumers that cannot
  tolerate the lag (the page) already read a fresh generation at
  deploy time.
- **The render commit's check is the render workflow's own green.**
  Its content is generated output of a tree whose sources passed the
  required checks at their PR; branch protection's required set is
  unchanged, and the render identity's direct push is the one path
  the record shows it taking (the retired auto-render workflow's
  specimens stand in the packet, Q6).

## The open seam, named for the build

Growth accounting. The file-cap and docs-size change-base judges read
the baselines' recorded raise chains; under this flow the chains are
regenerated, not banked, so the judges' source is gone. The build's
first question is what replaces it. The candidate this record favours,
stated as a candidate: the render act measures each surface before and
after its own generation and records the movement (in the journal and
in its commit), and growth past a declared band is the render act's
flag — with the size-sweep skill (GR #1405) auditing the baselines'
contents on its own trigger, as the Author already directed. The PR's
cheap gates keep judging the PR's *source* growth (file-cap on source
files stands); what retires is only the committed-baseline chain as
the judge's evidence.

## The build's staging

1. The render workflow and its journal record, on the merged tree,
   with the settle and refusal judgments inside the act.
2. The retirements above, in the same landing or its immediate
   successor — a half-retired paradigm is two paradigms.
3. The growth-accounting replacement, per the seam.
4. GR #1403's original one-call form is answered by this flow: the
   consolidation the Author asked one script call for becomes no call
   at all — it happens because the merge happened. The call survives
   as the render act's own entry point, runnable by hand against any
   tree, with its optional commit.
