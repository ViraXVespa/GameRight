"""The resource queue system (GR #1726) — one queue design,
with the resources it serves standing as config entries in it.

The design of record (GR #1721, the Author's Piece 1 and her
Question 1 answer): the Resource Monitor is the configurable
GameRight monitor for the resources the signal chain tracks, and
"both the CPU and GPU queues should be the same general design,
so they should both be separate config entries in a single
resoure queue system in GameRight" ("resoure" as transmitted).
This module is that system. It replaces the built state the
series supersedes: the GPU queue journaled by an outside poller
(the queue adapter), the heavy-CPU queue standing in a house
system writing nothing to the journal — one resource inside the
system's carriage, the other outside it entirely.

The general design is the two house specimens' shared shape
(the laptop queue, the local heavy-job queue — one design
already standing twice, adopted here rather than reinvented):

- **submit / wait / status**, over one JSON record per job —
  the record is the cross-seat truth, read by any seat.
- **Job ids** of the adopted form: ``YYYYMMDD-HHMMSS-slug-rand4``.
- **A runner admits** queued jobs under the resource's cap
  (one by default), oldest first by priority then submission
  order; every job's execution is a detached executor process
  that writes its own record, so a job survives the runner —
  the runner only admits.
- **Ready-to-run is the price of entry** (the queue law): a
  submission carries its whole payload — the command, its class,
  its working directory — or is refused at submit, naming what
  is missing or bad. Preparation is not work that happens at
  the queue's head.
- **Admission is declared, never derived**: a job names its
  class; the entry's config names the classes it accepts and
  whether each counts against the cap (the gate class's lesson:
  a class the config marks non-counting is admitted at once and
  never waits behind a capped tenant). An unknown class is
  refused at submit, naming the bad value.
- **The setting stands on the face**: each entry carries its
  enforcement (on/off, the toggleable setting) and its cap; an
  entry's status states both. With enforcement off, a submitted
  job is still recorded — its record stamps the mode — and runs
  at once, without queuing.
- **wait's exit codes** are the laptop queue's: 0 when the job
  succeeded, the job's own exit code (or 1) when it failed, 3
  when it was refused, 2 when the wait timed out or the job is
  unknown.

What differs from the specimens is the carriage. A queue
standing in this system journals its own lifecycle — queued,
started, finished, failed, refused — into the signal journal
through the system's own carriage (the ``JournalCarriage``
below, ingress ``resource-monitor``), instead of an outside
poller deriving the same movements from its files after the
fact. The queue's records remain its operational truth (the
queue is a resource's guard: a journal outage must never idle
the card), so a carriage failure is stamped on the job's record
and named in the entry's status — visible, never silent, never
blocking. The monitor's read of that carriage — the fold a
consumer pulls at start — stands in ``resourcemonitor.py``.

Execution note: an admitted job's executor is this module
re-invoked (``_run-one``) as a detached process under the same
interpreter; it runs the job's command (an argv list directly,
or a command string through the platform shell), writes the
combined output to the job's log, and stamps the terminal state
on the record before journaling it.
"""
from __future__ import annotations
from .model import (
    ClassRule,  # noqa: F401
    EVENT_TYPES,  # noqa: F401
    FAILED,  # noqa: F401
    INGRESS,  # noqa: F401
    JournalCarriage,  # noqa: F401
    QUEUED,  # noqa: F401
    QueueConfig,  # noqa: F401
    QueueRefusal,  # noqa: F401
    REFUSED,  # noqa: F401
    RUNNING,  # noqa: F401
    ResourceEntry,  # noqa: F401
    SUCCEEDED,  # noqa: F401
    TERMINAL,  # noqa: F401
)
from .queue import ResourceQueue  # noqa: F401
