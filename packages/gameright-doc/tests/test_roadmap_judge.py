"""Roadmap-check judging-install tests (issue #515).

The roadmap check is the wrapper-consumed verdict — DepthDriver's
tools/roadmap_check.py locates an install and gates on it — so its
handler applies the judging-installs gate for the check action: a
named install's identity rides the verdict's fields, and code no
installed distribution carries refuses before the check runs. The
other actions are not verdicts and stay ungated.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import contract, judge
from gameright.core.registry import Command, Registry
from gameright.doc import roadmap as roadmap_module
from gameright.doc.roadmap import build_roadmap, roadmap

COMMAND = Command(
    name="roadmap",
    group="doc",
    help="",
    handler="gameright.doc.roadmap:roadmap",
)


def _ctx(root: Path, action: str):
    args = SimpleNamespace(action=action, root=str(root))
    out = contract.Reporter(io.StringIO())
    return SimpleNamespace(
        command=COMMAND, args=args, out=out, registry=Registry()
    )


class RoadmapJudgeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_check_verdict_names_the_real_install(self):
        # This suite runs inside an install of the tree's packages,
        # so the real metadata names gameright-doc as the judge.
        if not any(r.name == "gameright-doc" for r in judge.dist_records()):
            self.skipTest("gameright-doc is not installed in this environment")
        build_roadmap(self.root, "init", {})
        status, fields = roadmap(_ctx(self.root, "check"))
        self.assertNotEqual(fields.get("error"), "judge-unnamed")
        self.assertEqual(fields.get("judged_by"), "gameright-doc")
        self.assertIn("judge_version", fields)
        self.assertIn("judge_via", fields)

    def test_check_refuses_when_no_install_names_the_code(self):
        with mock.patch.object(
            roadmap_module._judge, "judge_for", return_value=None
        ):
            status, fields = roadmap(_ctx(self.root, "check"))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields.get("error"), "judge-unnamed")
        self.assertEqual(fields.get("action"), "check")

    def test_other_actions_are_not_gated(self):
        with mock.patch.object(
            roadmap_module._judge, "judge_for", return_value=None
        ):
            status, fields = roadmap(_ctx(self.root, "list"))
        self.assertNotEqual(fields.get("error"), "judge-unnamed")
        self.assertNotIn("judged_by", fields)


if __name__ == "__main__":
    unittest.main()
