from statusprverifykit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, mcp, statusprverify
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry


class ServeFormTests(unittest.TestCase):
    """The serve form (issue #1698): with --serve the
    command asks the signal serve for the verdict the
    serve composed from the journal, prints it in the
    standing output form, and returns its standing —
    spending no GitHub API on the asking. The serve
    read is stubbed at the module's seam; no test
    touches a network."""

    ANSWER = {
        "repo": "ViraXVespa/GameRight",
        "pr": 11,
        "issue": None,
        "head_sha": "abc123",
        "status": "PASS",
        "state": "mergeable",
        "lines": ["PR verify: MERGEABLE — settled green, mergeable."],
        "table": ["PR verify: judged checks: name, status, conclusion",
                  "tests\tcompleted\tsuccess"],
        "fields": {"state": "mergeable", "checks": "green",
                   "mergeability": "mergeable", "source": "journal"},
        "served_at": 1_800_000_000.0,
    }

    def run_serve(self, read, **arg_overrides):
        args = SimpleNamespace(
            check_runs="", pr_read="", issue_read="",
            serve="https://serve.example", repo="ViraXVespa/GameRight",
            pr="11", issue="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
        original = statusprverify.serve._serve_read
        statusprverify.serve._serve_read = read
        try:
            status, fields = statusprverify.pr_verify(ctx)
        finally:
            statusprverify.serve._serve_read = original
        return status, fields, out.buffered

    def test_the_serve_verdict_passes_through(self):
        asked = []

        def read(url):
            asked.append(url)
            return dict(self.ANSWER), None

        status, fields, lines = self.run_serve(read)
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["source"], "journal")
        self.assertIn("/pr-verdict?", asked[0])
        self.assertIn("repo=ViraXVespa%2FGameRight", asked[0])
        self.assertIn("pr=11", asked[0])
        # The judged table prints before the verdict lines,
        # the file form's own order.
        self.assertLess(
            lines.index("PR verify: judged checks: name, status, conclusion"),
            lines.index("PR verify: MERGEABLE — settled green, mergeable."))
        self.assertFalse(any("fail reason:" in line for line in lines))

    def _red_answer(self, **extra):
        answer = dict(self.ANSWER)
        answer.update(
            status="FAIL",
            state="red",
            lines=[
                "PR verify: NOT MERGEABLE — the settled runs stand "
                "red, named above."
            ],
            table=[
                "PR verify: judged checks: name, status, conclusion",
                "guards\tcompleted\tsuccess",
                "prove\tcompleted\ttimed_out",
                "tests\tcompleted\tfailure",
            ],
            fields={"state": "red", "checks": "red", "source": "journal"},
        )
        answer.update(extra)
        return answer

    def test_a_red_serve_answer_without_reasons_names_them_unavailable(self):
        asked = []

        def read(url):
            asked.append(url)
            return self._red_answer(), None

        status, fields, lines = self.run_serve(read)
        self.assertEqual(len(asked), 1)
        self.assertEqual((status, fields["state"]), ("FAIL", "red"))
        unavailable = (
            "reason unavailable; the source read carries none."
        )
        prove = (
            "PR verify: fail reason: prove (timed_out) — " + unavailable
        )
        tests = (
            "PR verify: fail reason: tests (failure) — " + unavailable
        )
        self.assertIn(prove, lines)
        self.assertIn(tests, lines)
        self.assertLess(lines.index("prove\tcompleted\ttimed_out"), lines.index(prove))
        self.assertLess(lines.index(prove), lines.index(tests))
        self.assertLess(
            lines.index(tests),
            lines.index(
                "PR verify: NOT MERGEABLE — the settled runs stand "
                "red, named above."
            ),
        )
        self.assertFalse(any("guards" in line and "fail reason:" in line for line in lines))

    def test_a_red_serve_answer_prints_the_reasons_it_carries(self):
        answer = self._red_answer(reasons=[
            {"name": "tests", "conclusion": "failure",
             "reason": "shard 0: AssertionError"},
        ])

        def read(url):
            return answer, None

        _status, _fields, lines = self.run_serve(read)
        self.assertIn(
            "PR verify: fail reason: tests (failure) — "
            "shard 0: AssertionError",
            lines,
        )
        self.assertIn(
            "PR verify: fail reason: prove (timed_out) — "
            "reason unavailable; the source read carries none.",
            lines,
        )
        self.assertEqual(sum("fail reason:" in line for line in lines), 2)

    def test_a_green_serve_answer_ignores_a_reasons_list(self):
        answer = dict(self.ANSWER)
        answer["reasons"] = [
            {"name": "tests", "conclusion": "failure",
             "reason": "should not print"},
        ]
        answer["table"] = [
            "PR verify: judged checks: name, status, conclusion",
            "tests\tcompleted\tfailure",
        ]

        _status, fields, lines = self.run_serve(lambda url: (answer, None))
        self.assertEqual(fields["state"], "mergeable")
        self.assertFalse(any("fail reason:" in line for line in lines))
        self.assertNotIn("should not print", "\n".join(lines))

    def test_an_unreachable_serve_refuses_without_a_verdict(self):
        status, fields, lines = self.run_serve(
            lambda url: (None, "the serve cannot be reached"))
        self.assertEqual((status, fields["error"]), ("FAIL", "serve-read"))
        self.assertTrue(any("No verdict was derived" in line for line in lines))

    def test_the_serve_form_names_its_pr_or_refuses(self):
        def forbidden(url):
            raise AssertionError("the serve was asked without a target")

        status, fields, _ = self.run_serve(forbidden, repo="")
        self.assertEqual((status, fields["error"]), ("FAIL", "no-serve-target"))
        status, fields, _ = self.run_serve(forbidden, pr="abc")
        self.assertEqual((status, fields["error"]), ("FAIL", "no-serve-target"))

    def test_a_bad_issue_number_refuses(self):
        status, fields, _ = self.run_serve(
            lambda url: (dict(self.ANSWER), None), issue="x")
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-issue"))
