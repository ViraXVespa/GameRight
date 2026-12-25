from __future__ import annotations
import argparse
import json
import time
from pathlib import Path
from .drivers import adapter_for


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
        from ..journal import open_journal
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
