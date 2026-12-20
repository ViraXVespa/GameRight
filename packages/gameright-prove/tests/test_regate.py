"""``gameright prove re-gate`` (issue #1480): the
delta-scoped re-gate — the refusals (no --since and no
marker, an unresolvable --since, a marker that cannot
be read), the range the umbrella is handed (the union
delta <since>...HEAD over a real git fixture), the
delta's two counts, and the marker's discipline: it
advances to HEAD on a green verdict and does not move
on red. The umbrella itself is stubbed at its seam —
its selection has its own suites; what stands here is
the re-gate's own machinery.
"""
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"),
)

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
            regate, "prove_diff", return_value=found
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
        ref, problem = regate._read_marker(self.tree)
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


if __name__ == "__main__":
    unittest.main()
