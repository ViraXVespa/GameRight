from __future__ import annotations
from prverdictkit import *  # noqa: F401,F403
import unittest
from gameright.core.statusprjudge import judge  # noqa: E402
from gameright.signal import prverdict  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from prverdictkit import NOW, REPO, SHA


class MergeabilityParityTest(unittest.TestCase):
    """The unsettled form's mergeability half is the
    judge's own branch: across the branch matrix the two
    doors name the same word, and the lines stand equal
    wherever the remedy is the same on both doors."""

    def payload(self, **overrides):
        base = {
            "state": "open", "merged_at": None, "merge_commit_sha": "",
            "mergeable_state": "clean", "mergeable": True, "draft": False,
            "head": {"sha": SHA, "ref": "seat/fixture"}, "body": None,
        }
        base.update(overrides)
        return base

    def refs(self, **overrides):
        base = {
            "pr": 11, "head_sha": SHA, "state": "open", "merged": False,
            "merged_at": "", "merge_commit_sha": "", "draft": False,
            "mergeable_state": "clean", "mergeable": True,
        }
        base.update(overrides)
        return base

    def serve_word_and_lines(self, refs):
        event = make_event(
            "pr.opened", occurred_at=NOW, observed_at=NOW,
            provenance="observed", source_key="k",
            ingress="test", repo=REPO, refs=refs, summary="opened")
        answer = prverdict.compose([(1, event)], REPO, 11)
        return answer["fields"]["mergeability"], answer["lines"]

    def test_the_matrix_agrees(self):
        cases = [
            {"mergeable_state": word}
            for word in ("clean", "unstable", "behind", "blocked",
                         "has_hooks", "dirty")
        ] + [
            {"mergeable_state": None, "mergeable": None},
            {"mergeable_state": None, "mergeable": False},
            {"mergeable_state": None, "mergeable": True},
            {"draft": True},
        ]
        for overrides in cases:
            payload = self.payload(**overrides)
            refs = self.refs(**{
                key: value for key, value in overrides.items()
                if key in ("mergeable_state", "mergeable", "draft")
            })
            if overrides.get("mergeable_state") is None:
                refs.pop("mergeable_state", None)
            if overrides.get("mergeable") is None:
                refs.pop("mergeable", None)
            word, lines = self.serve_word_and_lines(refs)
            found = judge({"check_runs": []}, payload, None)
            self.assertEqual(word, found.fields["mergeability"], overrides)
            if word in ("draft", "conflicting", "mergeable"):
                # The judge's own mergeability line stands in
                # the serve's lines, word for word.
                self.assertTrue(
                    any(line in lines for line in found.lines
                        if "mergeable" in line or "draft" in line
                        or "conflicting" in line),
                    overrides)


if __name__ == "__main__":
    unittest.main()
