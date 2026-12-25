import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"),
)

from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions as core_definitions
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.found import Found
from gameright.core.registry import Registry
from gameright.prove import definitions, regate






def git(root, *args):
    subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )


class ReGateTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.tree = self.dir / "tree"
        self.tree.mkdir()
        git(self.tree, "init", "-q")
        git(self.tree, "config", "user.email", "seat@example.invalid")
        git(self.tree, "config", "user.name", "Seat")
        (self.tree / "a.txt").write_text("one\n", encoding="utf-8")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "base")
        self.base = subprocess.run(
            ["git", "-C", str(self.tree), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        (self.tree / "b.txt").write_text("two\n", encoding="utf-8")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "advance")
        registry = Registry()
        core_definitions.register(registry)
        definitions.register(registry)
        self.command = registry.get("prove", "re-gate")
        self.registry = registry

    def run_gate(self, found=None, **over):
        args = dict(
            root=str(self.tree), since="", main="origin/main",
            timeout=120, gates=False,
        )
        args.update(over)
        out = Reporter(io.StringIO())
        ctx = Context(
            self.command, SimpleNamespace(**args), out, self.registry
        )
        if found is None:
            found = Found(lines=["umbrella: green"], status="PASS", fields={})
        with mock.patch.object(
            regate.gate, "prove_diff", return_value=found
        ) as stub:
            status, fields = regate.re_gate(ctx)
        return status, fields, out.buffered, stub

    def test_no_since_and_no_marker_refuses(self):
        status, fields, lines, stub = self.run_gate()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-since")
        stub.assert_not_called()
        self.assertTrue(any("--since" in line for line in lines))

    def test_unresolvable_since_refuses(self):
        status, fields, _lines, stub = self.run_gate(since="nope-not-a-ref")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-since")
        stub.assert_not_called()

    def test_green_run_hands_the_union_range_and_writes_marker(self):
        status, fields, lines, stub = self.run_gate(since=self.base)
        self.assertEqual(status, "PASS")
        (call,) = stub.call_args_list
        self.assertEqual(call.kwargs["range_spec"], f"{self.base}...HEAD")
        self.assertEqual(fields["changed"], 1)
        self.assertTrue(fields["marker_written"])
        marker = regate._marker_path(self.tree)
        self.assertTrue(marker.is_file())
        ref, _main, problem = regate._read_marker(self.tree)
        self.assertEqual(problem, "")
        self.assertNotEqual(ref, self.base)

    def test_second_run_reads_the_marker(self):
        self.run_gate(since=self.base)
        status, fields, _lines, stub = self.run_gate()
        self.assertEqual(status, "PASS")
        (call,) = stub.call_args_list
        self.assertTrue(call.kwargs["range_spec"].endswith("...HEAD"))
        self.assertNotEqual(
            call.kwargs["range_spec"], f"{self.base}...HEAD"
        )

    def test_red_verdict_does_not_advance_the_marker(self):
        red = Found(lines=["umbrella: red"], status="FAIL", fields={})
        status, fields, lines, _stub = self.run_gate(found=red, since=self.base)
        self.assertEqual(status, "FAIL")
        self.assertFalse(fields["marker_written"])
        self.assertFalse(regate._marker_path(self.tree).is_file())
        self.assertTrue(
            any("does not advance" in line for line in lines)
        )

    def test_unreadable_marker_refuses(self):
        marker = regate._marker_path(self.tree)
        marker.write_text("not json\n", encoding="utf-8")
        status, fields, _lines, stub = self.run_gate()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "marker-unreadable")
        stub.assert_not_called()


class SeparateTests(unittest.TestCase):
    """The separation as a pure function of the three
    path sets (issue #1544)."""

    def test_main_only_paths_are_not_the_branchs_advance(self):
        advance, intersection, shared = regate.separate(
            ["a.py", "c.py"], ["c.py"], ["a.py"]
        )
        self.assertEqual(advance, ["a.py"])
        self.assertEqual(intersection, [])
        self.assertEqual(shared, [])

    def test_a_path_main_and_the_branch_both_touch_intersects(self):
        advance, intersection, _shared = regate.separate(
            ["b.py"], ["b.py"], ["b.py", "a.py"]
        )
        self.assertEqual(advance, [])
        self.assertEqual(intersection, ["b.py"])

    def test_a_shared_surface_main_touched_intersects_by_construction(self):
        advance, intersection, shared = regate.separate(
            ["changelog/unreleased/x.md"],
            ["changelog/unreleased/x.md"],
            ["own.py"],
        )
        self.assertEqual(advance, [])
        self.assertEqual(intersection, ["changelog/unreleased/x.md"])
        self.assertEqual(shared, ["changelog/unreleased/x.md"])

    def test_the_growth_ledgers_are_shared_surfaces(self):
        for path in (
            "design/baseline-growth.json",
            "design/baseline-growth.d/raise.md",
        ):
            self.assertTrue(regate._is_shared(path), path)
        self.assertFalse(regate._is_shared("design/other.json"))
