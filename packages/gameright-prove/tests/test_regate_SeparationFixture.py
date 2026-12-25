import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions as core_definitions
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.found import Found
from gameright.core.registry import Registry
from gameright.prove import definitions, regate
from test_regate_ReGateTests import git


class SeparationFixture(unittest.TestCase):
    """A seat branch gated at a marker, then main moves
    under it and the seat merges up (issue #1544)."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.tree = self.dir / "tree"
        self.tree.mkdir()
        git(self.tree, "init", "-q", "-b", "main")
        git(self.tree, "config", "user.email", "seat@example.invalid")
        git(self.tree, "config", "user.name", "Seat")
        self.write("a.txt", "base\n")
        self.write("b.txt", "l1\nl2\nl3\nl4\nl5\n")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "base")
        self.base = subprocess.run(
            ["git", "-C", str(self.tree), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        git(self.tree, "checkout", "-q", "-b", "seat")
        self.write("b.txt", "branch l1\nl2\nl3\nl4\nl5\n")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "branch change")
        registry = Registry()
        core_definitions.register(registry)
        definitions.register(registry)
        self.command = registry.get("prove", "re-gate")
        self.registry = registry
        # The first gate, green: the marker lands on the
        # branch head with main's point recorded.
        status, fields, _lines, _stub = self.run_gate(since=self.base)
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["marker_written"])

    def write(self, name, text):
        path = self.tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_gate(self, found=None, **over):
        args = dict(
            root=str(self.tree), since="", main="main",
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

    def main_advances(self, name, text):
        git(self.tree, "checkout", "-q", "main")
        self.write(name, text)
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", f"main: {name}")
        git(self.tree, "checkout", "-q", "seat")
        git(self.tree, "merge", "-q", "--no-edit", "main")

    def head(self):
        return subprocess.run(
            ["git", "-C", str(self.tree), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def test_a_disjoint_merge_up_carries_and_advances_the_marker(self):
        self.main_advances("c.txt", "main's own landing\n")
        status, fields, lines, stub = self.run_gate()
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["carried"])
        stub.assert_not_called()
        self.assertTrue(any("carries" in line for line in lines))
        ref, main, problem = regate._read_marker(self.tree)
        self.assertEqual(problem, "")
        self.assertEqual(ref, self.head())
        self.assertNotEqual(main, "")

    def test_a_merge_up_touching_the_branchs_path_scopes_to_it(self):
        # Main edits the branch's file at the far end from
        # the branch's own edit, so the merge is clean and
        # the path stands on both sides of the span.
        self.main_advances("b.txt", "l1\nl2\nl3\nl4\nmain l5\n")
        status, fields, lines, stub = self.run_gate()
        self.assertEqual(status, "PASS")
        self.assertFalse(fields.get("carried", False))
        (call,) = stub.call_args_list
        self.assertEqual(call.kwargs["range_spec"], "main...HEAD")
        self.assertEqual(call.kwargs["scope_paths"], ["b.txt"])
        self.assertEqual(fields["intersection"], 1)
        self.assertEqual(fields["branch_changed"], 0)
        self.assertTrue(any("intersection" in line for line in lines))

    def test_a_merge_up_carrying_changelog_fragments_scopes_to_them(self):
        """PR #2583 merge-up 2's shape (issue #1544): main
        lands two changelog fragments over the span. They
        are the base's own — never the branch's advance —
        and as a shared surface they scope the judgment
        to themselves, in delta form, no hand act."""
        git(self.tree, "checkout", "-q", "main")
        self.write("changelog/unreleased/one.md", "one\n")
        self.write("changelog/unreleased/two.md", "two\n")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "main: two entries")
        git(self.tree, "checkout", "-q", "seat")
        git(self.tree, "merge", "-q", "--no-edit", "main")
        status, fields, _lines, stub = self.run_gate()
        self.assertEqual(status, "PASS")
        (call,) = stub.call_args_list
        self.assertEqual(fields["branch_changed"], 0)
        self.assertEqual(
            call.kwargs["scope_paths"],
            ["changelog/unreleased/one.md",
             "changelog/unreleased/two.md"],
        )

    def test_a_branch_advance_beside_a_disjoint_merge_up_scopes_to_it(self):
        self.write("d.txt", "a cure after the marker\n")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "branch cure")
        self.main_advances("c.txt", "main's own landing\n")
        status, fields, _lines, stub = self.run_gate()
        self.assertEqual(status, "PASS")
        (call,) = stub.call_args_list
        self.assertEqual(call.kwargs["scope_paths"], ["d.txt"])
        self.assertEqual(fields["branch_changed"], 1)
        self.assertEqual(fields["intersection"], 0)

    def test_a_marker_without_a_main_point_falls_back_to_the_union(self):
        marker = regate._marker_path(self.tree)
        ref, _main, _problem = regate._read_marker(self.tree)
        marker.write_text(
            '{"ref": "%s"}\n' % ref, encoding="utf-8"
        )
        self.write("d.txt", "a cure after the marker\n")
        git(self.tree, "add", ".")
        git(self.tree, "commit", "-q", "-m", "branch cure")
        status, fields, lines, stub = self.run_gate()
        self.assertEqual(status, "PASS")
        (call,) = stub.call_args_list
        self.assertEqual(call.kwargs["range_spec"], f"{ref}...HEAD")
        self.assertNotIn("scope_paths", call.kwargs)
        self.assertTrue(any("cannot be separated" in line for line in lines))
        # The green fallback writes the main point the
        # next run separates against.
        _ref, main, _problem = regate._read_marker(self.tree)
        self.assertNotEqual(main, "")


if __name__ == "__main__":
    unittest.main()
