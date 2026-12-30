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


class AnnotationsForTest(unittest.TestCase):
    """One check run's annotations, read live (GR #2864):
    the words the run's own job stated on its check run —
    for a housed job, the failing check's statement of
    its own failure, titled with its own name. The read
    carries the dict rows the endpoint states; a failed
    read, and a payload that is no list, each read as
    None — the serve's cure degrades to the record's own
    word, and no reason is guessed from an unread run."""

    ANNOTATIONS = [
        {"annotation_level": "failure",
         "title": "Check the code map",
         "message": "UNMAPPED packages/gameright-signal/src/gameright/signal/specimen.py",
         "path": "packages/gameright-signal/src/gameright/signal/specimen.py"},
        {"annotation_level": "failure",
         "title": "Check the code map",
         "message": "RESULT FAIL rows=73 unmapped=1",
         "path": "packages/gameright-signal/src/gameright/signal/specimen.py"},
    ]

    def setUp(self):
        self.fail = False
        self.payload = self.ANNOTATIONS
        self.calls = []

    def runner(self, argv):
        if self.fail:
            raise RuntimeError("gh flaked")
        self.calls.append(argv)
        return json.dumps(self.payload)

    def source(self):
        return gl.GhCliSource(runner=self.runner, now=lambda: NOW)

    def test_annotations_read_live(self):
        rows = self.source().annotations_for(GR, 52697742152)
        self.assertEqual(rows, self.ANNOTATIONS)
        (argv,) = self.calls
        self.assertEqual(argv[1], "api")
        self.assertIn("check-runs/52697742152/annotations", argv[2])

    def test_non_dict_rows_are_not_carried(self):
        self.payload = [self.ANNOTATIONS[0], "noise", 7]
        self.assertEqual(
            self.source().annotations_for(GR, 1), [self.ANNOTATIONS[0]])

    def test_a_failed_read_is_none(self):
        self.fail = True
        self.assertIsNone(self.source().annotations_for(GR, 1))

    def test_a_non_list_payload_is_none(self):
        self.payload = {"total_count": 0}
        self.assertIsNone(self.source().annotations_for(GR, 1))


if __name__ == "__main__":
    unittest.main()
