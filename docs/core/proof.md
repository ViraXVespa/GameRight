## `gameright setup proof`: not re-running what is already proved

The closing checks ([closing-checks.md](../../protocol/closing-checks.md))
are deterministic functions of what they read, so a
verdict can stand while its inputs stand — and a returning
session should not pay to re-run what is already proved.
`setup proof` keeps that standing in the setup record
itself: a machine-kept block inside `SETUP_NOTES.md`,
between the `gameright-proof` markers (the starter lays
the empty frame; the rest of the file stays the
project's). Each recorded step carries its verdict, the
instant it ran, and an input fingerprint — a hash of
exactly what that check reads, in named groups, with the
installed gameright version as an input to every step.

```
gameright setup proof            # --check: read the record, run nothing
gameright setup proof --record   # run only the owed steps, rewrite the record
gameright setup proof --run --name <name> --keyword <word>
                                 # run the closing set whole
```

`--check` recomputes the fingerprints without running any
check and renders each step PROVED (skip it), STALE
(naming the input group that changed), FAILED (a recorded
failure is never skipped), UNRECORDED, EXCLUDED
(`prove deps` and the step-2 lookups — named in
closing-checks.md, with their reasons), or ABSENT (the
command is not in this install). `--record` runs exactly
the STALE, FAILED and UNRECORDED steps and rewrites the
block; a PROVED step is never re-run, and a gameright
version change invalidates the whole record at once.
`--run` runs the closing set whole: the owed recorded
steps, recorded as they run (PROVED steps stand), and
every never-skipped step with it — `prove deps`, the
two lookups on the session's `--name`/`--keyword`
choices, and a shared tree's coordination steps — each
verdict printed as rendered, closing PASS when every
step that took part rendered healthy and FAIL naming
the steps that did not. The per-step input table and
the returning-session flow are closing-checks.md's
proof-record section.
