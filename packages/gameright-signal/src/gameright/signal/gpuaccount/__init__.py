"""The GPU lane's account (issue #1330): a computed fold
over the journal's gpu.* events, in metrics.py's shape — a
pure compute over the record plus a render — replacing the
hand tally desks assembled from queue records.

The form, stated whole (the consumer coordinates on this):

* **The window is the read's own statement.** The account
  folds [from, to), read at a stated moment; every figure
  carries the window. Whole-window folds only: a report
  wanting a delta takes two adjacent windows.
* **The card account partitions the window.** Each second
  is attributed once: to the tenant holding the card (by
  its purpose class), or to idle. The classes are the
  adapter's derivation: productive (issue work),
  verification (background — smoke included — always its
  own line, never summed into productive), unclassified
  (never silently productive). Productive time is named
  by issue.
* **Tenancy rests on the job's own record.** A run holds
  the card from its start to its terminal event. Where
  the queue's result record stands for a job, the
  runner's own stamps govern its final run — the journal
  carries movements whose stamps can disagree with the
  runner's, and terminals that never landed at all — and
  every reconciliation is counted in the account, never
  silent. Two runs claiming one span: the later start
  holds the card (the state fold's tenant rule); the
  shadowed span is named per job, never double-counted.
  A run standing at the window's end is stated standing.
* **Waiting is the work axis, not the card axis.** A
  productive work's waiting runs from its queueing to its
  start, split at the card's boundaries: behind the
  tenant holding the card (named), chain-stalled where a
  gpu.chain_stalled fired for it (the declared cause
  wins), or card idle. A work queued inside the window
  and not yet started accrues to the window's end on the
  same split. A work queued before the window and still
  unstarted is named in a standing line with its
  queueing time, not accrued — the record cannot date
  its departure (a superseded entry and a live wait
  stand alike in it), and the account says so rather
  than charging the window for both.
* **The queue's records are the fold's second source**
  for the facts the journal does not carry: a job's lane
  (the shared done record journals CPU-lane jobs through
  the adapter's catch-up chain as gpu.* events; the lane
  stands only in the job's queue record) and the result
  stamps above. Given queue records (the live read's
  snapshot shape), non-GPU jobs leave the card account
  and stand under their own line. Without them the
  account names the conflation as a gap rather than
  overstating the card in silence.
* **Named gaps, never estimates.** No gpu.* event
  carries a job's progress (units completed, last
  output), and no queue record the shipped sources read
  carries it either — it lives in job log files. A
  standing tenancy is stated by duration and start
  evidence only: working and wedged are not
  distinguishable from this record, and the account says
  so on every read. A terminal event with no start in
  the journal and no result record standing (a closing
  derivation, #1419) is named the same way: its
  completion stands, its tenancy is not accounted.
* **No prices, no verdicts.** The account counts the
  lane's time by class; it never prices time and never
  grades the work.
"""
from __future__ import annotations
from .account import compute_account  # noqa: F401
from .lanes import CLASSES  # noqa: F401
from .render import render_account  # noqa: F401
