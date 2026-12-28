### Size baselines: the re-save, the declared base, and the landing derivation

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
