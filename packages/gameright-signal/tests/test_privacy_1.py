from __future__ import annotations
from privacykit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal import privacy  # noqa: E402
from gameright.signal.statefold import build_record  # noqa: E402
from privacykit import MARKS, NOW, PRIVATE_REPO, SECRETS, SECRET_BRANCH, SECRET_LABEL, SECRET_LINE, SECRET_TITLE, private_issue_event, private_pr_event, private_worker_event, public_event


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

    def test_privacy_command_writes_the_layers_record(self):
        # GR #2580: a deployment declaring the domain
        # layer takes the derivation's second write in
        # the same act — the layer's own marks record,
        # the one every composer composes under.
        import json as _json
        import sys
        import types
        from unittest import mock

        from gameright.core import cli
        from gameright.signal import domainread

        def fake_gh(argv):
            repo = argv[2].removeprefix("repos/")
            return "true" if repo == PRIVATE_REPO else "false"

        stored = {}

        class _Db:
            def commit(self):
                stored["committed"] = True

            def close(self):
                stored["closed"] = True

        # The suite's environment carries no psycopg of
        # its own; the command's import is lazy, so a
        # stub module in sys.modules is the seam.
        stub = types.ModuleType("psycopg")
        connect = mock.Mock(return_value=_Db())
        stub.connect = connect

        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "deployment.json").write_text(_json.dumps({
                "repos": [PRIVATE_REPO, "ViraXVespa/GameRight"],
                "domain_init": True,
                "domain": "the-layer-dsn",
            }), encoding="utf-8")
            stream = io.StringIO()
            with mock.patch.object(privacy.marks, "_gh_runner", fake_gh), \
                    mock.patch.dict(sys.modules,
                                    {"psycopg": stub}), \
                    mock.patch.object(
                        domainread, "store_layer_marks",
                        side_effect=lambda db, marks, read_at:
                            stored.update(marks=marks)):
                code = cli.main(
                    ["signal", "privacy", "--deployment", tmp],
                    stream=stream, log_root=Path(tmp))
            self.assertEqual(code, 0, stream.getvalue())
            self.assertIn("RESULT PASS", stream.getvalue())
            self.assertIn("the layer's marks record stands written",
                          stream.getvalue())
            connect.assert_called_once_with("the-layer-dsn")
            self.assertEqual(stored["marks"], {
                PRIVATE_REPO: True, "ViraXVespa/GameRight": False})
            self.assertTrue(stored["committed"])
            self.assertTrue(stored["closed"])
            marks = privacy.read_marks(
                str(Path(tmp) / "privacy-marks.json"))
            self.assertTrue(marks.marks_repo(PRIVATE_REPO))

    def test_privacy_command_fails_where_the_layer_cannot_be_written(self):
        # The derivation never half-lands silently: the
        # file stands written, and the act fails in plain
        # words naming the layer leg.
        import json as _json
        import sys
        import types
        from unittest import mock

        from gameright.core import cli

        def fake_gh(argv):
            return "false"

        stub = types.ModuleType("psycopg")
        stub.connect = mock.Mock(
            side_effect=RuntimeError("no layer stands"))

        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "deployment.json").write_text(_json.dumps({
                "repos": ["ViraXVespa/GameRight"],
                "domain_init": True,
                "domain": "the-layer-dsn",
            }), encoding="utf-8")
            stream = io.StringIO()
            with mock.patch.object(privacy.marks, "_gh_runner", fake_gh), \
                    mock.patch.dict(sys.modules,
                                    {"psycopg": stub}):
                code = cli.main(
                    ["signal", "privacy", "--deployment", tmp],
                    stream=stream, log_root=Path(tmp))
            self.assertEqual(code, 1, stream.getvalue())
            self.assertIn("RESULT FAIL", stream.getvalue())
            self.assertIn(
                "the layer's marks record could not be written",
                stream.getvalue())
            self.assertTrue(
                Path(tmp, "privacy-marks.json").exists())

    def test_privacy_command_refuses_an_empty_ask(self):
        from gameright.core import cli

        with tempfile.TemporaryDirectory() as tmp:
            stream = io.StringIO()
            code = cli.main(["signal", "privacy"],
                            stream=stream, log_root=Path(tmp))
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", stream.getvalue())
