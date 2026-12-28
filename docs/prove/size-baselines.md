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

The re-save discipline, the declared base, and the
landing derivation stand in
[size-baselines-re-save-and-landing.md](size-baselines-re-save-and-landing.md);
the records form, the claims at the serializing point,
and the duplicate basenames stand in
[size-baselines-records-and-claims.md](size-baselines-records-and-claims.md).
