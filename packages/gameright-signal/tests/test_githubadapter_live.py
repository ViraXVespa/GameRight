"""The GitHub adapter's live source (github_live): gh reads
in sources.py records, populating the derivation fields."""
from githubadapterkit import *  # noqa: F401,F403
import unittest


NOW = ga.parse_ts("2026-12-17T06:00:00Z")


class GhCliSourceTest(unittest.TestCase):
    """The live source's mapping, over a fake `gh` runner: records
    out, in sources.py's shapes, with the fields the derivations
    read populated. The board reads are the REST list endpoints
    (GR #957's cure); the derivation fields arrive by the per-PR
    enrichment read, bounded to open PRs and recent merges."""

    ISSUES = [
        {
            "number": 9, "title": "An issue", "state": "open",
            "labels": [{"name": "claimed"}], "user": {"login": "ViraXVespa"},
            "body": "the body", "created_at": "2026-12-17T04:00:00Z",
            "updated_at": "2026-12-17T05:00:00Z", "closed_at": None,
            "html_url": "https://github.com/ViraXVespa/GameRight/issues/9",
        },
        {
            # The issues endpoint carries PRs too; this row is
            # read as a PR (prs()), never as an issue.
            "number": 11, "title": "A PR", "state": "open",
            "labels": [], "user": {"login": "SomeWorker"}, "body": "",
            "created_at": "2026-12-17T04:30:00Z",
            "updated_at": "2026-12-17T05:20:00Z", "closed_at": None,
            "pull_request": {"url": "https://api.github.com/repos/ViraXVespa/GameRight/pulls/11"},
            "html_url": "https://github.com/ViraXVespa/GameRight/pull/11",
        },
    ]
    PRS = [
        {
            "number": 11, "title": "A PR", "state": "open",
            "labels": [], "user": {"login": "SomeWorker"}, "body": "",
            "created_at": "2026-12-17T04:30:00Z",
            "updated_at": "2026-12-17T05:20:00Z", "closed_at": None,
            "merged_at": None, "head": {"sha": "abc1234def"},
            "html_url": "https://github.com/ViraXVespa/GameRight/pull/11",
        },
        {
            "number": 12, "title": "A merged PR", "state": "closed",
            "labels": [], "user": {"login": "SomeWorker"}, "body": "",
            "created_at": "2026-12-15T04:30:00Z",
            "updated_at": "2026-12-16T05:00:00Z",
            "closed_at": "2026-12-16T05:00:00Z",
            "merged_at": "2026-12-16T05:00:00Z", "head": {"sha": "def5678abc"},
            "html_url": "https://github.com/ViraXVespa/GameRight/pull/12",
        },
        {
            "number": 13, "title": "An old closed PR", "state": "closed",
            "labels": [], "user": {"login": "SomeWorker"}, "body": "",
            "created_at": "2026-09-30T04:30:00Z",
            "updated_at": "2026-10-01T05:00:00Z",
            "closed_at": "2026-10-01T05:00:00Z",
            "merged_at": None, "head": {"sha": "aaa0000bbb"},
            "html_url": "https://github.com/ViraXVespa/GameRight/pull/13",
        },
    ]
    VIEWS = {
        11: {
            "mergeable": "CONFLICTING", "mergeStateStatus": "DIRTY",
            "statusCheckRollup": [{"status": "COMPLETED", "conclusion": "FAILURE"}],
            "closingIssuesReferences": [{"number": 9}],
        },
        12: {
            "mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN",
            "statusCheckRollup": [],
            "closingIssuesReferences": [{"number": 9}],
        },
    }
    CHECK_RUNS = {
        "total_count": 2,
        "check_runs": [
            {"name": "tests", "status": "completed", "conclusion": "failure",
             "check_suite": {"id": 55}},
            {"name": "lint", "status": "completed", "conclusion": "success",
             "check_suite": {"id": 55}},
        ],
    }
    CHECK_SUITES = {
        "total_count": 1,
        "check_suites": [
            {"id": 55, "status": "completed", "latest_check_runs_count": 2},
        ],
    }
    ISSUE_COMMENTS = [{
        "id": 50, "body": "a note", "user": {"login": "SomeWorker"},
        "created_at": "2026-12-17T05:10:00Z", "updated_at": "2026-12-17T05:10:00Z",
        "issue_url": "https://api.github.com/repos/ViraXVespa/GameRight/issues/9",
    }]
    REVIEW_COMMENTS = [{
        "id": 90, "body": "a review note", "user": {"login": "ViraXVespa"},
        "created_at": "2026-12-17T05:30:00Z", "updated_at": "2026-12-17T05:30:00Z",
        "pull_request_url": "https://api.github.com/repos/ViraXVespa/GameRight/pulls/11",
    }]

    def setUp(self):
        self.view_calls = []
        self.fail_views = set()
        self.fail_checks = False

    def runner(self, argv):
        joined = " ".join(argv)
        if argv[1:3] == ["pr", "view"]:
            number = int(argv[3])
            self.view_calls.append(number)
            if number in self.fail_views:
                raise RuntimeError("gh flaked")
            return json.dumps(self.VIEWS[number])
        if "check-runs" in joined:
            if self.fail_checks:
                raise RuntimeError("gh flaked")
            return json.dumps(self.CHECK_RUNS)
        if "check-suites" in joined:
            if self.fail_checks:
                raise RuntimeError("gh flaked")
            return json.dumps(self.CHECK_SUITES)
        if "issues?state=all" in joined:
            return json.dumps(self.ISSUES)
        if "pulls?state=all" in joined:
            return json.dumps(self.PRS)
        if "issues/comments" in joined:
            return json.dumps(self.ISSUE_COMMENTS)
        if "pulls/comments" in joined:
            return json.dumps(self.REVIEW_COMMENTS)
        return "[]"

    def source(self):
        return gl.GhCliSource(runner=self.runner, now=lambda: NOW)

    def test_issue_records(self):
        source = self.source()
        (issue,) = source.issues(GR)
        self.assertEqual(issue.state, "open")
        self.assertEqual(issue.labels, ("claimed",))
        self.assertEqual(issue.author, "ViraXVespa")
        self.assertEqual([c.id for c in issue.comments], ["50"])
        self.assertIsNone(issue.closed_at)

    def test_pr_records_populate_the_derivation_fields(self):
        source = self.source()
        pr = next(p for p in source.prs(GR) if p.number == 11)
        self.assertEqual(pr.state, "open")
        self.assertIs(pr.mergeable, False)
        self.assertEqual(pr.checks, "failure")
        self.assertEqual(pr.closing_refs, (9,))
        self.assertEqual(pr.head_sha, "abc1234def")
        # The review comment rides on the PR record, beside the
        # conversation comments.
        self.assertEqual([c.id for c in pr.comments], ["90"])
        self.assertEqual(pr.comments[0].author, "ViraXVespa")

    def test_enrichment_boundary(self):
        source = self.source()
        prs = {p.number: p for p in source.prs(GR)}
        # Merged inside the window: its closing refs stand.
        self.assertTrue(prs[12].merged)
        self.assertEqual(prs[12].closing_refs, (9,))
        # Long closed and unmerged: no enrichment read was made
        # for it, and the record carries the boundary defaults.
        self.assertIsNone(prs[13].mergeable)
        self.assertEqual(prs[13].checks, "none")
        self.assertEqual(prs[13].closing_refs, ())
        self.assertEqual(sorted(self.view_calls), [11, 12])

    def test_enrichment_failure_degrades_the_pr_not_the_pass(self):
        self.fail_views = {11}
        source = self.source()
        pr = next(p for p in source.prs(GR) if p.number == 11)
        self.assertIsNone(pr.mergeable)
        self.assertEqual(pr.checks, "none")
        self.assertEqual(pr.closing_refs, ())

    def test_checks_for_maps_the_verdict_facts(self):
        # The settled-red derivation's read (GR #1479): runs
        # and suites in the verdict core's REST words, the
        # suite each run belongs to riding along for the
        # suite-agreement leg.
        runs, suites = self.source().checks_for(GR, "abc1234def")
        self.assertEqual(
            runs,
            [{"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
             {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55}])
        self.assertEqual(suites, [{"id": 55, "status": "completed", "expected": 2}])

    def test_checks_for_failure_reads_as_no_facts(self):
        self.fail_checks = True
        self.assertIsNone(self.source().checks_for(GR, "abc1234def"))


class HolderForTest(unittest.TestCase):
    """The settled-green wake's holder read (GR #1538):
    the PR's own record for its candidate issues, each
    issue's comments for its standing claim, judged by
    ciwake. A failed read is no holder — the wake
    degrades to silence, never to a guess."""

    PR = {
        "number": 31, "title": "The fix", "state": "open",
        "body": "The work.\n\nRefs #30",
    }
    CLAIM = "/claim\nAgent: a seat\nRow: none — door:signal\nDate: 2026-12-20"

    def setUp(self):
        self.comments = [{"body": "a note"}, {"body": self.CLAIM}]
        self.fail = False

    def runner(self, argv):
        if self.fail:
            raise RuntimeError("gh flaked")
        endpoint = argv[2] if len(argv) > 2 else ""
        if endpoint.endswith("/pulls/31"):
            return json.dumps(self.PR)
        if endpoint.endswith("/issues/30/comments"):
            return json.dumps(self.comments)
        return "[]"

    def source(self):
        return gl.GhCliSource(runner=self.runner, now=lambda: NOW)

    def test_the_standing_holder_resolves(self):
        self.assertEqual(self.source().holder_for(GR, 31),
                         {"holder": "a seat", "issue": 30})

    def test_a_released_claim_resolves_no_holder(self):
        self.comments.append(
            {"body": "/release\nAgent: a seat\nDate: 2026-12-20"})
        self.assertIsNone(self.source().holder_for(GR, 31))

    def test_no_claim_resolves_no_holder(self):
        self.comments = [{"body": "a note"}]
        self.assertIsNone(self.source().holder_for(GR, 31))

    def test_a_failed_read_resolves_no_holder(self):
        self.fail = True
        self.assertIsNone(self.source().holder_for(GR, 31))


if __name__ == "__main__":
    unittest.main()
