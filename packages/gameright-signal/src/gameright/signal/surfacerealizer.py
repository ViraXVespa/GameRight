"""The Surface Realizer (GR #1725): the Surface Adapter's
outbound half as a standing consumer — consumption contained
in the per-surface Adapter, with no central consumer tier
standing between the journal and the surface's processes.

The design of record (GR #1721), in the Author's naming:
the Realizer is the part that "converts uniform NOTIFY
events into predictable agentic responses from the
configured surface." Her flow law (GR #1727) states the
consumption's terms: the writes themselves are the triggers;
the only direct reads are a consuming app's start pull
through prepared views; and consumption is contained within
the per-surface app. The built system's central consumers —
the board router, the reconciler, the wiring consumer —
stand against that containment; each one's disposition
under this design stands recorded on GR #1725's face.

This module owns the consumption's governing logics,
uniform on every surface; the surface's difference rides
its realization driver, in the Adapter's landed shape
(GR #1723):

- **the start pull** — a Realizer with no kept cursor
  stands its cursor at the journal's head, read as the
  tail's one row: standing state is the prepared views'
  business, and the Realizer realizes what lands from its
  start. A kept cursor resumes after it, realizing what
  landed while the Realizer stood down.
- **the consume cycle** — read the journal's delta past
  the kept cursor (the read the journal's own NOTIFY
  payload names: from the seq the consumer holds), realize
  each event through the surface's driver by the Adapter's
  notify cycle, deliver each notice as the surface's
  response, and advance the cursor over exactly the ground
  the read returned. A declined event is consumed with its
  ground — the decline is the driver's answer, not a
  re-read owed. A row that cannot be read as an event is a
  dead letter: named in the cycle's result, never silently
  skipped (§12), and the cursor passes it.
- **the push form** — where the journal pushes (the
  Postgres store's ``subscribe``), ``follow`` drives the
  consume cycle from the appended-row notices themselves.
  Where it cannot — the SQLite backend, no cross-process
  push (the bound GR #1729 named) — the standing process
  polls the consume cycle on its interval: a delta read
  past a kept cursor, never a whole-pool re-read — the
  backend's own stated corresponding form, named, not
  papered over.

The cursor is a journal seq in a JSON shape — the Adapter's
cursor keeping, on the outbound side. The event's
accompanying fields ride each notice whole
(``surfaceadapter.accompanying_fields``). What a notice
*does* at the surface is the surface's: the Realizer
delivers it in the surface's shape, through the delivery
the process wires, and no more.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .surfaceadapter import adapter_for


class SurfaceRealizer:
    """One surface's consumption of the journal, contained
    in its Adapter. The realization driver and the delivery
    ride the surface's ``SurfaceAdapter`` (``adapter_for``
    builds it); the journal is any store carrying the
    journal interface's reads (``read`` / ``tail``, and
    ``subscribe`` where the store pushes). ``cursor`` is
    the last realized seq, where a process kept one; None
    stands unstarted."""

    name = "surfacerealizer"

    def __init__(self, adapter, journal, *, cursor=None):
        self.adapter = adapter
        self.journal = journal
        self._cursor = cursor

    @property
    def surface(self) -> str:
        return self.adapter.surface

    def frontier(self):
        """The kept seq cursor — the state a process
        persists beside its deployment and hands back at
        start, so a restart resumes the consumption where
        it stopped."""
        return self._cursor

    def start(self) -> int:
        """The start pull: stand the cursor at the journal's
        head where none is kept, read as the tail's one
        row — a start pull in the flow law's form, never
        the pool retrieved and filtered. A kept cursor
        stands as it was handed in."""
        if self._cursor is None:
            read = self.journal.tail(1)
            seqs = [seq for seq, _event in read.events]
            seqs += [seq for seq, _detail in read.dead_letters]
            self._cursor = max(seqs) if seqs else 0
        return self._cursor

    def consume(self, limit: int | None = None) -> tuple[list, list]:
        """One Realizer cycle over the journal's new events:
        read the delta past the kept cursor, realize each
        event through the surface's driver (the Adapter's
        notify cycle delivers each notice), and advance the
        cursor over exactly the ground the read returned.
        Returns (notices, dead_letters)."""
        if self._cursor is None:
            self.start()
        read = self.journal.read(from_seq=self._cursor + 1, limit=limit)
        notices = self.adapter.notify([event for _seq, event in read.events])
        ground = [seq for seq, _event in read.events]
        ground += [seq for seq, _detail in read.dead_letters]
        if ground:
            self._cursor = max(ground)
        return notices, list(read.dead_letters)

    def follow(self, timeout: float | None = None):
        """The push form: drive consume cycles from the
        journal's appended-row notices — each notice wakes a
        delta read from the held cursor, and each cycle's
        (notices, dead_letters) is yielded in its turn. A
        journal that cannot push is refused in plain words,
        with the standing form on it named."""
        subscribe = getattr(self.journal, "subscribe", None)
        if subscribe is None:
            raise ValueError(
                "this journal cannot push — it carries no subscribe; "
                "the Realizer's standing form on such a journal is the "
                "consume cycle polled on an interval (the SQLite "
                "default's corresponding form), a delta read past a "
                "kept cursor, never a whole-pool re-read")
        if self._cursor is None:
            self.start()
        for _notice in subscribe(timeout=timeout):
            yield self.consume()


def realizer_for(surface: str, journal, **kwargs) -> SurfaceRealizer:
    """Build the Realizer for a named surface from its
    registered drivers — the same Adapter app, whatever the
    surface; an unregistered surface is refused in plain
    words by the registry."""
    return SurfaceRealizer(adapter_for(surface, **kwargs), journal)


def _load_cursor(state: str | None):
    if state and Path(state).is_file():
        data = json.loads(Path(state).read_text(encoding="utf-8"))
        cursor = data.get("notify_cursor")
        return int(cursor) if cursor is not None else None
    return None


def _save_cursor(state: str | None, cursor) -> None:
    if state:
        Path(state).write_text(
            json.dumps({"notify_cursor": cursor}, indent=1, sort_keys=True),
            encoding="utf-8")


def main(argv=None) -> int:
    """The process form: one Realizer process for one
    surface. The start pull stands the cursor (a kept state
    file's cursor resumes), then each cycle realizes the
    journal's new events and prints their notices, one JSON
    line each, with a cycle result line after. On a journal
    that pushes, the appended-row notices drive the cycles;
    on one that cannot, --interval stands the process
    polling its consume cycle, and without it the process
    runs one cycle and exits."""
    parser = argparse.ArgumentParser(prog="gameright signal realizer")
    parser.add_argument("--surface", default="muse")
    parser.add_argument("--root", default=None,
                        help="the surface's root (the driver's default)")
    parser.add_argument("--journal", required=True,
                        help="the journal to consume")
    parser.add_argument("--state", default=None,
                        help="seq cursor state file, kept across cycles")
    parser.add_argument("--interval", type=float, default=0.0,
                        help="seconds between consume cycles on a journal that cannot push; 0 runs one cycle")
    parser.add_argument("--timeout", type=float, default=None,
                        help="on a pushing journal, end the follow after this many quiet seconds")
    args = parser.parse_args(argv)

    from .journal import open_journal

    journal = open_journal(args.journal)
    realizer = realizer_for(
        args.surface, journal, root=args.root,
        deliver=lambda notice: print(json.dumps(notice.to_dict(), sort_keys=True)),
        cursor=_load_cursor(args.state))
    realizer.start()
    _save_cursor(args.state, realizer.frontier())

    def run_cycle() -> tuple[list, list]:
        notices, dead = realizer.consume()
        for seq, detail in dead:
            print(f"DEAD LETTER seq={seq}: {detail}")
        print(f"REALIZER surface={args.surface} realized={len(notices)} "
              f"dead_letters={len(dead)} cursor={realizer.frontier()}")
        _save_cursor(args.state, realizer.frontier())
        return notices, dead

    try:
        if hasattr(journal, "subscribe"):
            for notices, dead in realizer.follow(timeout=args.timeout):
                for seq, detail in dead:
                    print(f"DEAD LETTER seq={seq}: {detail}")
                print(f"REALIZER surface={args.surface} realized={len(notices)} "
                      f"dead_letters={len(dead)} cursor={realizer.frontier()}")
                _save_cursor(args.state, realizer.frontier())
        else:
            while True:
                run_cycle()
                if not args.interval:
                    break
                time.sleep(args.interval)
    finally:
        journal.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
