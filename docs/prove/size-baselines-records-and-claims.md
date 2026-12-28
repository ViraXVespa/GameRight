### Size baselines: the records form, the claims, and the duplicate basenames

A baseline may instead stand in the records form
(issue #1747): its decisions version as individual
append-only record files under
`state/baseline-records/<baseline>/` — one file per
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
loaders, a re-save, the base and change
judgements (whose anchors read the base's records at the
ref — a change carrying a raised baseline JSON in its
own tree is judged against the base's recorded values,
its hand-written file never read), and the landing
derivation's claims. A baseline with no records stands
in the file form above, untouched; the records'
standing is the whole declaration, and the two forms
never mix for one baseline.

The chain itself is allocated at the serializing point,
never in-branch (issue #2027's decoupling — every
generative process allocates at the merge, in landing
order, never in-branch against a moving base). A re-save
in a branch writes **claims**: one file per changed
entry carrying the decision — baseline, kind, key,
entry — with no `after`, and writes no baseline JSON;
the materialized file is the landing act's output, not
the branch's payload. A claim's identity is its content
digest like any record's, so the same decision claimed
on two branches is the same file and merges by standing
beside itself, and two different decisions are two
files. The landing act — the check's own
`--save-baseline --landing-with` derivation over the
merged tree — chains every standing claim from its
entry's standing head, serially, in landing order,
appends the derivation's own moves as chained records,
and materializes the fold, all in the one act; a fork
cannot be written, because no chain exists until the
one act that serializes writes it. (The fork-and-cure
account above stands for the chains earlier forms
wrote: the cure still composes its resolve records
inside the derivation's append, and a claim standing
on a forked entry waits for that cure — the chaining
act leaves it standing, and the next landing chains it
over the cured chain.) A claim is not a link: the fold
partitions claims out of every chain and applies them
over the chain's standing form — the greatest claim's
entry stands, a discharge claim removes the entry, and
a discharge standing against a standing-form claim
refuses as the genuine conflict it is — so a read in a
tree carrying claims judges the tree's claimed form:
the moves a claim covers are the baseline's recorded
state for the check's conformance verdict (the claim
present, in form, priced under the raise pair where it
raises), and no read in a branch renders a chain
verdict. The report names claims standing unchained
wherever it reads them; on a landed tree that naming
is the signal that the landing act has not chained
them. The division is the architecture's: CI makes
sure a change conforms to the merge — the required
pieces present, in form — and the act of the merge
does, only, the necessary generation: the chaining
and the materialization.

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
