"""The judged per-check table on ``status pr-verify`` (issue #1236).

One row per kept run — name, status, conclusion — above the
verdict lines. On a red verdict, one fail-reason line per
failing judged check follows the table (issue #1842). The
verdict itself is unchanged.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, statusprverify
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

T0 = "2026-12-15T10:00:00Z"
T1 = "2026-12-15T10:05:00Z"


def run(name, status="completed", conclusion="success", started=T0, **extra):
    fact = {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started,
        "head_sha": "abc123",
    }
    fact.update(extra)
    return fact


def checks(*runs):
    return {"total_count": len(runs), "check_runs": list(runs)}


def pr(**overrides):
    fact = {
        "state": "open",
        "merged_at": None,
        "merge_commit_sha": None,
        "mergeable_state": "clean",
        "mergeable": True,
        "draft": False,
        "head": {"sha": "abc123", "ref": "work/x"},
    }
    fact.update(overrides)
    return fact


def printed(**files):
    paths = {}
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for key, payload in files.items():
        path = root / f"{key}.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        paths[key] = str(path)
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
    tmp.cleanup()
    return status, fields, out.buffered


class JudgedTableTests(unittest.TestCase):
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
