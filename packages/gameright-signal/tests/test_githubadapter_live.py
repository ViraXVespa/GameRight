"""The GitHub adapter's live source (github_live): gh reads
in sources.py records, populating the derivation fields."""
from githubadapterkit import *  # noqa: F401,F403
import unittest


class GhCliSourceTest(unittest.TestCase):
    """The live source's mapping, over a fake `gh` runner: records
    out, in sources.py's shapes, with the fields the derivations
    read populated."""

    ISSUES = [{
        "number": 9, "title": "An issue", "state": "OPEN",
        "labels": [{"name": "claimed"}], "author": {"login": "ViraXVespa"},
        "body": "the body", "createdAt": "2026-12-17T04:00:00Z",
        "updatedAt": "2026-12-17T05:00:00Z", "closedAt": None,
        "url": "https://github.com/ViraXVespa/GameRight/issues/9",
    }]
    PRS = [{
        "number": 11, "title": "A PR", "state": "OPEN",
        "labels": [], "author": {"login": "SomeWorker"}, "body": "",
        "createdAt": "2026-12-17T04:30:00Z", "updatedAt": "2026-12-17T05:20:00Z",
        "mergedAt": None, "headRefOid": "abc1234def", "mergeable": "CONFLICTING",
        "mergeStateStatus": "DIRTY",
        "statusCheckRollup": [{"status": "COMPLETED", "conclusion": "FAILURE"}],
        "closingIssuesReferences": [{"number": 9}],
        "url": "https://github.com/ViraXVespa/GameRight/pull/11",
    }]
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

    def runner(self, argv):
        joined = " ".join(argv)
        if "issue" in argv and "list" in argv:
            return json.dumps(self.ISSUES)
        if "pr" in argv and "list" in argv:
            return json.dumps(self.PRS)
        if "issues/comments" in joined:
            return json.dumps(self.ISSUE_COMMENTS)
        if "pulls/comments" in joined:
            return json.dumps(self.REVIEW_COMMENTS)
        return "[]"

    def test_issue_records(self):
        source = gl.GhCliSource(runner=self.runner)
        (issue,) = source.issues(GR)
        self.assertEqual(issue.state, "open")
        self.assertEqual(issue.labels, ("claimed",))
        self.assertEqual(issue.author, "ViraXVespa")
        self.assertEqual([c.id for c in issue.comments], ["50"])
        self.assertIsNone(issue.closed_at)

    def test_pr_records_populate_the_derivation_fields(self):
        source = gl.GhCliSource(runner=self.runner)
        (pr,) = source.prs(GR)
        self.assertEqual(pr.state, "open")
        self.assertIs(pr.mergeable, False)
        self.assertEqual(pr.checks, "failure")
        self.assertEqual(pr.closing_refs, (9,))
        self.assertEqual(pr.head_sha, "abc1234def")
        # The review comment rides on the PR record, beside the
        # conversation comments.
        self.assertEqual([c.id for c in pr.comments], ["90"])
        self.assertEqual(pr.comments[0].author, "ViraXVespa")




if __name__ == "__main__":
    unittest.main()
