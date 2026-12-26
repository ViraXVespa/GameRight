from flowreentrykit import *  # noqa: F401,F403
import json
import unittest
from gameright.core.flowrun import count_corrections, execute_gather
from flowreentrykit import CASES_PASSING, DIFF_FAIL, DIFF_FIXED, deposit, entries_of, failed_run, make_tree, record_of, run_chain, run_implement, run_prove
from test_flowreentry_2 import ReentryLoop_part2  # noqa: F401


class ReentryLoopTests(unittest.TestCase, ReentryLoop_part2):
    def test_the_full_loop_fail_correct_rerun_pass(self):
        root = make_tree()
        failed_run(root)
        first_diff = (root / "flow-runs/run1/diff.patch").read_bytes()
        first_verdicts = (root / "flow-runs/run1/verdicts.md").read_bytes()
        first_entries = {
            item["step"]: json.dumps(item, sort_keys=True)
            for item in record_of(root)["steps"]
        }

        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["attempt"], 2)
        self.assertIn("corrective", out)

        record = record_of(root)
        implements = entries_of(root, "implement")
        self.assertEqual([i["attempt"] for i in implements], [1, 2])
        # Attempt 1's entry and artefacts stand unmutated.
        self.assertEqual(
            json.dumps(implements[0], sort_keys=True),
            first_entries["implement"],
        )
        self.assertEqual(
            (root / "flow-runs/run1/diff.patch").read_bytes(), first_diff
        )
        second = implements[1]
        self.assertEqual(second["state"], "done")
        self.assertEqual(
            second["artefacts"]["diff"]["path"],
            "flow-runs/run1/diff.2.patch",
        )
        self.assertEqual(
            (root / "flow-runs/run1/diff.2.patch").read_text(
                encoding="utf-8"
            ),
            DIFF_FIXED,
        )
        self.assertEqual(
            second["reentry"]["answers"]["path"],
            "flow-runs/run1/verdicts.md",
        )
        self.assertEqual(second["inputs"]["verdicts"]["state"], "stands")

        corrections = record["corrections"]
        self.assertEqual(len(corrections), 1)
        correction = corrections[0]
        self.assertEqual(correction["act"], "corrective-edit")
        self.assertEqual(correction["implement_attempt"], 2)
        self.assertEqual(correction["state"], "sealed")
        self.assertEqual(correction["answers"]["outcome"], "FAIL")
        self.assertEqual(correction["answers"]["failed_classes"], ["drift"])
        self.assertEqual(
            correction["answers"]["verdicts"]["path"],
            "flow-runs/run1/verdicts.md",
        )
        self.assertEqual(
            correction["edited"],
            {
                "added": ["src/boot/main.gd"],
                "dropped": ["src/combat/guard.gd"],
                "kept": ["src/notes.txt"],
            },
        )

        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["outcome"], "PASS")
        self.assertEqual(fields["attempt"], 2)
        proves = entries_of(root, "prove")
        self.assertEqual([p["attempt"] for p in proves], [1, 2])
        self.assertEqual(
            json.dumps(proves[0], sort_keys=True), first_entries["prove"]
        )
        self.assertEqual(
            (root / "flow-runs/run1/verdicts.md").read_bytes(),
            first_verdicts,
        )
        rerun = proves[1]
        self.assertEqual(rerun["outcome"], "PASS")
        self.assertEqual(
            rerun["artefacts"]["verdicts"]["path"],
            "flow-runs/run1/verdicts.2.md",
        )
        self.assertEqual(
            rerun["reentry"]["answers"]["path"],
            "flow-runs/run1/verdicts.md",
        )
        text2 = (root / "flow-runs/run1/verdicts.2.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("attempt: 2", text2)
        self.assertIn("outcome: PASS", text2)

        counts, unreadable = count_corrections(root)
        self.assertEqual(unreadable, [])
        self.assertEqual(counts["runs"], 1)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["unsealed"], 0)
        self.assertEqual(counts["rerun_passed"], 1)
        self.assertEqual(counts["rerun_failed"], 0)
        self.assertEqual(counts["rerun_not_run"], 0)

    def test_a_second_failure_is_terminal(self):
        root = make_tree()
        failed_run(root)
        status, _l, _f, _r = run_implement(
            root, executor=deposit(DIFF_FAIL)
        )
        self.assertEqual(status, "PASS")
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["outcome"], "FAIL")
        self.assertEqual(fields["attempt"], 2)
        self.assertIn("corrective edit is spent", out)

        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("one corrective edit", out)
        self.assertEqual(len(entries_of(root, "implement")), 2)

        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("terminal", out)
        self.assertEqual(len(entries_of(root, "prove")), 2)

        counts, _u = count_corrections(root)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["rerun_failed"], 1)

    def test_no_reentry_after_a_pass(self):
        root = make_tree(cases=CASES_PASSING)
        run_chain(root, diff=DIFF_FAIL)
        status, _l, fields, _r = run_prove(root)
        self.assertEqual(fields["outcome"], "PASS")
        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("stands PASS", out)
        self.assertNotIn("corrections", record_of(root))

    def test_no_reentry_after_unproved(self):
        root = make_tree(cases=None)
        run_chain(root)
        status, _l, fields, _r = run_prove(root)
        self.assertEqual(fields["outcome"], "UNPROVED")
        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("UNPROVED", out)
        self.assertNotIn("corrections", record_of(root))

    def test_implement_refuses_before_prove_has_run(self):
        root = make_tree()
        run_chain(root)
        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("has not run", out)
        self.assertIn("run prove first", out)
        self.assertNotIn("corrections", record_of(root))
