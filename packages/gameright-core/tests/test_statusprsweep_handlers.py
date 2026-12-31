from statusprsweepkit import *  # noqa: F401,F403
import io
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, statusprsweep
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.found import GhLedger
from gameright.core.registry import Registry


class RealClientTests(unittest.TestCase):
    def test_the_check_runs_read_gathers_every_run_unfiltered(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "token"}):
            gh = GhLedger("owner/repo")
        seen = []

        def fake_req(method, path, body=None, params=None):
            seen.append(params)
            return {"total_count": 1, "check_runs": [{"name": "tests"}]}, {}

        gh._req = fake_req
        payload = gh.check_runs("abc1234")
        self.assertEqual(payload["check_runs"], [{"name": "tests"}])
        self.assertEqual(payload["total_count"], 1)
        # filter=all is load-bearing: the endpoint's
        # default latest-per-name collapse would hide a
        # set-aside run from the judge (issue #865).
        self.assertEqual(seen[0]["filter"], "all")


class DirectiveScanTests(unittest.TestCase):
    def test_the_bracketed_forms_match(self):
        for text in ("[sk" + "ip c" + "i]", "[c" + "i sk" + "ip]",
                     "[no " + "c" + "i]", "[sk" + "ip act" + "ions]"):
            self.assertTrue(statusprsweep.carries_directive("x " + text + " y"), text)

    def test_the_trailer_matches_only_at_true(self):
        trailer = "sk" + "ip-" + "checks" + ":"
        self.assertTrue(statusprsweep.carries_directive(trailer + " true"))
        self.assertFalse(statusprsweep.carries_directive(trailer + " false"))

    def test_plain_messages_do_not_match(self):
        self.assertFalse(statusprsweep.carries_directive("fix the skip in the CI parser"))
        self.assertFalse(statusprsweep.carries_directive(""))


class ConfigTests(unittest.TestCase):
    def test_defaults_stand_without_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = statusprsweep.load_config(Path(tmp))
        self.assertEqual(cfg, statusprsweep.DEFAULTS)

    def test_the_flat_file_reads(self):
        cfg = statusprsweep.parse_config("label: hold\ngrace_minutes: 25 # a note\n")
        self.assertEqual(cfg["label"], "hold")
        self.assertEqual(cfg["grace_minutes"], 25)
        self.assertEqual(cfg["cure_label"], "cure-ready")

    def test_an_empty_label_refuses(self):
        with self.assertRaises(ValueError):
            statusprsweep.parse_config("label:\n")


class HandlerTests(unittest.TestCase):
    def run_handler(self, args, env):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-sweep"), args, out, registry)
        with mock.patch.dict(os.environ, env, clear=False):
            status, fields = statusprsweep.pr_sweep(ctx)
        return status, fields, out.buffered

    def test_no_repo_refuses(self):
        args = SimpleNamespace(repo="", root="", dry_run=False)
        with mock.patch.dict(os.environ, {}, clear=True):
            status, fields, lines = self.run_handler(args, {})
        self.assertEqual((status, fields["error"]), ("FAIL", "no-repo"))
        self.assertTrue(any("Nothing was swept" in line for line in lines))

    def test_no_token_refuses(self):
        args = SimpleNamespace(repo="owner/repo", root="", dry_run=False)
        with mock.patch.dict(os.environ, {}, clear=True):
            status, fields, _ = self.run_handler(args, {})
        self.assertEqual((status, fields["error"]), ("FAIL", "no-token"))

    def test_a_bad_config_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".github" / "pr-sweep.yml"
            config.parent.mkdir(parents=True)
            config.write_text("label:\n", encoding="utf-8")
            args = SimpleNamespace(repo="owner/repo", root=tmp, dry_run=False)
            status, fields, _ = self.run_handler(args, {"GITHUB_TOKEN": "x"})
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-config"))


if __name__ == "__main__":
    unittest.main()
