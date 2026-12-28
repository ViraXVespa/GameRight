from __future__ import annotations
import importlib
from .notices import accompanying_fields


class IngestionDriver:
    """One surface's made-ingestible step, inbound. ``read``
    returns the surface's new raw records past ``cursor``
    and the cursor advanced over exactly that ground;
    ``make_ingestible`` turns one raw record into an
    envelope event, or None where the record carries no
    movement. The cursor is the driver's own shape; the app
    only keeps it."""

    surface: str = ""

    def read(self, cursor):
        raise NotImplementedError

    def make_ingestible(self, raw, now: float):
        raise NotImplementedError


class RealizationDriver:
    """One surface's made-ingestible step, outbound:
    ``make_surface`` turns a journal event into the
    surface's notice, or None where the event is not for
    this surface's processes."""

    surface: str = ""

    def make_surface(self, event):
        raise NotImplementedError


class SurfaceAdapter:
    """The app: one process per surface, governing logics
    uniform, drivers swappable. A journal with the standing
    shape (any object carrying ``append(event)``) may be
    attached; poll() then appends every event it derives
    and still returns them. A delivery callable may be
    attached; notify() then delivers every notice it
    derives and still returns them."""

    def __init__(self, surface: str, ingestion: IngestionDriver | None = None,
                 realization: RealizationDriver | None = None,
                 journal=None, deliver=None, cursor=None):
        self.surface = surface
        self.ingestion = ingestion
        self.realization = realization
        self.journal = journal
        self.deliver = deliver
        self._cursor = cursor
        self._seen: set[str] = set()

    @property
    def cursor(self):
        """The kept frontier, in the driver's JSON shape —
        the process persists it and hands it back at start."""
        return self._cursor

    def poll(self, now: float) -> list:
        """One Monitor cycle: read the surface, make its
        records ingestible, append them to the journal.
        Within one process a movement is derived once: the
        derived keys are the app's scaffolding, and across
        processes the journal's idempotent append on the
        dedupe key is the backstop (the standing discipline,
        as the runtime adapter states it)."""
        if self.ingestion is None:
            return []
        raw_records, new_cursor = self.ingestion.read(self._cursor)
        events = []
        for raw in raw_records:
            event = self.ingestion.make_ingestible(raw, now)
            if event is None or event.dedupe_key in self._seen:
                continue
            self._seen.add(event.dedupe_key)
            if self.journal is not None:
                self.journal.append(event)
            events.append(event)
        self._cursor = new_cursor
        return events

    def notify(self, events) -> list:
        """One Realizer cycle: make each journal event
        ingestible to the surface and deliver its notice.
        The event's accompanying fields ride the notice
        whole: the app fills each field the driver left
        unset from the event itself, so no driver's notice
        drops what accompanied the entry (GR #1725)."""
        if self.realization is None:
            return []
        notices = []
        for event in events:
            notice = self.realization.make_surface(event)
            if notice is None:
                continue
            for name, value in accompanying_fields(event).items():
                notice.fields.setdefault(name, value)
            if self.deliver is not None:
                self.deliver(notice)
            notices.append(notice)
        return notices

    def cycle(self, now: float, events=()) -> tuple[list, list]:
        """One process cycle in both directions: poll the
        surface into the journal, then realize the given
        journal events (a process's journal read is its own
        wiring; with none given, the cycle realizes the
        events its own poll just appended)."""
        polled = self.poll(now)
        return polled, self.notify(list(events) or polled)


#: The driver registry: surface name -> factory. A factory
#: takes (root=None, journal=None, deliver=None, cursor=None)
#: and returns the surface's SurfaceAdapter. Registering a
#: factory is the whole act of adding a surface.
DRIVER_FACTORIES: dict = {}

#: surface name -> its declared setup (GR #2322): shape, desk
#: and the credential method that verifies its identity.
DRIVER_SETUPS: dict = {}

_BUILTIN = {"muse": "musedriver", "grok-build": "grokdriver",
            "grok-bot": "grokbotdriver", "grok-build-cloud": "clouddriver"}


def register_driver(surface: str, factory, *, shape: str = "local", desk: str = "",
                    credential: str = "github-device") -> None:
    DRIVER_FACTORIES[surface] = factory
    DRIVER_SETUPS[surface] = {"surface": surface, "shape": shape,
                              "desk": desk or surface, "credential": credential}


def _load_builtin(surface: str) -> None:
    if surface not in DRIVER_FACTORIES and surface in _BUILTIN:
        importlib.import_module(f"..{_BUILTIN[surface]}", __package__)


def known_surfaces() -> list[str]:
    return sorted(set(_BUILTIN) | set(DRIVER_FACTORIES))


def driver_setup(surface: str) -> dict:
    """The setup the selected driver declares."""
    _load_builtin(surface)
    if surface not in DRIVER_SETUPS:
        raise ValueError(f"no driver stands registered for surface {surface!r}; "
                         f"known: {', '.join(known_surfaces())}")
    return dict(DRIVER_SETUPS[surface])


def adapter_for(surface: str, **kwargs) -> SurfaceAdapter:
    """Build the Adapter for a named surface from its
    registered drivers — the same app, whatever the surface."""
    _load_builtin(surface)
    factory = DRIVER_FACTORIES.get(surface)
    if factory is None:
        raise ValueError(
            f"no drivers stand registered for surface {surface!r} — "
            "a surface is added by writing its drivers and registering "
            "their factory, never by forking the app")
    return factory(**kwargs)
