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
