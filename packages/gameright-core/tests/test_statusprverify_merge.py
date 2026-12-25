from statusprverifykit import *  # noqa: F401,F403
import unittest
from statusprverifykit import T0, T1, checks, judge, pr, run


class MergeVerdictTests(unittest.TestCase):
    def test_settled_green_and_clean_is_mergeable(self):
        found = judge(checks(run("tests"), run("prove")), pr())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertTrue(any("MERGEABLE" in line for line in found.lines))

    def test_skipped_and_neutral_count_green(self):
        found = judge(
            checks(run("a", conclusion="skipped"), run("b", conclusion="neutral")),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")

    def test_a_red_run_is_named_and_refuses(self):
        found = judge(checks(run("tests", conclusion="failure")), pr())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["failing"], ["tests"])
        self.assertTrue(any("tests (failure)" in line for line in found.lines))

    def test_an_unsettled_run_is_a_wait_not_a_colour(self):
        found = judge(
            checks(run("tests"), run("prove", status="in_progress", conclusion=None)),
            pr(),
        )
        self.assertEqual(found.fields["state"], "unsettled")
        self.assertTrue(any("prove" in line for line in found.lines))

    def test_the_glitch_shape_is_unsettled_not_green(self):
        # A conclusion standing on an uncompleted status
        # (the PR #2026 shape) is not a settled verdict.
        found = judge(
            checks(run("tests", status="queued", conclusion="success")), pr()
        )
        self.assertEqual(found.fields["state"], "unsettled")

    def test_duplicate_names_in_one_second_are_each_read(self):
        found = judge(
            checks(
                run("prove", conclusion="success"),
                run("prove", conclusion="failure"),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["runs"], 2)

    def test_a_superseded_run_does_not_carry_its_colour(self):
        found = judge(
            checks(
                run("tests", conclusion="failure", started=T0),
                run("tests", conclusion="success", started=T1),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertEqual(found.fields["runs"], 1)

    def test_an_empty_read_is_not_a_state(self):
        found = judge(checks(), pr())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "empty-read")
        self.assertTrue(
            any("empty read is not a state" in line for line in found.lines)
        )

    def test_zero_runs_beside_a_conflict_is_the_conflicts_shape(self):
        found = judge(checks(), pr(mergeable_state="dirty", mergeable=False))
        self.assertEqual(found.fields["state"], "conflicting")

    def test_green_beside_a_conflict_is_not_mergeable(self):
        found = judge(
            checks(run("tests")), pr(mergeable_state="dirty", mergeable=False)
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "conflicting")
        self.assertEqual(found.fields["checks"], "green")

    def test_no_pr_read_certifies_nothing(self):
        found = judge(checks(run("tests")))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")

    def test_a_draft_is_named_not_passed(self):
        found = judge(checks(run("tests")), pr(draft=True))
        self.assertEqual(found.fields["state"], "draft")

    def test_a_closed_unmerged_pr_is_named(self):
        found = judge(checks(run("tests")), pr(state="closed"))
        self.assertEqual(found.fields["state"], "closed-unmerged")

    def test_the_combined_status_payload_is_refused_on_its_face(self):
        found = judge(
            {"state": "pending", "statuses": [], "total_count": 0}, pr()
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "refused")
        self.assertTrue(
            any("total_count 0" in line for line in found.lines)
        )

    def test_a_head_mismatch_between_reads_is_named(self):
        found = judge(
            checks(run("tests", head_sha="other999")),
            pr(),
        )
        self.assertTrue(
            any("different heads" in line for line in found.lines)
        )


class LandingVerdictTests(unittest.TestCase):
    def merged_pr(self):
        return pr(
            state="closed",
            merged_at="2026-12-15T11:00:00Z",
            merge_commit_sha="deadbeef",
        )

    def test_merged_with_the_issue_closed_lands(self):
        found = judge(checks(), self.merged_pr(), {"state": "closed"})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "landed")

    def test_merged_with_the_issue_open_fails_with_the_remedy(self):
        found = judge(checks(), self.merged_pr(), {"state": "open"})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "landed-issue-open")
        self.assertTrue(
            any("close it by hand" in line for line in found.lines)
        )

    def test_merged_without_an_issue_read_names_the_unread_half(self):
        found = judge(checks(), self.merged_pr())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("issue half stands unread" in line for line in found.lines)
        )
        self.assertTrue(
            any("branch" in line and "gh" in line for line in found.lines)
        )
