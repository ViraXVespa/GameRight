"""The approval-gates registry, verified at signal
time (incorporation, issue #518).

The Author places work behind her approval, her
certification, or a named condition, and main keeps the
live registry of those gates in ``gates.md`` — each
entry names the held work, the gate, what it releases
on, and its state (WAITING, RELEASED, or PARKED, the
registry's own vocabulary). The registry exists because
of a failure, recorded on its first entry: on 2026-12-13
main released the theoviralogy trailer shoot on a desk's
completion report while the Author's certification gate
was still outstanding. The gate existed in prose memory
and nothing consulted it at signal time; the registry is
the machine-readable source that replaced the memory,
and this check is its gate.

The check reads the registry fresh — it never edits it;
releases are recorded by main on the releasing event —
and verifies every entry:

- **shape** — an entry (a ``## G-N · <title>`` section)
  carries its held work (``**Held work:**``), its gate
  (``**Gate:**``, or ``**Gates ...:**`` where a gate has
  parts), and its state (``**State:**``). An entry
  missing any of the three, two entries under one gate
  id, or a registry carrying no entries at all is a
  **malformed** defect, named with what is missing: a
  parse that finds nothing in a non-empty registry
  means the format drifted, and a vacuous pass over it
  would be the family's founding failure in a new coat.
- **state vocabulary** — the state word must be one of
  WAITING / RELEASED / PARKED. Any other word is an
  **unknown-state** defect, named: a state the
  vocabulary does not carry cannot be consulted at
  signal time.
- **release evidence** — a gate marked RELEASED must
  cite its releasing event on its State line: a date
  and a source (a URL, an issue or PR reference, or a
  commit sha). A RELEASED gate without that citation
  is an **uncited-release** defect, named — the
  mirror image of the failure the registry answers: a
  release standing on a report instead of a record.
  WAITING and PARKED gates need no evidence; they are
  reported as standing.
- **the override record** — an entry may carry an
  ``**Override:**`` field: the Author's word releasing
  this one gate for one signal, recorded on the entry
  (the signal gate's only override path, issue #526 —
  there is no override a caller can pass in). An
  override that cites nothing — no date, no source —
  is an **uncited-override** defect, named on the same
  principle as an uncited release: her word stands on
  a record, or it does not stand.

The section's state is ``sound`` when no defect stands,
``defective`` when any does, and ``unverified`` when
the registry could not be read — never an empty pass
over a registry the check did not read. The verdict
names every gate's state with its provenance (the
registry path and the read instant), so a go-signal
reader sees the whole board in one result, and the run
fails on any state but sound, so a signal-time
consultation can gate on the exit.

The registry path resolves in order: ``--registry
PATH`` (the explicit override) → the ``gates:`` path
setting in design/status.yaml (layered top-level /
profile exactly like ``checkpoint:``) → ``gates.md``
at the watching tree's root — the coordination root
that holds design/status.yaml, where the live registry
sits. When ``--registry`` is given the config is not
loaded at all: the registry is the run's only input,
and an unrelated config problem must not block a
signal-time read.

This check is standalone by design, where steps 1, 2,
3 and 5 wired their sections into the status packet:
the registry is main's own house-level file, consulted
at signal time — an event, not a cadence — and a
packet section would be a stale copy of a file whose
whole point is to be read fresh at the moment of the
signal. A generated report standing in for the registry
is the prose-memory failure with better formatting.
Like receipts-check (step 6), the registration is the
command; the ``gates:`` config key is declared in the
schema now, so the path has one named home rather than
a hardcoded guess in the command.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status gates-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .check import (
    gates_check,  # noqa: F401
    run_gates_check,  # noqa: F401
)
from .registry import (
    REGISTRY_REL,  # noqa: F401
    STATES,  # noqa: F401
    parse_registry,  # noqa: F401
)
from .section import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_lines,  # noqa: F401
    unverified_section,  # noqa: F401
)
