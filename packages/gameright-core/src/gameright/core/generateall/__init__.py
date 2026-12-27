"""Generated files, pulled and remade before a pull request
opens: the act `gameright setup generate` runs (issue #1505).

The Author's direction: "I feel like a programmatic pull and
remake of the generated files should be part of the process
before creating a PR. Can probably be routed directly into
whatever GR tools create PRs." The cost of doing it late
stands on the issue's face: a seat whose generated surfaces
drifted under it paid the drift as board rounds inside the
PR — the registry and showcase surfaces regenerated, the
framing entries written, the baseline pins moved, each cure
discovered by a red and made by hand in a PR that had opened
uncomposed. The work is deterministic and known in advance;
only its position in the process was wrong.

Three acts, one call, in the seat's own tree before the PR
opens:

- **The pull** — the remote's default branch is fetched and
  the branch's currency judged, so the remake judges the
  tree the PR will actually be read against. The fetch
  moves no branch; a merge (or a fast-forward of the
  default branch itself) is a branch-moving act, and the
  act performs one only when it is asked, by ``--merge``:
  unasked, a branch that stands behind the default refuses
  in plain words, naming the merge it did not run and the
  two ways forward. The refusal's ground is GR #1676's
  phantom-merge audit: the default-on merge ran silently
  in whatever tree the command was invoked in — two review
  trees standing on another author's branches were merged
  under their seats, each composition cured by hand — and
  a regeneration command's first act being an unasked
  merge is the defect, whatever its cost. Asked, the merge
  is the report's headline: its line stands first, before
  any render line, naming itself the act's first act.
- **The remake** — every branch-rendered generated surface
  the merge driver declares (the same declarations, from
  :func:`mergeregen.surface_generated`: the size baselines,
  the CI workflows) is regenerated over the pulled tree, by
  its generator, never by hand. The publish-rendered surfaces
  (the registry surfaces, the roadmap render, the code-map
  sync, a carried showcase site) stand outside the remake
  since GR #2027: they render at the Pages publish by
  `gameright setup merge-render`, and the remake names them
  rather than carrying their renders into the branch — no
  branch carries their renders at all. Each surface renders through the same dispatch
  the commit-time hook, the merge resolver and the verify
  read run (:func:`commitrender._render_surface`), and each
  renders twice and must settle — the double-render
  idempotence law the landing checks stand on. No second
  registry and no second renderer stands in this module:
  the registry surface's render runs the tree's own
  generation, as it does everywhere this machinery renders
  it. The benchmark summaries stand outside the set, as
  they do in the hook and the verify read (their retirement
  is graded on issue #1231), and are named as outside.
- **The staging** — what the renders changed is staged, in
  the commit-time hook's form, so the seat's next commit
  carries the composed surfaces and the PR opens composed:
  its first board round reads the work, not the drift.

Two surfaces carry their own forms, as they do everywhere
this machinery renders them. The roadmap render derives
from the live board, so its two passes stand on one board
(the first captures the board it read, the second renders
against it — the one-board discipline, issue #1257). The
baselines render is the landing derivation: it names the
pulled ref — the same commit MERGE_HEAD named during the
pull's merge — or HEAD when the branch already stood
current, the baselines render's standing form (the
committed tree as its own incoming side). Growth beyond
every recorded claim refuses the render, and so refuses
this act, in the derivation's own words: a raise still
takes its recorded, deliberate act, never a silent banking
by a pre-PR remake.

The refusals, in plain words: a tree that is not a git
tree; surfaces that cannot be read; a merge already in
progress (that state belongs to the commit and the merge
resolver, not this call); a detached head (the pull merges
into a branch, and a detached tree has none to name); a
pull whose merge stops on conflicts — the branch-rendered
ones name the resolver (`gameright setup merge-driver`),
the publish-rendered ones name the stale-instance form
(their copies are removed, never sided; the publish
renders them, GR #2027), the rest are a
person's to resolve, the merge is left standing exactly
as it stopped, and nothing is rendered over a half-merged
tree. A render that fails, or does not settle,
refuses likewise and names its surface; the surfaces
already remade stand remade, and the act is re-runnable —
a second run over a composed tree renders everything and
changes nothing.

The remake is gated (issue #1717): a surface regenerates
only when its own inputs moved for it — its declared
sources and its own outputs, priced from the tree's own
state by :mod:`gameright.core.generategate`, never a clock
or a seat's say-so — and a surface whose inputs stand
exactly as its last settled render left them is left
untouched and named gated in the report. The roadmap's
board input is priced by capturing the board read first,
in the composed one-request form the roadmap's capture
action stands on, so a no-change run's whole board cost
is that one request. ``--full`` runs the remake ungated,
every surface rendered in the standing form; a gated run
and a full run over the same tree state produce identical
surfaces, byte for byte.

``--no-pull`` runs the remake alone over the standing tree:
the form a caller that has just pulled by hand, or a tree
with no remote to pull, receives. Under a local-git posture
the pull leg finds no remote default branch and stands down
by name in the report while the remake proceeds; under the
none posture the whole act stands down, as its sibling
setup acts do — the pull is a git act and the staging is
one too.

What this module never does: it never pushes, never opens
the pull request (no GameRight tool does — seats open PRs
with `gh`, and this act is the step the seat form runs
immediately before), and never weakens a gate: the remake
precedes the same gates, and the cheap gates and the
re-gate still read the composed tree. Its post-merge
sibling is GR #1403's freeze-pull-generate — composed
before the PR opens, regenerated after it lands; the pair
covers the PR's whole life.
"""
from __future__ import annotations
from .all import REMOTE  # noqa: F401
from .generate_all_run import (
    generate,  # noqa: F401
    generate_all_run,  # noqa: F401
)
