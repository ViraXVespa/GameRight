## The wired report: `gameright status report`

The report itself — Vira's fixed template, the two clocks over
Active Work, Completed Work, the By Door section and the
Progress lines — is
rendered by `gameright status report`, so the coordinator's
one hand-written input is the bullets. One run generates the
packet through the packet's own code path (watermarks advance
exactly once, exactly as a packet run's do) and renders from
three inputs only: the fresh packet, the driver checkpoint's
Active Work block, and the bullets file. The By Door section
renders from the packet's own door axis: one line per door
the axis carries for a repo, in the packet's order, then the
axis's unaddressed line; a repo whose section carries no
axis prints its Unaddressed line alone, from its own totals.

The wiring lives in the same `design/status.yaml`, layered like
the read source — a requester profile's declarations win over
the top level's:

```yaml
mode: rolling
read: github
repos:
  - ViraXVespa/DepthDriver
  - ViraXVespa/WhatDwellsBelow
  - ViraXVespa/GameRight
requesters:
  hub:
    mode: rolling
    read: github
    repos:
      - ViraXVespa/DepthDriver
      - ViraXVespa/WhatDwellsBelow
      - ViraXVespa/GameRight
    deadlines:
      game release: 2027-01-01 00:00 America/Chicago
    checkpoint: ~/workspace/goals/dd-program/hidden_files/driver-checkpoint.md
    bullets: ~/workspace/coordination/status-bullets.md
```

A requester on the signal chain declares `read: db` and
names the deployment directory. The connection string does
not stand here. The retired `signal: mode: shadow` leaves
that profile in the same act. The watching tree's
`design/status.yaml` is not a file in this repo, so the
re-point is this shape:

```yaml
read: db
db:
  deployment: <path>
requesters:
  main:
    read: db
    db:
      deployment: <path>
```

- **`deadlines:`** — a name → instant map. An instant is
  ISO-8601 with its UTC offset (`2027-01-01T00:00:00-06:00`),
  or a local time with its IANA zone named after it
  (`2027-01-01 00:00 America/Chicago`); a bare local time names
  no instant and is a config refusal. The packet counts down
  to the nearest future one.
- **`checkpoint:`** — the driver checkpoint's path. The
  report lifts Active Work from its machine-lifted block, and
  only from there:

  ```
  ## Active Work (machine-lifted — gameright status report)
  - DepthDriver - <the work being done>
  - WhatDwellsBelow - <the work being done>
  ```

  One line per active worker or stream, in the driver's own
  order; the renderer numbers them from 1. The block is
  lifted, never scraped — nothing else in the checkpoint is
  read.
- **`bullets:`** — the one hand-written input: per-repo
  sections, a `## <Repo>` heading (the repo's display name)
  over `- <bullet>` lines, naming that repo's notable work for
  the period. A repo with no section renders no *Notable Work*
  block, the template's own rule; a configured file that does
  not stand yet reads as no bullets anywhere.
- **`mechanisms:`** — a kind → command map naming the
  substrate readers the checkpoint mechanism gate (below)
  resolves against: the laptop queue's status command under
  `queue:`, a cron listing under `cron:`, a running-worker
  listing under `worker:` (each of the latter two printing
  its live set, one entry per line). Layered like
  `deadlines:` — a profile's map replaces the top level's
  whole. A kind with no declared command is not an error:
  the gate reports references to it as unverified, in plain
  words, rather than standing behind a name it cannot check.
- **`gates:`** — the approval-gates registry's path, read
  by the gates check (below). Layered like `checkpoint:` —
  a profile's path wins over the top level's. Undeclared,
  the check reads `gates.md` at the watching tree's root,
  and `--registry` names the file directly for one run.

Every field is sourced, or the render refuses in plain words
naming what is missing — a report that prints a blank or a
stale figure in the template's shape is worse than none. The
input files are validated *before* the packet is generated, so
a broken checkpoint or bullets file never consumes a delta
window: no checkpoint configured, a checkpoint that is not a
file, a block absent, empty or carrying a line that is not an
entry, a bullets section naming an unwatched repo or a line
that is not a bullet. What only the run can decide is refused
after generation, and the refusal says the packet stands: a
repo whose read failed, a repo carrying no roadmap section, a
clock the packet could only name as absent (no deadline
declared, every deadline past, a baseline run's missing
since-last-report span), and a *Roadmap Progress* delta whose
prior figure was never recorded — that one is self-healing,
because the run that hits it records the current figure in the
state's roadmap memory, and the next report carries the delta.
On a baseline run the delta is 0 by the baseline's own
definition: deltas count from that run on.
