"""The signal gate (incorporation slice 1, issue #526).

The approval-gates registry and its check exist
(``gameright.core.statusgates``, issue #518): the
registry is the machine-readable source, and the
check verifies it fresh. What they did not have was a
place on the path of the act they guard. A go-signal —
settled-build, release, shoot, send, publish — was a
prose message main composed, and consulting the
registry was a step main had to remember to take. On
2026-12-13 the trailer shoot's signal went out on a
desk's completion report while the Author's
certification gate stood WAITING; the registry was
seeded afterwards, from the correction.

This command puts the check on the artefact's path:
``gameright status signal --kind <kind> --work <the
work>`` runs the gates read fresh and **prints the
signal text itself**, carrying the gate's citation —
the text main relays is the text the checked path
produced, so there is no unchecked signal to send.
The resolution:

- the registry is read fresh in this run, and the
  gates-check verdict over it is computed from the
  same parse: an unreadable registry is unverified
  and refuses, and a defective one (a malformed entry,
  an unknown state, an uncited release or override)
  refuses outright — a board that cannot be read in
  its own shape cannot be consulted for a signal.
- the named work is matched against every gate's
  title and held work (a case-insensitive substring
  match over the entry's own words; the registry is
  small and kept by hand, and a match the reader
  cannot see coming would be a trap, not a gate).
  Every matching gate must stand RELEASED with its
  releasing event cited, or carry the Author's word
  recorded on its entry as a cited ``Override:``
  field. A matching WAITING or PARKED gate without
  one refuses, naming the gate, its state, and what
  releases it. No matching gate is a pass, stated on
  the signal's face: the registry was read and names
  nothing against the work — the design's honest
  remainder (a gate never entered is invisible to
  every check) is printed, not hidden.

**The override has no caller side.** The verdict on
#526 settled the end-state: no override except the
Author's word, recorded on the entry. This command
takes no override argument and grants none; it reads
the ``Override:`` field the registry entry carries,
and an override that cites nothing is a registry
defect (statusgates names it), not a signal.

**Modes — a declared state, not a code edit.** The
gate's mode is declared in design/status.yaml under
``signal:`` (``mode: shadow`` or ``mode: binding``,
layered top-level / profile like ``gates:``), or
named for one run with ``--mode``. Undeclared, the
mode is **shadow**: the run prints what it would
print or refuse, framed as advice, and passes either
way — main invokes it, compares its verdict against
the signal it was about to send, and the disagreement
is visible in the open. In **binding** mode the
printed text is the signal and a refusal fails the
run: there is no signal text in a refusal's output,
so there is nothing to relay. The design's stop
condition rides on the declaration: two false
refusals in shadow send the mode back to shadow by
editing the config line, never the code.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status signal`` is a **read** — it writes nothing
and moves no watermark; it prints text, and printing
is not a write to any surface the house keeps.
"""
from __future__ import annotations
from .gates import (
    KINDS,  # noqa: F401
    match_gates,  # noqa: F401
)
from .signal import (
    run_signal,  # noqa: F401
    signal,  # noqa: F401
)
