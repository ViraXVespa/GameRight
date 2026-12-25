## The roadmap gauges: `gameright status gauges-check`

Two surfaces publish a repo's roadmap progress, and they
derive separately. The packet recomputes its figures in
every run from the roadmap source it reads — in github
mode from the default branch, with cited items' states
derived from the run's own live issue read. The badge —
`roadmap-badge.json`, the shields.io endpoint the repo's
front door displays — is a committed copy, rendered by
`gameright doc roadmap render` from the source's stored
states whenever someone last ran the render. A closure
moves the packet's figures the moment it lands; the badge
moves only when a re-render is committed, and the owed
re-render used to be carried as a prose note, if it was
carried at all. The pair diverged silently: measured on
2026-12-13, DepthDriver's packet read 89 of 127 against
its badge's 88 of 127, and WhatDwellsBelow's 15 of 50
against 14 of 50.

The gauges check is the reconciliation, computed at read
time. In the same run that computes the packet's figures,
it reads the committed badge through the same transport
the roadmap was read through and compares the same
quantity both surfaces count — the counted items' done
and total. Agreement is stated; a divergence is **named
on the packet's face** with both figures and each
surface's provenance, so the stale copy is visible in the
surface that reports progress. Where the badge cannot be
read in the same run — no badge is committed on the
surface the roadmap was read from, or the read fails —
the repo's gauge verdict is UNMEASURED with the reason
named: no badge figure is carried, and a stale figure is
never presented as current. A repo whose board could not
be read is `unverified`; a repo carrying no roadmap
section has nothing to gauge.

The check's second half is read-path honesty. The config
names local checkouts (`checkouts:`); under github read
mode an entry is dormant, but dormancy used to be silent
about the path itself — a config can name checkouts that
do not exist on the machine, and nothing said so until a
local read fell back to the missing path. The check names
every configured checkout's state, whatever the read
mode: `missing` (not a directory), `unversioned` (no
`.git` — how far behind it stands cannot be measured),
`current` (its HEAD is the default branch's head),
`behind` (an ancestor of it, with the commit count),
`ahead`, `diverged`, or `unmeasured` (the comparison
could not be made, with the reason). Behind-ness is
measured, never inferred from the HEAD sha alone: the
checkout's HEAD and the default branch's head are read in
the same run, and GitHub's compare counts the commits
between them.

Per repo the gauge verdict is `agree`, `diverged`,
`unmeasured`, `no-roadmap` or `unverified`; the section's
state is `diverged`, `partial` (a board could not be
read), `flagged` (unmeasured gauges or named read paths
stand, nothing diverged), or `sound`. Like the checks
beside it, the gauges run in two forms: inside
`status report`, where the packet gains a `gauges`
section (per-repo verdicts with both figures and their
provenance, per-checkout states, and the read's
provenance), the rendered report prints the section's
plain-words lines in its Active Work area, and the run's
fields carry `gauges_check`, `gauges_diverged` and
`gauges_unmeasured`; and standalone as
`gameright status gauges-check`, which reads the same
surfaces, writes nothing, moves no watermark, and fails
on a divergence or on a board it could not read. A named
read path or an unmeasured gauge alone never fails it —
the gate's failure mode was silence, and the check
eliminates it by construction: what it finds, it prints.
