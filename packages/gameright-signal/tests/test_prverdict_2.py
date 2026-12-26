from __future__ import annotations
from prverdictkit import *  # noqa: F401,F403
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.core.statusprjudge import judge  # noqa: E402
from gameright.signal import prverdict  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.github_webhook import events_from_webhook  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.privacy import PrivacyMarks  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from prverdictkit import CONFIG, NOW, REPO, SHA, pr_payload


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


class RouteTest(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret",
                         privacy_marks=lambda: PrivacyMarks(
                             ("ViraXVespa/Secret",))))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, query):
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{self.port}/pr-verdict?{query}",
                    timeout=10) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_the_route_serves_the_composition(self):
        for event in events_from_webhook(
                CONFIG, "pull_request", pr_payload("opened"),
                observed_at=NOW):
            self.journal.append(event)
        status, body = self.get(f"repo={REPO}&pr=11")
        self.assertEqual(status, 200)
        self.assertEqual(body["state"], "unsettled")
        self.assertEqual(body["fields"]["source"], "journal")
        self.assertIn("served_at", body)

    def test_a_nameless_read_is_refused_in_plain_words(self):
        status, body = self.get("pr=11")
        self.assertEqual(status, 400)
        self.assertIn("repo", body["error"])
        status, body = self.get(f"repo={REPO}")
        self.assertEqual(status, 400)
        self.assertIn("pr", body["error"])

    def test_a_marked_repo_is_refused_whole(self):
        status, body = self.get("repo=ViraXVespa/Secret&pr=11")
        self.assertEqual(status, 403)
        self.assertIn("privacy marks", body["error"])


if __name__ == "__main__":
    unittest.main()
