from flowreentrykit import *  # noqa: F401,F403
import unittest
from gameright.core.flowrun import count_corrections, execute_gather
from flowreentrykit import DIFF_FIXED, deposit, failed_run, make_tree, run_chain, run_implement, run_prove


class CorrectionCountingTests(unittest.TestCase):
    def test_counting_reads_the_records(self):
        root = make_tree()
        failed_run(root)
        run_implement(root, executor=deposit(DIFF_FIXED))
        run_prove(root)
        # A second, plain run in the same tree: no prove,
        # no correction.
        run_chain(root, run_id="run2")
        # A damaged record is named, never silently skipped.
        broken = root / "flow-runs" / "run3"
        broken.mkdir(parents=True)
        (broken / "record.json").write_text("{not json", encoding="utf-8")

        counts, unreadable = count_corrections(root)
        self.assertEqual(unreadable, ["run3"])
        self.assertEqual(counts["runs"], 2)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["unsealed"], 0)
        self.assertEqual(counts["rerun_passed"], 1)
        self.assertEqual(counts["rerun_failed"], 0)
        self.assertEqual(counts["rerun_not_run"], 0)


if __name__ == "__main__":
    unittest.main()
