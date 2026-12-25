from roadmapkit import *  # noqa: F401,F403
from unittest import mock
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
from roadmapkit import FakeGh, TreeCase, clean_gh, gh_issue, item
from test_roadmap_board import ISSUES_SOURCE


# ---------------------------------------------------------------------------
# #144: `sync` — the bridge that pulls GitHub state into the
# source: status pull, holding-pen import, reopen conflicts,
# dry-run, idempotence. Same fixture seams as the drift read
# (_gh / _gh_on_path); no test touches the network, and sync's
# only writes are to the local source.
# ---------------------------------------------------------------------------


class SyncTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_clean_universe_changes_nothing(self):
        before = self.source_text()
        found = self.run_sync(clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertIn("already in sync", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_sync_only_reads_github(self):
        gh = clean_gh()
        self.run_sync(gh)
        self.assertTrue(gh.calls)
        for call in gh.calls:
            self.assertIn(call[:2], [("issue", "list"), ("issue", "view")])

    def test_closed_issue_pulls_item_to_done(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["pulled"], 1)
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn(
            "item claimed-piece: status in-progress -> done "
            "(issue #11 is closed)",
            "\n".join(found.lines),
        )
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("claimed-piece").status, "done")
        # The comment discipline: only the status line moved.
        self.assertIn("milestone: M1\n    issue: 11\n    status: done",
                      self.source_text())

    def test_unclaimed_open_issue_imports_into_the_pen(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray piece")
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["imported"], 1)
        text = "\n".join(found.lines)
        self.assertIn("issue #99 (Stray piece) imported into the holding pen",
                      text)
        self.assertIn("suggested assignment: milestone M1 (label milestone:M1)",
                      text)
        rm = parse_roadmap(self.source_text())
        item = rm.item_by_id("stray-piece")
        self.assertIsNotNone(item)
        self.assertEqual(item.issue, "99")
        self.assertEqual(item.status, "planned")
        self.assertEqual(rm.group_id_of(item), "")

    def test_unclaimed_closed_issue_imports_as_done(self):
        gh = clean_gh()
        gh.labelled["milestone:M2"] = [
            gh_issue(98, "CLOSED", ["milestone:M2"], "Finished stray")
        ]
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        item = rm.item_by_id("finished-stray")
        self.assertIsNotNone(item)
        self.assertEqual(item.status, "done")
        self.assertEqual(rm.group_id_of(item), "")

    def test_import_for_an_undeclared_group_still_lands_in_the_pen(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(97, "OPEN", ["milestone:M1", "milestone:M9"], "Far future")
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "carries milestone:M9, a milestone the roadmap does not declare",
            "\n".join(found.lines),
        )
        rm = parse_roadmap(self.source_text())
        self.assertIsNotNone(rm.item_by_id("far-future"))

    def test_import_ids_disambiguate_and_fall_back(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray")
        )
        gh.labelled["milestone:M2"] = [
            gh_issue(100, "OPEN", ["milestone:M2"], "Stray")
        ]
        gh.labelled["milestone:M1"].append(
            gh_issue(101, "OPEN", ["milestone:M1"], "!!!")
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("stray").issue, "99")
        self.assertEqual(rm.item_by_id("stray-100").issue, "100")
        self.assertEqual(rm.item_by_id("issue-101").issue, "101")

    def test_open_issue_under_done_item_is_a_conflict_not_a_flip(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][1] = gh_issue(
            12, "OPEN", ["milestone:M1"], "Done"
        )
        before = self.source_text()
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["conflicts"], 1)
        self.assertEqual(found.fields["changed"], 0)
        self.assertIn(
            "item done-piece is done but issue #12 is open",
            "\n".join(found.lines),
        )
        self.assertEqual(self.source_text(), before)

    def test_unreadable_named_issue_is_a_conflict_and_changes_nothing(self):
        gh = clean_gh()
        gh.views = {}
        before = self.source_text()
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["conflicts"], 1)
        self.assertIn(
            "item pen-piece names issue #13, which could not be read",
            "\n".join(found.lines),
        )
        self.assertEqual(self.source_text(), before)

    def test_dry_run_reports_and_writes_nothing(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray piece")
        )
        before = self.source_text()
        found = self.run_sync(gh, dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(found.fields["dry_run"])
        self.assertEqual(found.fields["changed"], 2)
        self.assertIn("would be made (nothing was written)", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_second_run_is_a_no_op(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray piece")
        )
        first = self.run_sync(gh)
        self.assertEqual(first.fields["changed"], 2)
        after_first = self.source_text()
        second = self.run_sync(gh)
        self.assertEqual(second.status, "PASS")
        self.assertEqual(second.fields["changed"], 0)
        self.assertIn("already in sync", second.lines[0])
        self.assertEqual(self.source_text(), after_first)

    def test_missing_gh_degrades_and_writes_nothing(self):
        before = self.source_text()
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            found = self.roadmap("sync", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        self.assertIn("not on PATH", found.lines[0])
        self.assertIn("nothing was written", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_failed_read_degrades_and_writes_nothing(self):
        before = self.source_text()
        found = self.run_sync(FakeGh(fail_lists=True))
        self.assertEqual(found.status, "INFO")
        self.assertIn("could not read issues from Owner/Repo", found.lines[0])
        self.assertIn("nothing was written", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_empty_universe_is_info_and_writes_nothing(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: plain\n    title: Plain\n    milestone: M1\n",
        )
        before = self.source_text()
        found = self.run_sync(FakeGh())
        self.assertEqual(found.status, "INFO")
        self.assertIn("nothing to pull", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_no_origin_and_no_repo_is_info(self):
        before = self.source_text()
        with mock.patch.object(
            board_read_mod, "_git", lambda root, *a: (1, "", "")
        ):
            found = self.roadmap("sync")
        self.assertEqual(found.status, "INFO")
        self.assertIn("pass --repo owner/name", found.lines[0])
        self.assertEqual(self.source_text(), before)
