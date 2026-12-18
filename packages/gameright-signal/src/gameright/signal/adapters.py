"""The spine's own adapters (plan §3.4–§3.5): intake from the
systems of record that carry no Tranche 2 seat of their own.

The three Tranche 2 adapters of record stand in their own modules:
``githubadapter`` (GitHub, §3.1 — webhook-first, polling as the
reconciliation fallback), ``queue_adapter`` (the GPU queue,
§3.2), and ``runtimeadapter`` (the worker runtime, §3.3 — the
reported emissions and their observed cross-check; the interim
deriver that stood here retired onto that module under #1018,
and its name is re-exported below for its standing consumers).
This module carries the remaining two:

- the **gates registry** (§3.4): the registry file's state
  changes, re-read per poll;
- the **flag surface** (§3.5): the Author's flags, raised and
  cleared (ageing is the router's timer work, from raised_at).

Every adapter is clock-explicit: ``poll(now)`` takes the reading
time, so the scripted suite drives time rather than waiting for
it. A poll adapter's first poll establishes its baseline silently
— movement is what changes after the baseline, which is what
keeps a fresh deployment from firing a signal for all of history.
"""

from __future__ import annotations

from .envelope import make_event
from .runtimeadapter import RuntimeAdapter  # noqa: F401 — the adapter
# of record for the runtime (§3.3), re-exported: the spine's
# consumers read it through this module, as they always have.
from .sources import FlagRecord, GateRecord


class GatesAdapter:
    """Gate movement (§3.4): the registry file's state changes."""

    name = "gates"

    def __init__(self, source):
        self.source = source
        self._baseline = False
        self._states: dict[str, str] = {}
        self._changes: dict[str, int] = {}

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        for gate in self.source.gates():
            prev = self._states.get(gate.gate_id)
            if prev is not None and prev != gate.state and not first:
                self._changes[gate.gate_id] = self._changes.get(gate.gate_id, 0) + 1
                events.append(make_event(
                    "gate.changed", occurred_at=now, observed_at=now, provenance="observed",
                    source_key=f"gates:{gate.gate_id}:{gate.state}:{self._changes[gate.gate_id]}",
                    source_record=gate.record_dict(), ingress=self.name,
                    refs={"gate": gate.gate_id, "from": prev, "to": gate.state},
                    summary=f"Gate {gate.gate_id} {prev} → {gate.state}: {gate.title}",
                ))
            self._states[gate.gate_id] = gate.state
        self._baseline = True
        return events


class FlagsAdapter:
    """The Author's flags on the studio surface (§3.5): raised and
    cleared. Ageing is the router's timer work, from raised_at."""

    name = "flags"

    def __init__(self, source, principal_persons: tuple[str, ...] = ()):
        self.source = source
        self.principal_persons = principal_persons
        self._baseline = False
        self._seen: dict[str, bool] = {}

    def poll(self, now: float) -> list:
        events = []
        first = not self._baseline
        for flag in self.source.flags():
            prev_resolved = self._seen.get(flag.flag_id)
            if prev_resolved is None:
                if not first:
                    events.append(self._flag_event("flag.raised", flag, flag.raised_at, now))
            elif not prev_resolved and flag.resolved:
                events.append(self._flag_event("flag.cleared", flag, now, now))
            self._seen[flag.flag_id] = flag.resolved
        self._baseline = True
        return events

    def _flag_event(self, type: str, flag: FlagRecord, occurred: float, now: float):
        return make_event(
            type, occurred_at=occurred, observed_at=now, provenance="observed",
            source_key=f"flags:{flag.flag_id}:{type.rsplit('.', 1)[-1]}:{occurred:.3f}",
            source_record=flag.record_dict(), ingress=self.name,
            refs={"flag": flag.flag_id, "person": flag.person,
                  "principal_flag": flag.person in self.principal_persons, "subject": flag.subject},
            summary=f"Flag {flag.flag_id} {type.rsplit('.', 1)[-1]} by {flag.person} ({flag.subject})",
        )
