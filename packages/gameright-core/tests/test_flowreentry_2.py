from flowreentrykit import *  # noqa: F401,F403
from gameright.core.flowrun import count_corrections, execute_gather
from flowreentrykit import DIFF_FIXED, deposit, deposit_nothing, entries_of, failed_run, make_tree, record_of, run_implement, run_prove


class ReentryLoop_part2:
    def test_the_open_reentry_awaits_and_continues(self):
        root = make_tree()
        failed_run(root)
        status, lines, fields, _r = run_implement(root)
        out = "\n".join(lines)
        self.assertEqual(status, "INFO", out)
        self.assertEqual(fields["state"], "awaiting")
        self.assertIn("CORRECTIVE RE-ENTRY (attempt 2)", out)
        record = record_of(root)
        self.assertEqual(len(record["corrections"]), 1)
        self.assertEqual(record["corrections"][0]["state"], "open")
        implements = entries_of(root, "implement")
        self.assertEqual([i["attempt"] for i in implements], [1, 2])
        self.assertEqual(implements[1]["state"], "awaiting")

        # Prove refuses while the re-entered implement
        # stands awaiting: the rerun has no change to judge.
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "input-not-standing")
        self.assertIn("still awaiting", out)

        # A repeat call re-displays the assignment; the
        # correction does not open twice.
        status, lines, fields, _r = run_implement(root)
        self.assertEqual(status, "INFO")
        self.assertEqual(fields["state"], "awaiting")
        self.assertEqual(len(record_of(root)["corrections"]), 1)

        status, _l, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["attempt"], 2)
        self.assertEqual(
            record_of(root)["corrections"][0]["state"], "sealed"
        )

    def test_an_empty_reentry_unseals_the_correction(self):
        root = make_tree()
        failed_run(root)
        status, lines, _f, _r = run_implement(
            root, executor=deposit_nothing
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        implements = entries_of(root, "implement")
        self.assertEqual([i["attempt"] for i in implements], [1, 2])
        self.assertEqual(implements[1]["state"], "failed")
        correction = record_of(root)["corrections"][0]
        self.assertEqual(correction["state"], "unsealed")
        self.assertIn("detail", correction)

        # Prove refuses: the loop is over.
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("the loop is over", out)

        counts, _u = count_corrections(root)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["unsealed"], 1)
        self.assertEqual(counts["rerun_not_run"], 1)
