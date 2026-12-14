# Subject: attrs — the boot-context battery (generic path)

- **Repo:** https://github.com/python-attrs/attrs
- **Pinned commit:** `024bf01` — the upstream commit the adoption
  was built ON. The adopted tree itself is a later state (adoption
  commit `81d1769` in the adopted checkout, plus two follow-ups;
  adopted HEAD `325ac17`): both arms run in the ADOPTED tree, never
  in the pin. (This line's earlier wording — "the tree adopted" —
  caused the 2026-12-13 staging error that staged the pin instead
  of the adopted tree; the two commits are named distinctly now.)
- **License:** MIT (verified from its LICENSE file during #97)
- **Size at the pin:** 19 Python modules under `src/` (13 in
  `src/attr/`, 6 in `src/attrs/`), plus tests and docs.
- **GameRight version for trials:** 0.3.0 (this subject's
  expected pin, pinned exactly for this run, as every subject's
  record pins its version — the pin governs this subject's
  setups even though the published line has since moved past
  it; 0.1.6 for the 2026-12-09
  replication, 0.1.5 for the first measurement under #97; the
  version actually installed is recorded in every result row).
  This subject's next run is a full new line at that pin: both
  arms, n=3, from the standing adopted tree — its with-boot
  rows recorded MCP-verified, which discharges this subject's
  share of the suite's #188 debt. The adopted tree is standing
  suite state, held in the work area of the suite's standing
  checkout; it is not reproducible from this repo, and the
  battery does not run on a machine where it does not stand.
- **Starting state:** the tree as adopted under #97 — the generic
  path only (core + doc + look + prove from PyPI), the prescribed
  `design/` + `protocol/` layout stood up, its design-system
  checks green. The adopted tree stands in the benchmark work
  area at `benchmarks/work/attrs-boot/adopted` (adopted HEAD
  `325ac17`), where every subject tree lives (suite README); it
  began as a scratch clone outside this repo (fetch-don't-vendor,
  as with every subject) and was brought into the work area on
  2026-12-14 so this record names its home. Each run's provenance
  still records the location it ran in, as before.

**Why this subject, in one line:** it is the suite's generic-path
subject — a real, popular, non-Godot Python project that owes
WhatDwellsBelow nothing — and its battery is the boot-context job:
the orientation work every fresh agent session does before it can
do anything else, which is exactly where the harness claims its
context savings.

## Known seams (recorded, not smoothed over)

- **The tree is small and well-kept.** 19 modules, compact adopted
  docs. Reading the docs directly is cheap here, so this subject
  is close to a worst case for the harness's boot claim — that is
  why it is in the suite: a claim that only holds on favourable
  trees is not a claim. The first measurement (under #97, one run
  per arm, GameRight 0.1.5) came out against the harness on this
  tree; the battery exists to replicate that result properly, not
  to shop for a better one.
- **The battery is orientation, not code change.** It does not
  exercise the code-change job shape the open-rpg-guard subject
  measures; the two subjects answer different questions and their
  numbers are never blended.
- **Adoption findings from #97 that touched this tree** (#163's
  owner vocabulary, #165's file-cap rule) were fixed after the
  adoption; the adopted tree predates those fixes and was not
  re-adopted for these trials — the battery's questions do not
  touch either surface.

## The job

See `job.md`. In one line: five orientation questions about the
adopted tree, answered from the tree alone, scored against a
fixed key.
