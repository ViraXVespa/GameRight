from githubadapterkit import *  # noqa: F401,F403
from githubadapterlivekit import *  # noqa: F401,F403
import unittest
from githubadapterlivekit import NOW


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
