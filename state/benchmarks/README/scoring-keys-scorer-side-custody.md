## Scoring keys: scorer-side custody

The checks' expected values are scorer-side data (owner's ruling,
2026-12-13, #483). The check machinery stays public — `checks/check.sh`,
`checks/guard_driver.gd`, the questions in `checks/answers.md` — and
the values it compares against (the attrs battery's five answers; the
guard's and Microverse's expected numbers and entry strings) live in
scorer-side custody at `benchmarks/work/scorer-custody/`, **committed
to this repo** by the owner's later ruling the same day, in her words:
"The home is committed to the repo, but not included with packaged
GameRight installs... You know... Like how any sane person would do
it." So the keys' home is the repo — and two separations bind, not
one: custody never lives inside a subject tree or a run tree (the
#483 defect, which stays fixed — the scorer supplies the values when
scoring: `check.sh` takes the custody file as an argument, and the
run procedure never hands a session the custody path), and custody
is never carried by a packaged install (the build excludes it; the
exclusion is proved on test builds, not assumed).

Named limitation, unchanged: this repo's git history carries the keys
from before the relocation — anyone digging old commits can read what
was once public. No perfect mechanical seal is claimed; a history
scrub is a separate act and is not part of this fix. Recorded rows
are unaffected: there is no evidence any recorded run read a key,
and their treatment stands as recorded on #483.

**How a boot battery is scored.** A battery has no check script:
the session's answers are the answers in its final report, and
after the run the hub scores them against the custody key,
question by question — success only at 5/5, with the fraction
recorded in the row's notes either way. The comparison is the
hub's, made from the session's record; the key is read in
custody for it and never leaves custody.
