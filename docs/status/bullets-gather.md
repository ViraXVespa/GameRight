## The bullets gather: `gameright status bullets-gather`

The report's one hand-written input is the bullets file —
and until this command, the bullets were the one part of the
report with no gather behind them: everything else is derived
by a tool from a named source, while the bullets were composed
from the narrator's memory of what crossed the desk, with no
provenance. A figure in them could be right only by the
accident of a correction arriving before they were written.
`gameright status bullets-gather --requester <profile>`
assembles the period's raw material and prints a per-repo
draft brief the hand then edits into bullets:

```
gameright status bullets-gather --requester hub
```

The window is the last packet run's — the per-repo windows
the packet itself recorded (its pre-advance watermark to its
run instant) — and the gather runs against that run's packet
output, so the bullets and the counts share one read. It
generates no packet, writes no file and moves no watermark:
two runs over one window return the same brief, and a later
packet run's window is exactly what it would have been had
the gather never run. In rolling mode it reads the tree's
`status-packet.json`; in archive mode, the requester's
newest packet under `status-packets/`. A packet standing for
another requester, or none standing at all, is a named gap,
never a silent empty brief.

Three sources stand behind the brief, each item carrying
its source on its face:

- **The packet's lists** — each watched repo's merged PRs,
  closed issues and new issues from the packet's sections,
  grouped under that repo. A repo whose packet section
  records a failed read contributes a gap, not material; a
  baseline run's empty delta lists are noted as the
  baseline's own shape, not dressed as a quiet period.
- **The receipts batches** — the batch files the watch
  declares under **`receipts:`** in `design/status.yaml`:
  a list of paths, one per desk channel, layered like
  `claims:` (a profile's list replaces the top level's
  whole). A batch file's contents are that desk's receipts
  for the period by the channel's own accumulation
  discipline — a batch holds what gathered since the desk's
  last successful send, the same window the receipts check
  gates on. Each paragraph stands in the brief whole,
  grouped under the watched repo it names first, or under
  the brief's untied material when it names none.
- **The checkpoint's Completed Work block** — the driver
  checkpoint's machine-lifted completed-work record, at the
  `checkpoint:` path the watch already declares, lifted in
  the same shape as its Active Work block and never scraped
  from the checkpoint's prose:

  ```
  ## Completed Work (machine-lifted — gameright status bullets-gather)
  - DepthDriver - <the work that landed>
  - WhatDwellsBelow - <the work that landed>
  ```

The discipline the gather mechanizes is the report's own
provenance rule, extended to its last hand-written field:
**a bullet may only state what the gather surfaced** —
anything the narrator knows that the gather did not surface
is either added to the gather's sources or left out, because
memory is not a source. A declared source that cannot be
read — a missing batch file, a checkpoint with no Completed
Work block, a packet that is not the requester's — stands
in the brief's gaps, named with its problem, never as an
empty section presented as complete. A watch that declares
no `receipts:` or no `checkpoint:` simply has no such
source; the brief's header names the sources that stood,
so the absence is on its face either way. The gather
drafts; it does not write the bullets — the bullets file
stays the hand's, edited from the brief.
