import json
import tempfile
import unittest
from pathlib import Path
from gameright.prove import botstatus
from gameright.prove.botstatus import bot_status, read_job_table
from test_botstatus_JobTableTests import commit_all, make_git_repo, stub_extract_quiet, stub_relocate_quiet, write


class RoutingTests(unittest.TestCase):
    def _adoption(self, root: Path) -> None:
        """A starter-shaped tree: the real constitution, declared
        code roots, one small source file."""
        from gameright.core.starter import _maintenance_doc

        write(root, "protocol/maintenance.md", _maintenance_doc())
        # The starter constitution is over the protocol sub-page
        # budget; these fixtures judge quietness, not doc budgets.
        write(root, "design/prove_rules.yaml", "checks:\n  docs-size:\n    limit: 20000\n")
        write(root, "design/routes.yaml", "code_roots: [src]\n")
        write(root, "src/small.py", "x = 1\n")

    def test_over_floor_file_is_the_next_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            self._adoption(root)
            write(root, "src/big.py", "x = 1\n" * 2000)  # 12,000 bytes
            commit_all(root)
            found = bot_status(root)
            self.assertEqual(found.fields["next_job"], "size-sweep")
            self.assertEqual(found.status, "INFO")
            text = "\n".join(found.lines)
            self.assertIn("next job: size-sweep", text)
            self.assertIn("src/big.py", text)
            self.assertIn("maintenance/size-sweep", text)
            state = json.loads(
                (root / "design" / "bot-status.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(state["head"]), 40)

    def test_band_alone_does_not_route_a_sweep(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            write(root, "src/band.py", "x = 1\n" * 1000)  # 6,000 bytes: in the band
            tree = botstatus._Tree(root)
            measure = botstatus._measure_size_sweep(tree)
            self.assertEqual(measure.state, "quiet")
            self.assertEqual(measure.counts["over"], 0)
            self.assertEqual(measure.counts["band"], 1)
            self.assertIn("sweep band", measure.headline)

    def test_declared_band_comes_from_the_check_not_a_rewalk(self):
        # Issue #278: the band is file-cap's own row class now.
        # A tree declaring band 8000 under a 10,000 cap puts a
        # 6,000-byte file OUTSIDE its band; the private re-walk
        # this replaced always used half the limit and would
        # have counted the file. The count standing at 0 proves
        # the number is the check's, not a recomputation.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            write(
                root,
                "design/routes.yaml",
                "code_roots: [src]\n"
                "file_types:\n"
                "  python:\n"
                "    extensions: [.py]\n"
                "    limit: 10000\n"
                "    band: 8000\n",
            )
            write(root, "src/mid.py", "x = 1\n" * 1000)  # 6,000 bytes
            tree = botstatus._Tree(root)
            measure = botstatus._measure_size_sweep(tree)
            self.assertEqual(measure.counts["over"], 0)
            self.assertEqual(measure.counts["band"], 0)

    def test_quiet_tree_passes_only_when_every_job_measured(self):
        stub_extract_quiet(self)
        stub_relocate_quiet(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            write(root, "project.godot", "; a Godot project\n")
            write(root, "design/warnscan-baseline.json", "[]\n")
            write(root, "docs/small.md", "A small doc.\n")
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["next_job"], "")
            self.assertIn("A quiet tree is a result", "\n".join(found.lines))

    def test_unmeasured_jobs_block_the_quiet_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            found = bot_status(root, dry_run=True)
            # No project.godot: warnscan can never be measured here,
            # so a small clean tree is INFO, never a vacuous PASS.
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["next_job"], "")
            self.assertIn("not certified quiet", "\n".join(found.lines))


class WakeTests(unittest.TestCase):
    def _tree(self, root: Path) -> None:
        from gameright.core.starter import _maintenance_doc

        write(root, "protocol/maintenance.md", _maintenance_doc())
        write(root, "design/routes.yaml", "code_roots: [src]\n")
        write(root, "src/small.py", "x = 1\n")

    def test_first_run_baseline_second_run_unmoved_then_moved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            self._tree(root)
            commit_all(root, "one")
            first = bot_status(root)
            self.assertIn("this run is the baseline", "\n".join(first.lines))
            second = bot_status(root)
            self.assertIn("has not moved", "\n".join(second.lines))
            write(root, "src/small.py", "x = 2\n")
            commit_all(root, "two")
            third = bot_status(root)
            text = "\n".join(third.lines)
            self.assertIn("main moved since the last measurement", text)
            self.assertIn("1 commit(s)", text)

    def test_dry_run_records_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            self._tree(root)
            commit_all(root)
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.fields["state"], "dry-run")
            self.assertFalse((root / "design" / "bot-status.json").exists())

    def test_no_git_tree_says_the_wake_cannot_be_tracked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root)
            found = bot_status(root)
            self.assertIn("no git HEAD to stand on", "\n".join(found.lines))
            self.assertFalse((root / "design" / "bot-status.json").exists())
