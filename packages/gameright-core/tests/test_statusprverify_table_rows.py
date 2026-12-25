from statusprverifytablekit import *  # noqa: F401,F403
import unittest
from test_statusprverify_table_reasons import JudgedTableReasonTests
from statusprverifytablekit import T0, T1, checks, pr, printed, run


class JudgedTableTests(unittest.TestCase, JudgedTableReasonTests):
    def test_each_kept_run_is_a_row_above_the_verdict(self):
        status, fields, lines = printed(
            checks=checks(
                run("guards"),
                run("file-cap", conclusion="skipped"),
                run("tests", conclusion="failure"),
            ),
            pr=pr(),
        )
        self.assertEqual((status, fields["state"]), ("FAIL", "red"))
        self.assertEqual(fields["failing"], ["tests"])
        header = lines.index(
            "PR verify: judged checks: name, status, conclusion"
        )
        verdict = next(i for i, line in enumerate(lines) if "NOT MERGEABLE" in line)
        self.assertLess(header, verdict)
        rows = lines[header + 1:verdict]
        self.assertIn("guards\tcompleted\tsuccess", rows)
        self.assertIn("file-cap\tcompleted\tskipped", rows)
        self.assertIn("tests\tcompleted\tfailure", rows)
        self.assertIn(
            "PR verify: fail reason: tests (failure) — "
            "reason unavailable; the source read carries none.",
            lines,
        )
        self.assertEqual(sum("fail reason:" in line for line in lines), 1)

    def test_a_superseded_run_is_not_a_row(self):
        _status, _fields, lines = printed(
            checks=checks(
                run("tests", conclusion="failure", started=T0,
                    output={"title": "old failure"}),
                run("tests", conclusion="success", started=T1),
            ),
            pr=pr(),
        )
        self.assertIn("tests\tcompleted\tsuccess", lines)
        self.assertNotIn("tests\tcompleted\tfailure", lines)
        self.assertFalse(any("fail reason:" in line for line in lines))
        self.assertNotIn("old failure", "\n".join(lines))

    def test_an_empty_read_prints_no_table(self):
        status, fields, lines = printed(checks=checks(), pr=pr())
        self.assertEqual((status, fields["state"]), ("FAIL", "empty-read"))
        self.assertFalse(any("judged checks" in line for line in lines))
        self.assertFalse(any("fail reason:" in line for line in lines))
        self.assertTrue(any("empty read is not a state" in line for line in lines))

    def test_a_set_aside_green_run_is_not_a_row(self):
        _status, fields, lines = printed(
            checks=checks(
                run("changelog", conclusion="failure", started=T0,
                    id=201, check_suite={"id": 81},
                    output={"title": "the judged failure"}),
                run("changelog", conclusion="skipped", started=T1,
                    id=202, check_suite={"id": 82},
                    output={"title": "the set-aside green"}),
            ),
            pr=pr(),
        )
        self.assertEqual(fields["state"], "red")
        self.assertEqual(fields["contested"], ["changelog"])
        self.assertIn("changelog\tcompleted\tfailure", lines)
        self.assertNotIn("changelog\tcompleted\tskipped", lines)
        self.assertIn(
            "PR verify: fail reason: changelog (failure) — the judged failure",
            lines,
        )
        self.assertNotIn("the set-aside green", "\n".join(lines))
        self.assertEqual(sum("fail reason:" in line for line in lines), 1)

    def test_a_merged_read_still_prints_the_table_and_passes(self):
        status, fields, lines = printed(
            checks=checks(run("prove", conclusion="success")),
            pr=pr(
                state="closed",
                merged_at="2026-12-15T11:00:00Z",
                merge_commit_sha="deadbeef",
            ),
        )
        self.assertEqual((status, fields["state"]), ("PASS", "landed"))
        self.assertIn("prove\tcompleted\tsuccess", lines)
        self.assertFalse(any("fail reason:" in line for line in lines))
        header = lines.index(
            "PR verify: judged checks: name, status, conclusion"
        )
        landed = next(i for i, line in enumerate(lines) if "stands merged" in line)
        self.assertLess(header, landed)

    def test_an_unsettled_run_prints_its_status(self):
        _status, fields, lines = printed(
            checks=checks(run("prove", status="in_progress", conclusion=None)),
            pr=pr(),
        )
        self.assertEqual(fields["state"], "unsettled")
        self.assertIn("prove\tin_progress\tnone", lines)
        self.assertFalse(any("fail reason:" in line for line in lines))
