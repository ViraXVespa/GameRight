from roadmapkit import *  # noqa: F401,F403
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from roadmapkit import FakeGh, TreeCase, clean_gh, gh_issue
from test_roadmap_board import ISSUES_SOURCE


class DriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_clean_universe_passes(self):
        gh = clean_gh()
        found = self.run_issues(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issues"], 3)
        self.assertEqual(found.fields["drift"], 0)
        self.assertIn("Owner/Repo", found.lines[0])

    def test_read_is_read_only(self):
        gh = clean_gh()
        self.run_issues(gh)
        self.assertTrue(gh.calls)
        for call in gh.calls:
            if call[0] == "api":
                # The milestone axis's one read (#836): the
                # repo's milestone list, a GET with no write
                # flags — a read, never a write.
                self.assertIn("milestones?state=all", call[1])
                self.assertNotIn("-X", call)
                self.assertNotIn("-f", call)
                self.assertNotIn("-F", call)
            else:
                self.assertIn(
                    call[:2], [("issue", "list"), ("issue", "view")]
                )

    def test_unclaimed_labelled_issue_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray")
        )
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("issue #99 (Stray) carries milestone:M1", text)
        self.assertIn("no roadmap item claims it", text)

    def test_undeclared_milestone_label_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(98, "OPEN", ["milestone:M1", "milestone:M9"], "Far future")
        )
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("milestone:M9, a milestone the roadmap does not declare",
                      "\n".join(found.lines))

    def test_named_issue_missing_its_label_drifts(self):
        gh = clean_gh()
        gh.views[13] = gh_issue(13, "OPEN", [], "Pen")
        gh.labelled["milestone:M1"] = [
            gh_issue(12, "CLOSED", ["milestone:M1"], "Done")
        ]
        gh.views[11] = gh_issue(11, "OPEN", [], "Claimed")
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item claimed-piece names issue #11, which does not carry "
            "milestone:M1",
            "\n".join(found.lines),
        )

    def test_named_issue_with_the_wrong_label_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"] = [
            gh_issue(12, "CLOSED", ["milestone:M1"], "Done")
        ]
        gh.labelled["milestone:M2"] = [
            gh_issue(11, "OPEN", ["milestone:M2"], "Claimed")
        ]
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "which carries milestone:M2 but not milestone:M1",
            "\n".join(found.lines),
        )

    def test_closed_issue_with_open_item_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "issue #11 is closed, so item claimed-piece derives done, "
            "but the source stores in-progress",
            "\n".join(found.lines),
        )

    def test_open_issue_with_done_item_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][1] = gh_issue(
            12, "OPEN", ["milestone:M1"], "Done")
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item done-piece derives not-done from issue #12, "
            "which is still open, but the source stores done",
            "\n".join(found.lines),
        )

    def test_pen_item_whose_issue_carries_a_label_drifts(self):
        gh = clean_gh()
        gh.views[13] = gh_issue(13, "OPEN", ["milestone:M1"], "Pen")
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "issue #13 carries milestone:M1 but item pen-piece sits in "
            "the holding pen",
            "\n".join(found.lines),
        )

    def test_named_issue_that_cannot_be_read_drifts(self):
        gh = clean_gh()
        gh.views = {}
        found = self.run_issues(gh, all=True)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item pen-piece names issue #13, which could not be read",
            "\n".join(found.lines),
        )

    def test_missing_gh_degrades_to_info(self):
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            found = self.roadmap("issues", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        self.assertIn("not on PATH", found.lines[0])

    def test_failed_label_read_degrades_to_info(self):
        found = self.run_issues(FakeGh(fail_lists=True))
        self.assertEqual(found.status, "INFO")
        self.assertIn("could not read issues from Owner/Repo", found.lines[0])

    def test_empty_universe_is_info_not_pass(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: plain\n    title: Plain\n    milestone: M1\n",
        )
        found = self.run_issues(FakeGh())
        self.assertEqual(found.status, "INFO")
        self.assertIn("nothing to reconcile", found.lines[0])

    def test_malformed_repo_is_refused(self):
        found = self.run_issues(FakeGh(), repo="noslash")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("--repo is 'noslash'", found.lines[0])

    def test_repo_inferred_from_origin(self):
        gh = clean_gh()
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ), mock.patch.object(
            board_read_mod, "_git",
            lambda root, *a: (0, "git@github.com:Owner/Repo.git\n", ""),
        ):
            found = self.roadmap("issues")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["repo"], "Owner/Repo")
        repos = {
            call[call.index("--repo") + 1]
            for call in gh.calls if "--repo" in call
        }
        self.assertEqual(repos, {"Owner/Repo"})
        # The milestone axis's read names the same repo in its
        # api path instead of a --repo flag (#836).
        api_paths = [call[1] for call in gh.calls if call[0] == "api"]
        self.assertTrue(
            all(p.startswith("repos/Owner/Repo/") for p in api_paths)
        )

    def test_no_origin_and_no_repo_is_info(self):
        with mock.patch.object(
            board_read_mod, "_git", lambda root, *a: (1, "", "")
        ):
            found = self.roadmap("issues")
        self.assertEqual(found.status, "INFO")
        self.assertIn("pass --repo owner/name", found.lines[0])

    def test_origin_shapes(self):
        for url, want in [
            ("git@github.com:ViraXVespa/GameRight.git", "ViraXVespa/GameRight"),
            ("https://github.com/ViraXVespa/GameRight.git", "ViraXVespa/GameRight"),
            ("https://github.com/ViraXVespa/GameRight", "ViraXVespa/GameRight"),
            ("ssh://git@github.com/ViraXVespa/GameRight.git", "ViraXVespa/GameRight"),
        ]:
            with mock.patch.object(
                board_read_mod, "_git", lambda root, *a, u=url: (0, u + "\n", "")
            ):
                self.assertEqual(
                    roadmap_mod._repo_from_origin(self.root), want, url
                )
        with mock.patch.object(
            board_read_mod, "_git",
            lambda root, *a: (0, "https://gitlab.com/Owner/Repo.git\n", ""),
        ):
            self.assertIsNone(roadmap_mod._repo_from_origin(self.root))
