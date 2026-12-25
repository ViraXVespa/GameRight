"""The restored demo doc actions (issue #1942): `doc task compact`,
`doc patch check` and `doc tunable range`.

Compact is pinned on the demo's own fixture (done units collapse,
their tried/failed/baseline lines go, protected lines stay, and a
second pass changes nothing) and through the CLI; patch check is
pinned as the load-graph verdict; range is pinned writing a Range
column, refusing a Live value outside the range, and refusing a
table with no range column.
"""
from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core import cli
from gameright.doc import taskcompact

FIXTURE = """# T

id: t
status: active
units: a, b
done: a

## Intent
Make the thing.

## Unit a
Landed in 1a2b3c4d. Result: walls draw in 4 ms.
Tried the old atlas for a; it failed.
Vira decided: keep the 2x scale.

## Notes
- Tried pooling for a: no gain.
- Tried pooling for b: pending.
- Baseline a: 9 ms.
- Is b still needed?
- Failed on a once, but Vira approved the retry.
"""


def run_cli(argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = cli.main(argv)
    return code, out.getvalue()


class RestoredDocActions(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "design" / "tasks").mkdir(parents=True)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_compact_matches_the_demo_fixture(self):
        got = taskcompact.compact(FIXTURE, ["a"], ["a", "b"])
        for must in ("units: a, b", "## Intent\nMake the thing.", "- a 1a2b3c4d: walls draw in 4 ms.",
                     "Vira decided: keep the 2x scale.", "Tried pooling for b", "Is b still needed?",
                     "Vira approved the retry", "## Done units"):
            self.assertIn(must, got)
        for gone in ("Tried pooling for a", "Baseline a", "Tried the old atlas", "## Unit a"):
            self.assertNotIn(gone, got)
        self.assertEqual(taskcompact.compact(got, ["a"], ["a", "b"]), got)
        self.assertEqual(taskcompact.split_units("[a, b]"), ["a", "b"])

    def test_compact_through_the_cli(self):
        path = self.write("design/tasks/t.md", FIXTURE.replace("status: active", "owner: bot\nstatus: active\ndone-when: it works"))
        code, out = run_cli(["doc", "task", "compact", "--id", "t", "--root", str(self.root)])
        self.assertEqual(code, 0, out)
        self.assertIn("## Done units", path.read_text(encoding="utf-8"))
        code, out = run_cli(["doc", "task", "compact", "--id", "t", "--root", str(self.root)])
        self.assertIn("(no change)", out)

    def test_patch_check_reports_load_graph(self):
        code, out = run_cli(["doc", "patch", "check", "--root", str(self.root)])
        self.assertIn("patch check: gameright prove load-graph", out)
        self.assertIn("RESULT", out)

    def test_range_writes_the_range_column(self):
        path = self.write("design/tunables.md",
                          "# Tunables\n\n## Movement\n\n| Key | Live | Range |\n|---|---|---|\n| move_speed | 5 | 0..8 |\n")
        code, out = run_cli(["doc", "tunable", "range", "--key", "move_speed", "--min", "0", "--max", "10",
                             "--step", "1", "--root", str(self.root)])
        self.assertEqual(code, 0, out)
        self.assertIn("| move_speed | 5 | 0..10, step 1 |", path.read_text(encoding="utf-8"))
        code, out = run_cli(["doc", "tunable", "range", "--key", "move_speed", "--min", "6", "--max", "10",
                             "--root", str(self.root)])
        self.assertNotEqual(code, 0, out)
        self.assertIn("outside", out)

    def test_range_refuses_a_table_without_range_columns(self):
        self.write("design/tunables.md", "# Tunables\n\n## Movement\n\n| Key | Live |\n|---|---|\n| move_speed | 5 |\n")
        code, out = run_cli(["doc", "tunable", "range", "--key", "move_speed", "--min", "0", "--max", "10",
                             "--root", str(self.root)])
        self.assertNotEqual(code, 0, out)
        self.assertIn("no Range column", out)


if __name__ == "__main__":
    unittest.main()
