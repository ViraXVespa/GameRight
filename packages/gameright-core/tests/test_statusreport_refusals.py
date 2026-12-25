from statusreportkit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, found, mcp, statuspacket, statusreport, statustool
from statusreportkit import BULLETS, CHECKPOINT, CONFIG, T0, clean_gh, report_tree, run_report, seed_state


class RefusalTests(unittest.TestCase):
    def test_no_checkpoint_configured_writes_nothing(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = report_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-checkpoint")
        self.assertIsNone(text)
        self.assertFalse((root / "status-packet.json").exists())

    def test_checkpoint_file_missing(self):
        tmp, root = report_tree(checkpoint=None)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "checkpoint-missing")
        self.assertFalse((root / "status-packet.json").exists())

    def test_block_absent_refuses_before_generation(self):
        tmp, root = report_tree(checkpoint="# Checkpoint\n\nProse only.\n")
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIn("no Active Work block", found.lines[0])
        self.assertFalse((root / "status-packet.json").exists())

    def test_malformed_entry_line_refuses(self):
        bad = CHECKPOINT.replace(
            "- widgets - Wiring the status report",
            "widgets are being wired",
        )
        tmp, root = report_tree(checkpoint=bad)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIn("not an entry", found.lines[0])

    def test_empty_block_refuses(self):
        empty = (
            "# Checkpoint\n\n"
            "## Active Work (machine-lifted — gameright status report)\n\n"
            "## Stall check\n"
        )
        tmp, root = report_tree(checkpoint=empty)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIn("names no entries", found.lines[0])

    def test_unknown_bullets_section_refuses(self):
        bullets = BULLETS.replace("## widgets", "## sprockets")
        tmp, root = report_tree(bullets=bullets)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-bullets")
        self.assertFalse((root / "status-packet.json").exists())

    def test_non_bullet_line_refuses(self):
        bullets = BULLETS.replace("- Shipped the thing", "Shipped the thing")
        tmp, root = report_tree(bullets=bullets)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-bullets")

    def test_first_run_refuses_the_second_clock_after_generation(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unsourced-field")
        self.assertIn("baseline", found.lines[0])
        self.assertIsNone(text)
        # The packet itself was generated and stands.
        self.assertTrue((root / "status-packet.json").is_file())

    def test_unrecorded_prior_figure_refuses_once_then_heals(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"hub": {"acme/widgets": T0}}, version=1)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unsourced-field")
        self.assertIn("Roadmap Progress", found.lines[0])
        # The refused run recorded the figure; the next report
        # carries the delta (0: the fixture roadmap did not move).
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertIn("Roadmap Progress - 0%", text)

    def test_no_deadline_refuses_the_first_line(self):
        config = CONFIG.replace(
            "    deadlines:\n      game release: 2026-01-20T00:00:00Z\n", ""
        )
        tmp, root = report_tree(config=config)
        self.addCleanup(tmp.cleanup)
        seed_state(
            root,
            {"hub": {"acme/widgets": T0}},
            roadmaps={
                "hub": {
                    "acme/widgets": {"done": 0, "total": 2, "percent": 40}
                }
            },
        )
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unsourced-field")
        self.assertIn("first line", found.lines[0])


if __name__ == "__main__":
    unittest.main()
