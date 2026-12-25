## Red, staleness alone: main moved

A settled-red PR can fail for one reason alone: the base moved
under it, and its generated surfaces and baselines lag the
landing — across however many checks carry the lag at once. The
generated-stale form above covers only the PR failing solely the
`generated` check; the specimen that priced the gap (PR #1863,
settled by hand) stood red across four checks — prove, generated,
tests, affected-tests — every one of them staleness in its ground,
and the course a seat ran by hand over it raced a main that lands
hourly. The stale-course transition (issue #1929) is that course,
mechanized: `gameright watch reconcile-course --repo OWNER/REPO
--pr 42 --checkout DIR`.

The course is a read door in the label-staleness pattern, because
no delivery carries what completes its condition: a speciation.
The command reads the board itself — the PR, its head's check
runs, and every failing check's own lines (its failure
annotations and its job log) — and speciates the red from those
lines, never from a check's name alone, through a closed set of
tells drawn from the standing tools' own vocabularies: the
baselines derivation's refusals and the banked-record states
(`STALE`, `DUPE-STALE`, the forked chains' standing heads), the
generated surfaces' stale statements, the catalogs check's
derived-content payload. A check speciates as the staleness class
only when every failure block and every failure-stating line in
it carries a tell; lines that state no ground — the verdict
lines, the suite headings, the runner's carriage — are never
judged as grounds, the heading judged by its body and the RESULT
line read as the verdict, not the reason. A failed case speciates
as a real defect on the prove triage's own rule, and unbaselined
debt (a `NEW` or `GREW` row) is a deliberate raise, never a tell.

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "red", "mergeable": "clean",
 "transition": "stale-course",
 "title": "red, staleness alone: main moved",
 "remedy": "the reconciler merges the base branch in, regenerates the generated surfaces over the merged tree, re-derives the baselines at landing, re-proves the failing checks' local forms over the composed tree, pushes, and lets a fresh CI round settle on the reconciled head",
 "failing": [{"name": "prove", "species": "baseline banking", "tests": []},
             {"name": "tests", "species": "stale generated surface", "tests": ["test_prove.CatalogsTests.test_gameright_own_tree_passes_catalogs"]}],
 "destination": "main-desk", "source": "reconcile-course",
 "fired_at": "2026-12-24T…Z"}
```

**The transition is a trigger, not a flag** — the same act, in
its course form. `watch reconcile-act` serves it in the
generated form's course, with one leg the other forms do not
carry: before anything pushes, the composed tree re-proves the
failing checks' local forms — the prove triage over the landing
range, and every board-named failing test re-run by name —
because the board's speciation reads lines, and a defect can
stand under a staleness tell. A re-proof that speciates against
the course flags `course-defect` and pushes nothing. The act's
record on the PR names the transition, each failing check with
the species its lines carried, and the re-proof's verdict.

The stops are the course's other half, and each stands on the
PR's face: a red that speciates as a build defect, or one no
species names, stops the course before any git act — no merge
made, nothing pushed — with the lines read stated; a true merge
conflict stops it at the act's `content-conflict` flag, likewise
recorded. The course never lands the PR it serves and never
cures a defect it meets. An unregistered PR is registered in the
act under the course's own destination — the registration is how
the act's events carry a destination, and `watch unregister`
reverses it — and a head the reconciler produced is excluded, as
in every form: its red flags as `red-on-reconciled`, and the act
never answers its own product.
