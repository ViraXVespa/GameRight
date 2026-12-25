from statusflowkit import *  # noqa: F401,F403
import json
import unittest
from statusflowkit import CONFIG, FINISH_ISO, LATER, LATER_FINISH, T0, clean_gh, flow_tree, read_state, run_populate


class PopulateTests(unittest.TestCase):
    def test_populate_writes_staging_and_pr_report(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        found_, staging = run_populate(root, clean_gh())
        self.assertEqual(found_.status, "PASS")
        self.assertIsNotNone(staging)
        stage_file = root / "status-flow" / "staging-hub.json"
        self.assertTrue(stage_file.is_file())
        record = json.loads(stage_file.read_text(encoding="utf-8"))
        self.assertEqual(record["kind"], "gameright-status-staging")
        self.assertEqual(record["requester"], "hub")
        self.assertEqual(record["read_finished_at"], FINISH_ISO)
        pr_file = root / "status-flow" / "prs-hub-widgets.json"
        self.assertTrue(pr_file.is_file())
        pr_record = json.loads(pr_file.read_text(encoding="utf-8"))
        self.assertEqual(pr_record["repo"], "acme/widgets")
        self.assertEqual(pr_record["merged_count"], 1)
        self.assertEqual(pr_record["merged"][0]["number"], 10)
        self.assertEqual(pr_record["window"]["since"], T0)
        self.assertEqual(pr_record["window"]["until"], FINISH_ISO)

    def test_watermark_advances_to_the_read_finish_not_the_run_start(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        run_populate(root, clean_gh())
        marks = read_state(root)["watermarks"]
        self.assertEqual(marks["hub"]["acme/widgets"], FINISH_ISO)

    def test_windows_tile_across_populates(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        run_populate(root, clean_gh())
        found_, staging = run_populate(
            root, clean_gh(), finish=LATER_FINISH, now=LATER
        )
        self.assertEqual(found_.status, "PASS")
        section = staging["packet"]["repos"][0]
        self.assertEqual(section["window"]["since"], FINISH_ISO)
        clock = staging["packet"]["clocks"]["since_last_report"]
        self.assertEqual(clock["previous_run_at"], FINISH_ISO)
        self.assertIn("previous read finished", clock["source"])

    def test_populate_dry_run_writes_nothing(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        before = (root / "design" / "status-watermarks.json").read_bytes()
        found_, staging = run_populate(root, clean_gh(), dry_run=True)
        self.assertEqual(found_.status, "PASS")
        self.assertIsNotNone(staging)
        self.assertFalse((root / "status-flow").exists())
        after = (root / "design" / "status-watermarks.json").read_bytes()
        self.assertEqual(before, after)

    def test_populate_without_checkpoint_refuses_before_the_window(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = flow_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found_, staging = run_populate(root, clean_gh())
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["error"], "no-checkpoint")
        self.assertIsNone(staging)
        marks = read_state(root)["watermarks"]
        self.assertEqual(marks["hub"]["acme/widgets"], T0)
