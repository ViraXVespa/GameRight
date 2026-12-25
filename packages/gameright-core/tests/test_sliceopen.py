"""Slice open tests (issue #1334): a worktree standing for one
door.job, its card seeded and its packet written before any
work begins, both names recorded in the repo's own
.git/info/exclude — and the refusals: a gather halt, a target
that already stands, an address the map does not resolve."""
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import sliceopen
from slicetree import make_tree


class OpenTests(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        self.target = self.root.parent / f"{self.root.name}-area1"

    def tearDown(self):
        if self.target.exists():
            subprocess.run(["git", "-C", str(self.root), "worktree", "remove", "--force", str(self.target)],
                           capture_output=True)
            subprocess.run(["git", "-C", str(self.root), "worktree", "prune"], capture_output=True)

    def _open(self, **kw):
        args = dict(area="area1", door="core", job="slice", task="", branch="", path_arg="", decides=True, run="")
        args.update(kw)
        return sliceopen.build_open(self.root, **args)

    def test_open_creates_worktree_card_and_packet(self):
        found = self._open()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.target / "session-plan.md").is_file())
        self.assertTrue((self.target / "session-context.md").is_file())
        plan = (self.target / "session-plan.md").read_text(encoding="utf-8")
        self.assertIn("- job: core.slice", plan)
        common = subprocess.run(["git", "-C", str(self.root), "rev-parse", "--git-common-dir"],
                                capture_output=True, text=True).stdout.strip()
        exclude = (self.root / common / "info" / "exclude").read_text(encoding="utf-8")
        self.assertIn("session-plan.md", exclude)
        self.assertIn("session-context.md", exclude)

    def test_open_refuses_a_standing_target(self):
        self.assertEqual(self._open().status, "PASS")
        again = self._open()
        self.assertEqual(again.status, "FAIL")
        self.assertEqual(again.fields.get("error"), "path-stands")

    def test_open_refuses_under_a_gather_halt(self):
        halt_dir = self.root / "_logs" / "gather"
        halt_dir.mkdir(parents=True)
        (halt_dir / "halt").write_text("the map lies\n", encoding="utf-8")
        found = self._open()
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "gather-halt")
        self.assertIn("the map lies", "\n".join(found.lines))
        self.assertFalse(self.target.exists())

    def test_open_refuses_an_unresolved_address(self):
        found = self._open(door="cor", job="")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "address-unresolved")
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
