from roadmapkit import *  # noqa: F401,F403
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
import test_roadmap_edits as _edits_mod  # the CLI base class, reached by attribute so it is not collected twice
from test_roadmap_derivation import DERIVE_SOURCE, derive_gh
from roadmapkit import FakeGh, README, TreeCase, gh_issue, item
from test_roadmap_pillar_drift import PILLAR_ISSUES_SOURCE


class PillarSyncTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_ISSUES_SOURCE)

    def test_pillar_labels_drive_sync(self):
        gh = FakeGh(
            labelled={
                "pillar:P1": [
                    gh_issue(11, "CLOSED", ["pillar:P1"], "Claimed"),
                    gh_issue(99, "OPEN", ["pillar:P1"], "New pillar work"),
                ]
            }
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["pulled"], 1)
        self.assertEqual(found.fields["imported"], 1)
        self.assertIn(
            "suggested assignment: pillar P1 (label pillar:P1)",
            "\n".join(found.lines),
        )
        labels = {call[call.index("--label") + 1] for call in gh.calls}
        self.assertEqual(labels, {"pillar:P1"})
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("claimed-piece").status, "done")
        item = rm.item_by_id("new-pillar-work")
        self.assertIsNotNone(item)
        self.assertEqual(rm.group_id_of(item), "")


class SyncCliTests(_edits_mod.CliDispatchTests):
    def test_sync_and_dry_run_via_cli(self):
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
            labelled={
                "milestone:M1": [
                    gh_issue(5, "CLOSED", ["milestone:M1"], "First")
                ]
            }
        )
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            code, out = self.run_cli(
                base + ["sync", "--dry-run", "--root", str(self.root),
                        "--repo", "Owner/Repo"]
            )
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("would be made", out)
            self.assertEqual(
                parse_roadmap(self.source_text()).item_by_id("first").status,
                "planned",
            )
            code, out = self.run_cli(
                base + ["sync", "--root", str(self.root),
                        "--repo", "Owner/Repo"]
            )
        self.assertEqual(code, 0, out)
        self.assertIn("written to design/roadmap.yaml", out)
        self.assertEqual(
            parse_roadmap(self.source_text()).item_by_id("first").status,
            "done",
        )


class RenderStoredSyncTests(TreeCase):
    """#613: a render that publishes derived states over
    disagreeing stored statuses names the divergence on its
    own output — item by item, both states — and
    `render --sync-stored` brings the stored statuses along,
    after which the check passes under BOTH judges: the live
    derivation and the board-blind source-state judge (CI)
    that used to discover the divergence as a stale failure
    (since #733 it reads as a regeneration note at most)."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def stored_statuses(self):
        rm = parse_roadmap(self.source_text())
        return {it.id: it.status for it in rm.items}

    def test_render_names_each_divergence_with_both_states(self):
        found = self.run_action("render", derive_gh())
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("this render leaves 3 stored status(es) behind",
                      joined)
        self.assertIn(
            "- item landed-piece: stored 'planned' -> derived 'done'",
            joined,
        )
        self.assertIn(
            "- item half-piece: stored 'planned' -> derived "
            "'in-progress'",
            joined,
        )
        self.assertIn(
            "- item open-piece: stored 'done' -> derived 'planned'",
            joined,
        )
        self.assertIn("render --sync-stored", joined)
        # A plain render writes no stored status: the warning is
        # the whole intervention, the source stands as stored.
        self.assertEqual(
            self.stored_statuses(),
            {
                "landed-piece": "planned",
                "half-piece": "planned",
                "open-piece": "done",
                "hand-piece": "in-progress",
            },
        )

    def test_render_sync_stored_closes_the_divergence(self):
        found = self.run_action("render", derive_gh(), sync_stored=True)
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("stored statuses brought along with the render",
                      joined)
        self.assertIn(
            "- item landed-piece: status planned -> done", joined
        )
        self.assertIn(
            "- item half-piece: status planned -> in-progress", joined
        )
        self.assertIn(
            "- item open-piece: status done -> planned", joined
        )
        self.assertEqual(
            self.stored_statuses(),
            {
                "landed-piece": "done",
                "half-piece": "in-progress",
                "open-piece": "planned",
                "hand-piece": "in-progress",
            },
        )
        # The live judge passes on the rendered tree...
        checked = self.run_action("check", derive_gh())
        self.assertEqual(checked.status, "PASS")
        self.assertEqual(checked.fields["problems"], 0)
        # ...and so does the board-blind judge: the check with
        # no board to read compares the surfaces against the
        # stored statuses and finds them in agreement (INFO for
        # the unmeasured derivation, zero problems) — the stale
        # failure this issue records cannot occur.
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            offline = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(offline.status, "INFO")
        self.assertEqual(offline.fields["problems"], 0)
        self.assertTrue(
            any("roadmap ok:" in ln for ln in offline.lines),
            offline.lines,
        )

    def test_render_sync_stored_offline_brings_nothing_and_names_it(self):
        before = self.source_text()
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            found = self.roadmap(
                "render", repo="Owner/Repo", sync_stored=True
            )
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "--sync-stored brought nothing along: the board could "
            "not be read",
            joined,
        )
        self.assertEqual(self.source_text(), before)

    def test_render_sync_stored_without_divergence_names_agreement(self):
        agreeing = FakeGh(
            labelled={"milestone:M1": []},
            views={
                11: gh_issue(11, "OPEN", [], "Landed"),
                12: gh_issue(12, "OPEN", [], "Half A"),
                13: gh_issue(13, "OPEN", [], "Half B"),
                14: gh_issue(14, "CLOSED", [], "Open"),
            },
        )
        before = self.source_text()
        found = self.run_action("render", agreeing, sync_stored=True)
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "--sync-stored had nothing to bring along", joined
        )
        self.assertEqual(self.source_text(), before)

    def test_render_sync_stored_inserts_a_missing_status_line(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare-piece\n    title: Bare piece\n"
            "    milestone: M1\n    issue: 31\n",
        )
        gh = FakeGh(
            labelled={"milestone:M1": []},
            views={31: gh_issue(31, "CLOSED", [], "Bare")},
        )
        found = self.run_action("render", gh, sync_stored=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "- item bare-piece: status planned -> done",
            "\n".join(found.lines),
        )
        self.assertEqual(
            parse_roadmap(self.source_text())
            .item_by_id("bare-piece").status,
            "done",
        )
        self.assertIn("    status: done", self.source_text())
