### Size baselines: the ratchet for standing debt

file-cap and the tiered docs-size budget FAIL on standing debt
the day they are switched on — a tree that adopts them carries
files and docs already over the floor, and a gate that demands
instant compliance gets its floors raised instead, which is the
debt winning. Both checks therefore ratchet against a size
baseline (issue #283), the warnscan discipline carried to the
size checks: a committed JSON file recording the standing
over-limit files with their byte sizes —
`design/file-cap-baseline.json` for file-cap,
`design/docs-baseline.json` for the docs-size tier judgement
(`--baseline` names another file; an empty value disables the
ratchet). A recorded file standing at exactly its recorded size
is standing debt: its rows are still listed and counted, and
the verdict stands down. Everything else fails — a file over
the limit the baseline never recorded (new debt), a recorded
file that grew past its recorded size (growth on baselined debt
is new debt), and a recorded entry that no longer stands (its
file shrank, or vanished), which fails — the baseline no
longer records the tree as it stands — so the file only ever
shrinks. `--save-baseline` writes the current standing debt
as the baseline; re-saving is the deliberate act that banks
a shrink or declares growth under the raise discipline
below, never a way to launder growth past review, because
the file is committed data whose diff is the record. The
declaration is a step of the change that causes the growth,
made in that change's own commits — a check's failure text
names the undeclared growth as the change's defect, never
the re-save as the red's remedy (issue #1243). The file is the
user's record, not the writer's schema: an entry may carry
extra keys of the user's own (a per-entry `note`, say), and a
re-save carries every standing entry's extra keys forward
untouched, updating only the measured sizes and paths
(issue #463). The form is the user's too: a re-save
preserves the existing formatting of every entry it does
not change — an entry standing as a single line stands as
a single line — so a baseline diff is exactly the save's
own deltas (issue #562). No baseline file, no
ratchet: the checks behave exactly as they did before baselines
existed.

The re-save itself enforces the ratchet's "never up" half
(issue #472): a re-save that would raise an entry — a recorded
file's new size above its recorded size, a recorded dupe at
more paths than recorded — or add an entry the baseline never
recorded is refused in plain words naming the baseline, the
entry, and the old and new values, and writes nothing. The
refusal's RESULT line names the remedy too — a `remedy` field
carrying the two flags, or the record shape a malformed
allowance must take — so the surface an agent reads at the
point of failure is self-sufficient (issue #561). A
deliberate raise lands only when the save carries
`--allow-raise "<reason>"` with `--raise-issue #<issue>`; the
authorised move is then written onto the entry it authorises
as a record in the entry's `raises` list (`from`, `to`,
`reason`, `issue` — `from` is null for a new entry), where it
rides the #463 carry on every later re-save while the entry
stands, and leaves with the entry into the baseline file's
committed history when the debt is paid off. The checks also
take `--baseline-base REF`, judging the standing baseline
against its version at a git ref: an entry that rose since
the ref must be covered by raise records chaining byte-exact
from the value at the ref to the standing value, the records
standing at the ref are append-only, and a record added with
no move under it fails — the half that catches a baseline
edited by hand. The base check judges size entries only, and
a baseline that does not stand at the ref is not judged: its
introduction lands whole in one reviewed change.

The base a tree judges against is declared per check in
its prove ruleset (issue #828): a `baseline-base: REF`
entry on docs-size, file-cap or script-cap — the only
checks that take the flag, beside their `limit`/`tiers`
— and the declaration stands in both forms the checks
run in. Under the prove umbrella each selected check
judges against its own declared ref (an umbrella
`--baseline-base REF` overrides every check's
declaration for that run). In CI, `gameright setup ci`
reads the same declaration and emits `--baseline-base`
on the generated file-cap and script-cap jobs, checking
out the full history there so the declared ref resolves
on pull requests and on pushes alike; docs-size rides
the prove job, whose umbrella reads the declaration
itself, and the prove job also carries the flag where
every declared baseline check agrees on one ref.

A baseline carried as branch content collides at the merge
whenever a sibling landing moved the same file — both
branches banked their growth honestly against the same
base, and the two files meet as a conflict. So a save may
instead be derived at landing (issue #661): with
`--save-baseline` and `--landing-with REF` naming the
incoming side of the merge (a branch, `origin/main`,
`MERGE_HEAD` while a merge stands uncommitted), the check
recomputes the baseline from the merged tree's own
measurements, judged against the union of the two
landings' recorded claims — the baseline's versions at
the merge base, at HEAD, and at the incoming ref, read out
of git, never from the working file the merge may have
left conflicted. An entry's ceiling is the greatest size
any version recorded for it (a dupe's, the union of the
paths any version recorded); its carried keys and raise
records are the union of what the versions carried, so no
landing's record is lost because the other landing
touched the same file. Growth the merged tree measures
beyond every claim — the merge itself combined two
changes into more than either landing measured — is an
upward move under the same discipline as any re-save:
refused in the standing words, or recorded on the entry
under `--allow-raise` with `--raise-issue`. A sibling
landing that moved a baseline is then an ordinary event,
not a conflict resolved by hand; the manual re-derivation
it replaces stands as the transition for trees that have
not adopted the flag. The committed form is unchanged —
only the derivation's inputs differ.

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
