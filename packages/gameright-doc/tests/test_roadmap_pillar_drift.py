from roadmapkit import *  # noqa: F401,F403
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
import test_roadmap_edits as _edits_mod  # the CLI base class, reached by attribute so it is not collected twice
from roadmapkit import FakeGh, TreeCase, gh_issue


# ---------------------------------------------------------------------------
# v3 (#134): the drift read in pillar mode — the label convention
# follows the mode (pillar:<id>), through the same read.
# ---------------------------------------------------------------------------


PILLAR_ISSUES_SOURCE = """\
mode: pillars

pillars:
  P1: Core

items:
  - id: claimed-piece
    title: Claimed piece
    pillar: P1
    issue: 11
    status: in-progress
"""


class PillarDriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_ISSUES_SOURCE)

    def test_pillar_labels_reconcile(self):
        gh = FakeGh(
            labelled={
                "pillar:P1": [gh_issue(11, "OPEN", ["pillar:P1"], "Claimed")]
            }
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "PASS")
        # The drift read also runs one unfiltered taxonomy sweep
        # (#465) — a call with no --label at all; the labelled
        # reads are the ones this assertion is about.
        labels = {
            call[call.index("--label") + 1]
            for call in gh.calls if "--label" in call
        }
        self.assertEqual(labels, {"pillar:P1"})

    def test_unclaimed_pillar_label_drifts(self):
        gh = FakeGh(
            labelled={
                "pillar:P1": [
                    gh_issue(11, "OPEN", ["pillar:P1"], "Claimed"),
                    gh_issue(99, "OPEN", ["pillar:P1"], "Stray"),
                ]
            }
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "issue #99 (Stray) carries pillar:P1", "\n".join(found.lines)
        )


class IssueCliTests(_edits_mod.CliDispatchTests):
    def test_issue_flags_and_drift_read_via_cli(self):
        base = ["doc", "roadmap"]
        code, out = self.run_cli(base + ["init", "--root", str(self.root)])
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["milestone", "--root", str(self.root),
                    "--id", "M1", "--title", "Core"]
        )
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["add", "--root", str(self.root), "--id", "first",
                    "--title", "First", "--milestone", "M1", "--issue", "5"]
        )
        self.assertEqual(code, 0, out)
        gh = FakeGh(
            labelled={"milestone:M1": [gh_issue(5, "OPEN", ["milestone:M1"])]}
        )
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            code, out = self.run_cli(
                base + ["issues", "--root", str(self.root),
                        "--repo", "Owner/Repo"]
            )
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
