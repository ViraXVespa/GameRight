"""The privacy censorship (GR #1471): private repos censored
at the server and on the page, un-farmable through either.

The derivation reads a repo's own GitHub visibility; the
serve layer censors a marked repo's content strings out of
every read form (/state, /feed, /tail) while its presence,
kinds and counts stand; a public repo's served record is
the very object it was before the build.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import privacy  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.statefold import build_record  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

NOW = time.time()
PRIVATE_REPO = "ViraXVespa/isekai-time"
SECRET_TITLE = "SPECIMEN SECRET TITLE"
SECRET_BRANCH = "specimen-secret-branch"
SECRET_LINE = "SPECIMEN WORKER LINE"
SECRET_LABEL = "SPECIMEN LABEL"
SECRETS = (SECRET_TITLE, SECRET_BRANCH, SECRET_LINE,
           SECRET_LABEL, "isekai-time", PRIVATE_REPO)


def event(source_key, type_, at, **fields):
    fields.setdefault("provenance", "observed")
    fields.setdefault("ingress", "github-webhook")
    return make_event(type_, occurred_at=at, observed_at=at,
                      source_key=source_key, source_record={},
                      **fields)


def private_issue_event():
    return event(
        f"github:{PRIVATE_REPO}:issue:5:issue.opened@2026-12-19T22:00:00Z",
        "issue.opened", NOW - 90, repo=PRIVATE_REPO,
        refs={"issue": 5,
              "url": f"https://github.com/{PRIVATE_REPO}/issues/5"},
        summary=f"{PRIVATE_REPO}#5 opened: {SECRET_TITLE}")


def private_pr_event():
    return event(
        f"github:{PRIVATE_REPO}:pr:7:pr.opened@2026-12-19T22:01:00Z",
        "pr.opened", NOW - 80, repo=PRIVATE_REPO,
        refs={"pr": 7,
              "url": f"https://github.com/{PRIVATE_REPO}/pull/7",
              "branch": SECRET_BRANCH},
        summary=f"{PRIVATE_REPO}#7 opened: {SECRET_TITLE}")


def private_worker_event():
    return event(
        "runtime:isekai:w1:started", "worker.started", NOW - 70,
        provenance="reported", ingress="runtime",
        worker="w1", sub_contact="Isekai",
        refs={"issue_ref": "isekai-time#5"},
        summary="worker started", line=SECRET_LINE,
        label=SECRET_LABEL)


def public_event():
    return event(
        "github:ViraXVespa/GameRight:issue:1471:issue.opened@2026-12-19T22:02:00Z",
        "issue.opened", NOW - 60, repo="ViraXVespa/GameRight",
        refs={"issue": 1471,
              "url": "https://github.com/ViraXVespa/GameRight/issues/1471"},
        summary="ViraXVespa/GameRight#1471 opened: A public title")


MARKS = privacy.PrivacyMarks([PRIVATE_REPO])


class DerivationTests(unittest.TestCase):
    def test_marks_derive_from_each_repos_own_visibility(self):
        answers = {"ViraXVespa/isekai-time": "true\n",
                   "ViraXVespa/GameRight": "false\n"}

        def runner(argv):
            repo = argv[2].split("/", 1)[1]
            return answers[repo]

        marks = privacy.derive_marks(
            ["ViraXVespa/isekai-time", "ViraXVespa/GameRight"],
            runner=runner)
        self.assertEqual(marks, {"ViraXVespa/isekai-time": True,
                                 "ViraXVespa/GameRight": False})

    def test_the_marks_file_round_trips_and_rereads_on_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "privacy-marks.json"
            privacy.write_marks(
                path, {"ViraXVespa/isekai-time": True,
                       "ViraXVespa/GameRight": False},
                read_at=NOW)
            provider = privacy.MarksFile(path)
            marks = provider()
            self.assertTrue(marks.marks_repo("isekai-time"))
            self.assertTrue(marks.marks_repo(PRIVATE_REPO))
            self.assertFalse(marks.marks_repo("GameRight"))
            # A refresh rewriting the file is the next
            # serve's marks, with no restart.
            privacy.write_marks(
                path, {"ViraXVespa/isekai-time": False},
                read_at=NOW + 1)
            path.touch()
            import os
            os.utime(path, (NOW + 10, NOW + 10))
            self.assertFalse(provider().marks_repo("isekai-time"))

    def test_a_missing_marks_file_carries_no_marks(self):
        marks = privacy.read_marks("/nonexistent/privacy-marks.json")
        self.assertFalse(marks)
        self.assertFalse(marks.marks_repo("isekai-time"))


class EventCensorshipTests(unittest.TestCase):
    def test_a_private_event_keeps_its_kind_and_loses_its_content(self):
        served = {"type": "issue.opened", "repo": PRIVATE_REPO,
                  "summary": f"{PRIVATE_REPO}#5 opened: {SECRET_TITLE}",
                  "source_key": f"github:{PRIVATE_REPO}:issue:5:x@1",
                  "refs": {"issue": 5, "branch": SECRET_BRANCH},
                  "occurred_at": NOW}
        out = privacy.censor_event(served, MARKS)
        self.assertEqual(out["type"], "issue.opened")
        self.assertEqual(out["occurred_at"], NOW)
        self.assertEqual(out["repo"], privacy.CENSORED_REPO)
        self.assertEqual(out["summary"], "")
        self.assertEqual(out["refs"], {})
        blob = json.dumps(out)
        for secret in SECRETS:
            self.assertNotIn(secret, blob)

    def test_a_worker_event_for_a_private_issue_is_censored(self):
        served = {"type": "worker.started", "repo": "",
                  "summary": "worker started", "line": SECRET_LINE,
                  "line_source": "authored", "label": SECRET_LABEL,
                  "refs": {"issue_ref": "isekai-time#5"},
                  "occurred_at": NOW}
        out = privacy.censor_event(served, MARKS)
        self.assertNotIn("line", out)
        self.assertEqual(out["label"], "")
        self.assertEqual(out["refs"], {})
        blob = json.dumps(out)
        for secret in SECRETS:
            self.assertNotIn(secret, blob)

    def test_a_public_event_is_the_very_dict_it_was(self):
        served = {"type": "issue.opened",
                  "repo": "ViraXVespa/GameRight",
                  "summary": "ViraXVespa/GameRight#1471 opened: A public title",
                  "refs": {"issue": 1471}, "occurred_at": NOW}
        self.assertIs(privacy.censor_event(served, MARKS), served)
        self.assertIs(privacy.censor_event(served, privacy.EMPTY_MARKS),
                      served)


class RecordCensorshipTests(unittest.TestCase):
    def record(self):
        pairs = [(1, private_issue_event()),
                 (2, private_pr_event()),
                 (3, private_worker_event()),
                 (4, public_event())]
        return build_record(pairs, now=NOW, samples=[])

    def test_the_record_stands_censored_and_the_public_side_whole(self):
        record = self.record()
        out = privacy.censor_record(record, MARKS)
        blob = json.dumps(out)
        for secret in SECRETS:
            self.assertNotIn(secret, blob)
        # The censored entry stands present, under the
        # marker, with the standing censored title.
        item = out["items"]["private#5"]
        self.assertEqual(item["repo"], "private")
        self.assertEqual(item["title"], privacy.CENSORED_LABEL)
        self.assertEqual(item["url"], "")
        # Counts stand: the movements still count.
        self.assertEqual(out["counts"], record["counts"])
        self.assertEqual(out["figures"], record["figures"])
        # The public item is untouched, field for field.
        self.assertEqual(out["items"]["GameRight#1471"],
                         record["items"]["GameRight#1471"])
        # The worker holding the private item keeps its
        # identity; its face carries none of the secrets.
        worker = out["workers"]["Isekai|w1"]
        self.assertEqual(worker["face"]["line"], "")
        self.assertEqual(worker["face"]["label"], "")
        self.assertIn("private#5", worker["items"])

    def test_an_all_public_record_is_the_very_object_it_was(self):
        pairs = [(1, public_event())]
        record = build_record(pairs, now=NOW, samples=[])
        self.assertIs(privacy.censor_record(record, MARKS), record)

    def test_the_input_record_is_never_mutated(self):
        record = self.record()
        before = json.dumps(record, sort_keys=True)
        privacy.censor_record(record, MARKS)
        self.assertEqual(json.dumps(record, sort_keys=True), before)


class RouteTests(unittest.TestCase):
    """The acceptance's proof form, over HTTP: the raw
    served bytes of /state, /feed and /tail carry none of
    the specimen's content strings, and the public event's
    served form is byte-for-byte its uncensored form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        self.token = tokens.issue("reader")
        for ev in (private_issue_event(), private_pr_event(),
                   private_worker_event(), public_event()):
            self.journal.append(ev)
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret",
                         privacy_marks=lambda: MARKS))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()
        self.plain = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret"))
        self.plain_port = self.plain.server_address[1]
        threading.Thread(target=self.plain.serve_forever,
                         daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.plain.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get_bytes(self, path, port=None, token=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{port or self.port}{path}")
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.read()

    def test_no_secret_leaves_through_any_read_form(self):
        for path in ("/state", "/state?initial=1", "/feed",
                     "/state?from_seq=1"):
            blob = self.get_bytes(path).decode("utf-8")
            for secret in SECRETS:
                self.assertNotIn(secret, blob, f"{secret} via {path}")
        blob = self.get_bytes("/tail?from=1",
                              token=self.token).decode("utf-8")
        for secret in SECRETS:
            self.assertNotIn(secret, blob, f"{secret} via /tail")

    def test_the_censored_entry_stands_present_in_the_state(self):
        data = json.loads(self.get_bytes("/state"))
        item = data["state"]["items"]["private#5"]
        self.assertEqual(item["title"], privacy.CENSORED_LABEL)
        self.assertIn("GameRight#1471", data["state"]["items"])

    def test_the_public_event_serves_byte_for_byte(self):
        censored = json.loads(self.get_bytes("/feed"))
        plain = json.loads(self.get_bytes("/feed",
                                          port=self.plain_port))
        mine = [e for e in censored["events"]
                if e.get("repo") == "ViraXVespa/GameRight"]
        theirs = [e for e in plain["events"]
                  if e.get("repo") == "ViraXVespa/GameRight"]
        self.assertEqual(len(mine), 1)
        self.assertEqual(json.dumps(mine[0], sort_keys=True),
                         json.dumps(theirs[0], sort_keys=True))


class PrivacyCommandTests(unittest.TestCase):
    """The derivation driven through the real CLI surface:
    `signal privacy` over named repos writes the marks file
    the serve layer censors by, the gh read standing behind
    a fake runner at the derivation's own seam."""

    def test_privacy_command_writes_the_marks_file(self):
        from unittest import mock

        from gameright.core import cli

        def fake_gh(argv):
            repo = argv[2].removeprefix("repos/")
            return "true" if repo == PRIVATE_REPO else "false"

        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "privacy-marks.json")
            stream = io.StringIO()
            with mock.patch.object(privacy.marks, "_gh_runner", fake_gh):
                code = cli.main(
                    ["signal", "privacy", "--repos",
                     f"{PRIVATE_REPO},ViraXVespa/GameRight",
                     "--out", out],
                    stream=stream, log_root=Path(tmp))
            self.assertEqual(code, 0, stream.getvalue())
            self.assertIn("RESULT PASS", stream.getvalue())
            marks = privacy.read_marks(out)
            self.assertTrue(marks.marks_repo(PRIVATE_REPO))
            self.assertFalse(marks.marks_repo("ViraXVespa/GameRight"))

    def test_privacy_command_refuses_an_empty_ask(self):
        from gameright.core import cli

        with tempfile.TemporaryDirectory() as tmp:
            stream = io.StringIO()
            code = cli.main(["signal", "privacy"],
                            stream=stream, log_root=Path(tmp))
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
