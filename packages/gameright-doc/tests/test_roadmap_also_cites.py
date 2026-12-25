import unittest
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)
from roadmapkit import FakeGh, README, TreeCase, gh_issue


# ---------------------------------------------------------------------------
# "also cites #N" prose citations (#268): DepthDriver's recorded
# convention — model v3's `issue:` field named one issue, so an
# item's further citations stand as an "also cites #N" line in its
# want. Derivation reads the whole citation: a primary issue
# closed with an also-cited issue still open does NOT derive done.
# ---------------------------------------------------------------------------


ALSO_SOURCE = """\
milestones:
  M1: Core

items:
  - id: primary-only
    title: Primary only
    milestone: M1
    issue: 21
    status: planned
  - id: carried-piece
    title: Carried piece
    milestone: M1
    issue: 22
    status: planned
    want: >-
      Issue #22; also cites #23. Carries #24 (the grammar half),
      under #25's own design thread — mentions, not citations.
  - id: discharged-piece
    title: Discharged piece
    milestone: M1
    issue: 26
    status: planned
    want: >-
      Issue #26; also cites #27 and #28.
"""


def also_gh():
    """The board for ALSO_SOURCE: #21 closed; #22 closed with its
    also-cited #23 still OPEN (carried-piece derives in-progress,
    not done — field-only derivation derived done); #26/#27/#28
    all closed (discharged-piece derives done). #24 and #25 are
    prose mentions: no views exist for them, so if the collector
    wrongly read them as citations the read would degrade."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            21: gh_issue(21, "CLOSED", ["milestone:M1"], "Primary"),
            22: gh_issue(22, "CLOSED", ["milestone:M1"], "Carried"),
            23: gh_issue(23, "OPEN", [], "Design thread"),
            26: gh_issue(26, "CLOSED", ["milestone:M1"], "Discharged"),
            27: gh_issue(27, "CLOSED", [], "Carried A"),
            28: gh_issue(28, "CLOSED", [], "Carried B"),
        },
    )


class AlsoCitesSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ALSO_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_derivation_reads_the_full_citation(self):
        found = self.run_action("list", also_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        # 2 of 3 done: carried-piece's also-cited #23 stands open,
        # so it derives in-progress — field-only derivation read
        # its closed primary and derived it done.
        self.assertIn("M1 — Core: 2 of 3 done (In Progress)", text)
        self.assertIn(
            "open: carried-piece — Carried piece (in-progress) — #22",
            text,
        )
        self.assertNotIn("open: discharged-piece", text)
        self.assertNotIn("open: primary-only", text)

    def test_check_fails_on_a_garbled_also_cites(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: garbled\n    title: Garbled\n    milestone: M1\n"
            "    issue: 31\n"
            "    want: Issue #31; also cites #31 and #abc.\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("item garbled", text)
        self.assertIn("also cites #31 and #abc", text)
        self.assertIn(
            "names issue(s) in a shape this tool cannot read", text
        )
        self.assertIn("derivation would read only part", text)

    def test_drift_read_names_the_open_also_cited_issue(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: carried-piece\n    title: Carried piece\n"
            "    milestone: M1\n    issue: 22\n    status: done\n"
            "    want: Issue #22; also cites #23.\n",
        )
        found = self.run_action("issues", also_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item carried-piece derives not-done from issue #23, "
            "which is still open, but the source stores done",
            "\n".join(found.lines),
        )

    def test_drift_read_agrees_when_the_full_citation_closes(self):
        found = self.run_action("issues", also_gh())
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn(
            "issues #26, #27, #28 are closed, so item "
            "discharged-piece derives done, but the source stores "
            "planned",
            text,
        )
        # The also-cited #23 carries no milestone label, and no
        # label drift is named for it: label checks reason about
        # the `issue:` field's tie, not prose citations.
        self.assertNotIn("names issue #23", text)

    def test_sync_waits_for_the_also_cited_issue(self):
        found = self.run_action("sync", also_gh())
        self.assertEqual(found.status, "PASS")
        # primary-only and discharged-piece pull; carried-piece
        # does not — its also-cited #23 stands open.
        self.assertEqual(found.fields["pulled"], 2)
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("carried-piece").status, "planned")
        self.assertEqual(rm.item_by_id("discharged-piece").status, "done")
        self.assertIn(
            "item discharged-piece: status planned -> done "
            "(issues #26, #27, #28 are closed)",
            "\n".join(found.lines),
        )

    def test_sync_pulls_once_the_also_cited_issue_closes(self):
        gh = also_gh()
        gh.views[23] = gh_issue(23, "CLOSED", [], "Design thread")
        found = self.run_action("sync", gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["pulled"], 3)
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("carried-piece").status, "done")
        self.assertIn(
            "item carried-piece: status planned -> done "
            "(issues #22, #23 are closed)",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()
