"""The Surface Adapter (GR #1723): one app per surface, its
governing logics uniform, its surface difference carried
entirely by swappable drivers on both sides of the journal.

The design of record (GR #1721), in the Author's distillation:

    Surface Input -> Made ingestible -> Logged to Journal
    Journal Event -> Made ingestible -> Surface Processes NOTIFY

    The Made Ingestible step is the swappable drivers.

This module is the app. It owns the governing logics every
surface shares and none of its logic knows which surface it
serves:

- **the poll cycle's shape** — read the surface's input past
  the kept cursor, make each record ingestible, dedupe on
  the event's source identity within the process, append to
  the journal where a journal stands attached;
- **the cursor's keeping** — the frontier is the app's
  state, advanced only over the ground a read returned, and
  carried in a JSON shape so a process can persist it beside
  its deployment and resume where it stopped;
- **the notify cycle's shape** — a journal event is made
  ingestible by the surface's realization driver and, where
  a delivery stands attached, delivered in the notice form,
  its accompanying fields riding the notice whole.

A driver knows one surface. An ingestion driver reads its
surface's input and makes each record an envelope event; a
realization driver makes a journal event into the surface's
notice. A surface may carry either half or both. A new
surface is added by writing its drivers and registering
their factory in ``DRIVER_FACTORIES`` — never by forking
this app (the card's acceptance, in executable form).

The first driver set is Muse's (``musedriver``); the
Grok Build set (``grokdriver``, GR #1749) stands
registered beside it, carrying the ingestion half. The
Monitor's ingestion logic (GR #1724) builds on the
ingestion driver's shape; the Realizer's response machinery
(GR #1725) builds on the notice form and stands in
``surfacerealizer``. This module carries the app and the
interface both halves stand on.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SurfaceNotice:
    """A journal event made ingestible to a surface: the
    uniform NOTIFY form the realization drivers produce and
    the Realizer (GR #1725) answers. ``target`` names the
    surface-side address the notice is for, where the
    driver's surface has one (a session, a workspace); the
    event's own refs ride whole. ``fields`` carries the
    event's accompanying fields whole (see
    ``accompanying_fields``): what accompanied the journal
    entry reaches the surface's processes beside the notice,
    never dropped at the realization door — the app fills
    what a driver leaves unset, so the carriage is a
    property of the machinery, not of each driver's care."""

    surface: str
    kind: str
    event_type: str
    summary: str
    refs: dict = field(default_factory=dict)
    target: str = ""
    fields: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "surface": self.surface, "kind": self.kind,
            "event_type": self.event_type, "summary": self.summary,
            "refs": self.refs, "target": self.target,
            "fields": self.fields,
        }


#: The envelope's accompanying fields (GR #1725): the named
#: optional fields an event may carry beside its identity
#: and its refs — the authored viewer line, the worker's
#: work label, its GUIP phase, its door.
ACCOMPANYING_FIELDS = ("line", "label", "phase", "door")


def accompanying_fields(event) -> dict:
    """What accompanied a journal entry, in the form the
    notice carries it: each accompanying field the event
    carries, and the entry's flags value — the flags enum a
    processing check writes to accompany a text entry (the
    Author's direction on GR #1730: a flags value written to
    the journal accompanying the entry, wired to flourish
    effects in the signal page when a received-message
    NOTIFY triggers for viewers) — lifted out of refs to the
    fields' own name, where one rides. Refs ride whole on
    the notice beside the fields; the lift names the one
    value display-side wiring reads by name, so it stands in
    one named place on every notice, whatever driver shaped
    it, and the page-side wiring has something whole to
    consume."""
    fields = {}
    for name in ACCOMPANYING_FIELDS:
        value = getattr(event, name, "")
        if value:
            fields[name] = value
    flags = event.refs.get("flags")
    if flags:
        fields["flags"] = flags
    return fields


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


def register_driver(surface: str, factory) -> None:
    DRIVER_FACTORIES[surface] = factory


def adapter_for(surface: str, **kwargs) -> SurfaceAdapter:
    """Build the Adapter for a named surface from its
    registered drivers — the same app, whatever the surface."""
    if surface not in DRIVER_FACTORIES:
        if surface == "muse":
            from . import musedriver  # noqa: F401 — registers itself
        elif surface == "grok-build":
            from . import grokdriver  # noqa: F401 — registers itself
    factory = DRIVER_FACTORIES.get(surface)
    if factory is None:
        raise ValueError(
            f"no drivers stand registered for surface {surface!r} — "
            "a surface is added by writing its drivers and registering "
            "their factory, never by forking the app")
    return factory(**kwargs)


def _load_cursor(state: str | None):
    if state and Path(state).is_file():
        return json.loads(Path(state).read_text(encoding="utf-8")).get("cursor")
    return None


def _save_cursor(state: str | None, cursor) -> None:
    if state:
        Path(state).write_text(
            json.dumps({"cursor": cursor}, indent=1, sort_keys=True),
            encoding="utf-8")


def main(argv=None) -> int:
    """The process form: one Adapter process for one
    surface. Each cycle polls the surface into the journal
    and prints the notices its realization derives, one
    JSON line each, with a cycle result line after. With
    --interval the process stands and cycles; without, it
    runs one cycle and exits."""
    parser = argparse.ArgumentParser(prog="gameright signal adapter")
    parser.add_argument("--surface", default="muse")
    parser.add_argument("--root", default=None,
                        help="the surface's input root (the driver's default if unnamed)")
    parser.add_argument("--journal", default=None,
                        help="journal path to append to (without one, events are derived, not appended)")
    parser.add_argument("--state", default=None,
                        help="cursor state file, kept across cycles and restarts")
    parser.add_argument("--interval", type=float, default=0.0,
                        help="seconds between cycles; 0 runs one cycle")
    args = parser.parse_args(argv)

    journal = None
    if args.journal:
        from .journal import open_journal
        journal = open_journal(args.journal)
    adapter = adapter_for(
        args.surface, root=args.root, journal=journal,
        deliver=lambda notice: print(json.dumps(notice.to_dict(), sort_keys=True)),
        cursor=_load_cursor(args.state))
    try:
        while True:
            events, notices = adapter.cycle(time.time())
            _save_cursor(args.state, adapter.cursor)
            print(f"ADAPTER surface={args.surface} ingested={len(events)} "
                  f"notified={len(notices)}")
            if not args.interval:
                break
            time.sleep(args.interval)
    finally:
        if journal is not None:
            journal.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
