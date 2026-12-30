from statusprverifytablekit import *  # noqa: F401,F403
import unittest
from statusprverifytablekit import checks, pr, printed, run


class JudgedTableReasonTests:
    def test_a_red_verdict_prints_the_source_reason(self):
        status, fields, lines = printed(
            checks=checks(
                run("guards"),
                run("tests", conclusion="failure", output={
                    "title": "2 failed",
                    "summary": "test_shard_zero failed",
                }),
            ),
            pr=pr(),
        )
        self.assertEqual((status, fields["state"]), ("FAIL", "red"))
        self.assertIn(
            "PR verify: fail reason: tests (failure) — "
            "2 failed — test_shard_zero failed",
            lines,
        )
        self.assertEqual(sum("fail reason:" in line for line in lines), 1)
        reason = next(line for line in lines if "fail reason:" in line)
        self.assertLess(
            lines.index("tests\tcompleted\tfailure"),
            lines.index(reason),
        )
        self.assertLess(
            lines.index(reason),
            next(i for i, line in enumerate(lines) if "NOT MERGEABLE" in line),
        )

    def test_annotations_state_the_reason_when_output_text_is_absent(self):
        _status, _fields, lines = printed(
            checks=checks(run(
                "tests", conclusion="failure",
                annotations=[
                    {"annotation_level": "notice", "message": "a notice"},
                    {"path": "src/a.py", "start_line": 12,
                     "annotation_level": "failure", "message": "assert False"},
                ],
            )),
            pr=pr(),
        )
        self.assertIn(
            "PR verify: fail reason: tests (failure) — "
            "src/a.py:12: assert False",
            lines,
        )
        self.assertNotIn("a notice", "\n".join(lines))

    def test_titled_annotations_carry_the_reason_over_the_platforms_own(self):
        # GR #2864: a board payload mixes the platform's
        # own annotations with the job's — a deprecation
        # warning and the bare exit-code failure, both
        # untitled, standing beside the words a housed
        # check stated under its own title. The reason
        # composes from the titled annotations alone:
        # the check's failure in its own words, not the
        # platform's account of the job around it.
        _status, _fields, lines = printed(
            checks=checks(run(
                "Classify the change set", conclusion="failure",
                annotations=[
                    {"annotation_level": "warning",
                     "path": ".github", "start_line": 4,
                     "message": "Node.js 20 is deprecated."},
                    {"annotation_level": "failure",
                     "path": ".github", "start_line": 24,
                     "message": "Process completed with exit code 1."},
                    {"annotation_level": "failure",
                     "title": "Check the code map",
                     "path": "src/specimen.py",
                     "message": "UNMAPPED src/specimen.py"},
                    {"annotation_level": "failure",
                     "title": "Check the code map",
                     "path": "src/specimen.py",
                     "message": "RESULT FAIL unmapped=1"},
                ],
            )),
            pr=pr(),
        )
        reason = next(line for line in lines if "fail reason:" in line)
        self.assertIn("Check the code map", reason)
        self.assertIn("UNMAPPED src/specimen.py", reason)
        self.assertIn("RESULT FAIL unmapped=1", reason)
        self.assertNotIn("Node.js 20 is deprecated", reason)
        self.assertNotIn("Process completed with exit code 1", reason)

    def test_a_log_tail_is_the_reason_when_nothing_else_is_stated(self):
        body = "HEADER_NOT_TAIL\n" + "\n".join(
            f"line {i}" for i in range(30)
        ) + "\nexit code 1"
        _status, _fields, lines = printed(
            checks=checks(run(
                "tests", conclusion="failure", output={"text": body},
            )),
            pr=pr(),
        )
        reason = next(line for line in lines if "fail reason:" in line)
        self.assertIn("exit code 1", reason)
        self.assertIn("line 23", reason)
        self.assertNotIn("HEADER_NOT_TAIL", reason)
        self.assertNotIn("line 0 ", reason)

    def test_a_long_reason_is_bounded(self):
        _status, _fields, lines = printed(
            checks=checks(run(
                "tests", conclusion="failure",
                output={"title": "T", "summary": "S" * 500},
            )),
            pr=pr(),
        )
        reason = next(line for line in lines if "fail reason:" in line)
        self.assertTrue(reason.startswith(
            "PR verify: fail reason: tests (failure) — T — SSS"
        ))
        self.assertTrue(reason.endswith("..."))
        self.assertLess(len(reason), 500)

    def test_each_failing_check_is_named_and_a_green_one_is_not(self):
        _status, _fields, lines = printed(
            checks=checks(
                run("tests", conclusion="failure",
                    output={"title": "tests broke"}),
                run("prove", conclusion="timed_out",
                    output={"title": "prove timed out"}),
                run("guards", conclusion="success",
                    output={"title": "guards are fine"}),
            ),
            pr=pr(),
        )
        prove = next(i for i, line in enumerate(lines) if "prove (timed_out)" in line)
        tests = next(i for i, line in enumerate(lines) if "tests (failure)" in line)
        self.assertLess(prove, tests)
        self.assertIn("prove timed out", lines[prove])
        self.assertIn("tests broke", lines[tests])
        self.assertNotIn("guards are fine", "\n".join(lines))
        self.assertEqual(sum("fail reason:" in line for line in lines), 2)

    def test_a_partial_read_prints_no_reason_line(self):
        status, fields, lines = printed(
            checks=checks(
                run("tests", conclusion="failure",
                    output={"title": "should not print"}),
                run("prove", conclusion="failure", head_sha="other999"),
            ),
            pr=pr(),
        )
        self.assertEqual((status, fields["state"]), ("FAIL", "partial-read"))
        self.assertFalse(any("fail reason:" in line for line in lines))
        self.assertNotIn("should not print", "\n".join(lines))

    def test_a_conflicting_red_read_prints_no_reason_line(self):
        status, fields, lines = printed(
            checks=checks(run(
                "tests", conclusion="failure",
                output={"title": "should not print"},
            )),
            pr=pr(mergeable_state="dirty", mergeable=False),
        )
        self.assertEqual((status, fields["state"]), ("FAIL", "conflicting"))
        self.assertFalse(any("fail reason:" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
