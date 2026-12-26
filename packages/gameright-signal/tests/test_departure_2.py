from __future__ import annotations
from departurekit import *  # noqa: F401,F403
import io
import sys
from pathlib import Path
from gameright.signal.departure import (  # noqa: E402
    DEPARTED, GRACEFUL_EXIT, main, open_and_supervise, supervise,
)
from gameright.signal.journal import SqliteJournal  # noqa: E402


class Departure_part2:
    def test_main_appends_one_and_prints_no_path(self):
        path = Path(self._tmpdir.name) / "cli.db"
        out, err = io.StringIO(), io.StringIO()
        old = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            code = main([
                "--journal", str(path), "--pid", str(2**31 - 1),
                "--client", "seat", "--desk", "Build",
            ])
        finally:
            sys.stdout, sys.stderr = old
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), "departure appended\n")
        self.assertEqual(err.getvalue(), "")
        journal = SqliteJournal(path)
        try:
            types = [event.type for _, event in journal.read().events]
        finally:
            journal.close()
        self.assertEqual(types, [DEPARTED])
