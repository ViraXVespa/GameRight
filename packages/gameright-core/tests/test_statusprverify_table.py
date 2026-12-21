"""The judged per-check table on ``status pr-verify`` (issue #1236).

One row per kept run — name, status, conclusion — above the
verdict lines. The verdict itself is unchanged.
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

    def test_a_superseded_run_is_not_a_row(self):
        _status, _fields, lines = printed(
            checks=checks(
                run("tests", conclusion="failure", started=T0),
                run("tests", conclusion="success", started=T1),
            ),
            pr=pr(),
        )
        self.assertIn("tests\tcompleted\tsuccess", lines)
        self.assertNotIn("tests\tcompleted\tfailure", lines)

    def test_an_empty_read_prints_no_table(self):
        status, fields, lines = printed(checks=checks(), pr=pr())
        self.assertEqual((status, fields["state"]), ("FAIL", "empty-read"))
        self.assertFalse(any("judged checks" in line for line in lines))
        self.assertTrue(any("empty read is not a state" in line for line in lines))

    def test_a_set_aside_green_run_is_not_a_row(self):
        _status, fields, lines = printed(
            checks=checks(
                run("changelog", conclusion="failure", started=T0,
                    id=201, check_suite={"id": 81}),
                run("changelog", conclusion="skipped", started=T1,
                    id=202, check_suite={"id": 82}),
            ),
            pr=pr(),
        )
        self.assertEqual(fields["state"], "red")
        self.assertEqual(fields["contested"], ["changelog"])
        self.assertIn("changelog\tcompleted\tfailure", lines)
        self.assertNotIn("changelog\tcompleted\tskipped", lines)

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


if __name__ == "__main__":
    unittest.main()
