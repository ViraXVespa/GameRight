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

Issue #1544 adds the separation: the marker's main
point, the delta split into the branch's own advance,
main's advance and the intersection (shared surfaces
counted as intersecting), the carry for a disjoint
main-side-only delta, and the scoped run over the
branch-side span. Those tests build a two-branch
fixture — a seat branch and a main that moves under
it — and read the umbrella stub's calls.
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
            regate, "prove_diff", return_value=found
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
