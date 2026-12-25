from statusprverifykit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, mcp, statusprverify
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry
from statusprverifykit import checks, pr, run


class HandlerTests(unittest.TestCase):
    def run_handler(self, **files):
        paths = {}
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        for key, payload in files.items():
            path = Path(tmp) / f"{key}.json"
            if payload is not None:
                path.write_text(
                    payload if isinstance(payload, str) else json.dumps(payload)
                )
            paths[key] = str(path) if payload is not None else ""
        args = SimpleNamespace(
            check_runs=paths.get("checks", ""),
            pr_read=paths.get("pr", ""),
            issue_read=paths.get("issue", ""),
        )
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
        status, fields = statusprverify.pr_verify(ctx)
        return status, fields, out.buffered

    def test_no_check_runs_read_refuses(self):
        status, fields, lines = self.run_handler()
        self.assertEqual((status, fields["error"]), ("FAIL", "no-check-runs-read"))
        self.assertTrue(any("--check-runs" in line for line in lines))

    def test_an_unreadable_file_refuses(self):
        status, fields, _ = self.run_handler(checks="{not json")
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-read"))

    def test_saved_reads_judge_through_the_handler(self):
        status, fields, _ = self.run_handler(
            checks=checks(run("tests")), pr=pr()
        )
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))

    def test_a_foreign_head_run_in_saved_reads_reads_partial(self):
        # Issue #898 through the handler: the saved
        # payload carries a run for another head, and
        # the verdict names the loss instead of judging
        # or dropping it.
        status, fields, lines = self.run_handler(
            checks=checks(
                run("tests"),
                run("prove", conclusion="failure", head_sha="other999"),
            ),
            pr=pr(),
        )
        self.assertEqual((status, fields["state"]), ("FAIL", "partial-read"))
        self.assertEqual(fields["lost_runs"], 1)
        self.assertTrue(any("different heads" in line for line in lines))

    def test_the_connector_envelope_unwraps_at_the_read_seam(self):
        envelope = {
            "result": {
                "content": [
                    {"type": "text", "text": json.dumps(checks(run("tests")))}
                ]
            }
        }
        status, fields, _ = self.run_handler(checks=envelope, pr=pr())
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))


class EnrollmentSelectionTests(unittest.TestCase):
    """The derived form's door selection (issue
    #1812): with no door named, the surface's
    enrollment — stubbed at the derivation seam —
    chooses between the chain's composition and the
    file form's judgement of handed reads, fresh on
    every invocation; a door the caller names stands
    unmarked, exactly as before."""

    ANSWER = {
        "repo": "ViraXVespa/GameRight",
        "pr": 11,
        "issue": None,
        "head_sha": "abc123",
        "status": "PASS",
        "state": "mergeable",
        "lines": ["PR verify: MERGEABLE — settled green, mergeable."],
        "table": [],
        "fields": {"state": "mergeable", "checks": "green",
                   "mergeability": "mergeable", "source": "journal"},
        "served_at": 1_800_000_000.0,
    }

    def run_handler(self, derived, read=None, files=None, **arg_overrides):
        paths = {}
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        for key, payload in (files or {}).items():
            path = Path(tmp) / f"{key}.json"
            path.write_text(json.dumps(payload))
            paths[key] = str(path)
        args = SimpleNamespace(
            check_runs=paths.get("checks", ""),
            pr_read=paths.get("pr", ""),
            issue_read="",
            serve="",
            repo="ViraXVespa/GameRight",
            pr="11",
            issue="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
        originals = (
            statusprverify.verify.derived_serve,
            statusprverify.serve._serve_read,
        )
        statusprverify.verify.derived_serve = lambda: derived
        if read is not None:
            statusprverify.serve._serve_read = read
        try:
            status, fields = statusprverify.pr_verify(ctx)
        finally:
            statusprverify.verify.derived_serve, statusprverify.serve._serve_read = originals
        return status, fields, out.buffered

    def forbidden_read(self, url):
        raise AssertionError("the chain was asked on the file door")

    def test_an_enrolled_surface_reads_the_chain(self):
        asked = []

        def read(url):
            asked.append(url)
            return dict(self.ANSWER), None

        status, fields, _ = self.run_handler("http://127.0.0.1:9999", read)
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["enrollment"], "enrolled")
        self.assertTrue(asked[0].startswith("http://127.0.0.1:9999/pr-verdict?"))

    def test_the_derived_door_matches_the_named_door(self):
        read = lambda url: (dict(self.ANSWER), None)  # noqa: E731
        derived_run = self.run_handler("http://127.0.0.1:9999", read)
        named_run = self.run_handler(
            None, read, serve="http://127.0.0.1:9999"
        )
        self.assertEqual(derived_run[0], named_run[0])
        self.assertEqual(derived_run[2], named_run[2])
        derived_fields = dict(derived_run[1])
        derived_fields.pop("enrollment")
        self.assertEqual(derived_fields, named_run[1])
        self.assertNotIn("enrollment", named_run[1])

    def test_an_enrolled_surface_with_no_target_refuses_as_the_serve_form(self):
        status, fields, _ = self.run_handler(
            "http://127.0.0.1:9999", self.forbidden_read, repo="", pr=""
        )
        self.assertEqual(fields["error"], "no-serve-target")
        self.assertEqual(fields["enrollment"], "enrolled")

    def test_an_enrolled_surface_still_judges_handed_reads_without_a_target(self):
        status, fields, _ = self.run_handler(
            "http://127.0.0.1:9999",
            self.forbidden_read,
            files={"checks": checks(run("tests")), "pr": pr()},
            repo="",
            pr="",
        )
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["enrollment"], "enrolled")

    def test_an_unenrolled_surface_judges_handed_reads(self):
        status, fields, _ = self.run_handler(
            None,
            self.forbidden_read,
            files={"checks": checks(run("tests")), "pr": pr()},
        )
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["enrollment"], "not-enrolled")

    def test_an_unenrolled_surface_with_nothing_handed_refuses_as_the_file_form(self):
        status, fields, _ = self.run_handler(None, self.forbidden_read)
        self.assertEqual(fields["error"], "no-check-runs-read")
        self.assertEqual(fields["enrollment"], "not-enrolled")

    def test_the_door_is_rederived_at_every_read(self):
        read = lambda url: (dict(self.ANSWER), None)  # noqa: E731
        files = {"checks": checks(run("tests")), "pr": pr()}
        first = self.run_handler("http://127.0.0.1:9999", read, files=files)
        second = self.run_handler(None, self.forbidden_read, files=files)
        # The same ask, two surfaces' states: the chain
        # judged the first (its fields carry the
        # serve's own source), the handed reads the
        # second — the crossing changed the door with
        # no restart and no configuration act.
        self.assertEqual(first[1]["source"], "journal")
        self.assertEqual(first[1]["enrollment"], "enrolled")
        self.assertNotIn("source", second[1])
        self.assertEqual(second[1]["enrollment"], "not-enrolled")
        self.assertEqual(second[1]["state"], "mergeable")


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "pr-verify")
        self.assertEqual(mcp.ACCESS["status pr-verify"], "read")


if __name__ == "__main__":
    unittest.main()
