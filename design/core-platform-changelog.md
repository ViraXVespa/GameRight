# The changelog

Status: current plan  
Read when: the changelog machinery's design — entries, the pool, the derivation modes, and landing assignment

The changelog is the tree's own record of its changes, kept as machinery rather than as a document someone maintains. Its design rests on one allocation rule, the same rule the generated surfaces follow: **a serial number is allocated at the serializing point — the landing — never claimed in a branch against a moving base.**

## Entries

Every change — code, docs, CI, anything; there are no exempt changes — adds exactly one entry file to `changelog/unreleased/`, in the same PR as the change. An entry is three header lines (its bump, its ship form, its kind), a blank line, and a plain-words summary. The same-act rule is the record's integrity: an entry supplied later than its change is a landing defect, not a follow-up.

## The pool and the modes

Entries wait in the unreleased pool until a release takes them. Two derivation modes name how an entry's version label is formed:

- **Pooled mode** — the entry rides versionless: its filename carries the pool's derived version, read off the pool when the PR is written, and the entry takes that derived version at the assignment (GR #2128). The name is a derivation, not a promise: the release takes the version its releaser names when it is cut, whether or not the pool's derivation expected it.
- **Sequential mode** — the entry carries the versionless working name `next-<slug>.md`. A sequential number is an auto-increment assignment only, given by the landing step when the change lands — so two entries in flight have no number to collide over, and no renumber act exists.

## Landing assignment

The landing step (`gameright doc changelog land`) runs on the merged tree and assigns each standing working entry its number from the merged chain itself: the landing date's week under the declared epoch, the count one past the week's standing counts, in landing order, as one mechanical commit. Landing order is the one ordering (GR #2129), stated once and computed by the act and the check alike: entries take their counts in the order they landed — first-parent landing-commit order in the history both sides read, entries landing in one commit in filename order, an entry the history cannot date after the dated entries in filename order — and the act's own verification judges its plan against that recomputation, so a divergence is refused before the commit, not at the PR after it. The branch-side step refuses under the sequential mode, naming the merge act: a number read off a base that can move before the merge is the coupling this design retires. Reservations guard release *version names* at assembly; they never stood in the count's path and stand untouched.

The step's invoker is the landing course (DD #3131): the merge act runs as the landing's second half, in two seats of one act over one performance — in-course, where the standing landing act merges (its mechanical commit pushed as part of the landing, under a lease naming the merge commit), and as the landing consumer's post-merge leg, which reads merged trees for working entries still standing and runs the identical act over them in landing order before judging further landings — the seat for landings no consumer drove (auto-merge, a surface's own merge). No seat's hand runs the step on a landing head's tree; that course is retired, and a working entry standing versionless in a merged tree is the leg's work item, never a red for a hand to cure.

## What the check judges

CI is a conformance gate over the entry, and generates nothing: the entry's form (one entry, the header lines, the working name under sequential mode — a carried number is refused as a form problem), never a position-to-be. One head stands excepted, under the weekly derivation: a head containing the base ref's tip is judged as a landing head — the recomputation re-runs the landing plan over the base chain, a carried number is claimed only where it is the step the plan computes for its entry, and every subject the merge act will number on that tree that still stands under its working name is judged against the assignment the plan computes for it, recorded as its position-to-be — the expected state at the tip, since the assignment stands at the merge (DD #3131; the refusal that stood here under DD #3095 priced the head's own course performing the assignment, and retired with that course) — while a problem the plan itself names for a subject, an assignment the merge act would refuse, still refuses in the planner's words. On every other head the working name is the entry's lawful ride and no number is judged. The doubled-count species that the branch-side assignment made possible cannot form under landing assignment; the machinery that policed it is retired with its ground, and the targeted renumber stands down as the historical cure for doublings already standing in landed pools.
