from __future__ import annotations
from ..sources import WorkerRecord
from .records import _TYPE_ORDER
from .observed import RuntimeObserved
from .reports import RuntimeReports


class RuntimeAdapter(RuntimeObserved, RuntimeReports):
    """Worker lifecycle (§3.3): reported emissions from the
    dispatch/finish wrappers, cross-checked by the observed poll
    over the runtime source. The adapter of record for the
    runtime; the spine's interim deriver in ``adapters.py``
    retires onto this module."""

    name = "runtime"

    def __init__(self, source=None, *, sink=None, emissions_path=None):
        self.source = source
        self.sink = sink
        self.emissions_path = emissions_path
        self.intake_errors = 0
        self.intake_ignored = 0
        self._baseline = False
        self._seen: dict[str, WorkerRecord] = {}
        self._derived: set[str] = set()
        self._finish_derived: set[str] = set()
        self._missed: set[tuple[str, float]] = set()
        self._emission_offset: int | None = None

    # -- the reported seam: the wrappers' derivers ----------------


    # -- the reported intake: the wrappers' emission log ----------


    # -- the observed cross-check ---------------------------------


    # -- the poll --------------------------------------------------

    def poll(self, now: float) -> list:
        events = []
        if self.emissions_path is not None:
            events.extend(self._poll_emissions(now))
        events.extend(self._poll_observed(now))
        events.sort(key=lambda e: (e.occurred_at, _TYPE_ORDER.get(e.type, 9)))
        if self.sink is not None:
            for event in events:
                self.sink.append(event)
        return events
