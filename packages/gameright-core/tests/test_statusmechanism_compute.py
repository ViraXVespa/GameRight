from statusmechanismkit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, found, mcp, platformfact, statusmechanism, statuspacket, statustool
from gameright.core.statusmechanism import (
    compute_section,
    extract_references,
    parse_next_steps,
    resolve_references,
    run_mechanism_check,
)
from statusmechanismkit import board, section_for, substrates


class ComputeTests(unittest.TestCase):
    def test_live_board_reference_is_ok(self):
        section = section_for(
            "## P\nNext step: advancing PR #10 toward merge.\n",
            [board("acme/widgets", prs={10})],
        )
        self.assertEqual(section["state"], "sound")
        self.assertEqual(section["steps"][0]["verdict"], "ok")
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "live"
        )

    def test_spent_reference_is_dead(self):
        steps = parse_next_steps("## P\nNext step: advancing PR #10.\n")
        resolutions = {
            ("", 10): {
                "state": "spent", "repo": "acme/widgets",
                "via": "pr", "merged": True,
            }
        }
        section = section_for(
            "## P\nNext step: advancing PR #10.\n",
            [board("acme/widgets")],
            resolutions=resolutions,
        )
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "spent"
        )
        self.assertEqual(section["steps"][0]["verdict"], "dead")
        self.assertEqual(section["state"], "defective")

    def test_unresolved_reference_is_dead(self):
        steps = parse_next_steps("## P\nNext step: advancing #99.\n")
        resolutions = {
            ("", 99): {
                "state": "absent", "repo": "", "via": "", "merged": False,
            }
        }
        section = section_for(
            "## P\nNext step: advancing #99.\n",
            [board("acme/widgets")],
            resolutions=resolutions,
        )
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "unresolved"
        )
        self.assertEqual(section["steps"][0]["verdict"], "dead")

    def test_unread_board_leaves_the_reference_unverified(self):
        section = section_for(
            "## P\nNext step: advancing PR #10 toward merge.\n",
            [board("acme/widgets", problem="could not read")],
        )
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "unverified"
        )
        self.assertEqual(section["steps"][0]["verdict"], "unverified")
        self.assertEqual(section["state"], "partial")

    def test_bare_step_is_the_r6_defect(self):
        section = section_for(
            "## P\nNext step: keep going carefully.\n",
            [board("acme/widgets", prs={10})],
        )
        self.assertEqual(section["steps"][0]["verdict"], "bare")
        self.assertEqual(section["state"], "defective")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(any("mechanism-less" in line for line in lines))

    def test_queue_live_empty_and_undeclared(self):
        text = "## P\nNext step: laptop-queue jobs carry it.\n"
        boards = [board("acme/widgets")]
        live = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", "pending: 2 file(s)\nrunning: 0 file(s)\n", "")),
        )
        self.assertEqual(live["steps"][0]["verdict"], "ok")
        empty = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", "pending: 0 file(s)\nrunning: 0 file(s)\n", "")),
        )
        self.assertEqual(
            empty["steps"][0]["references"][0]["verdict"], "not-live"
        )
        self.assertEqual(empty["steps"][0]["verdict"], "dead")
        undeclared = section_for(text, boards)
        self.assertEqual(
            undeclared["steps"][0]["references"][0]["verdict"],
            "unverified",
        )
        self.assertEqual(undeclared["state"], "partial")
        self.assertEqual(
            undeclared["substrates"]["queue"]["state"], "undeclared"
        )

    def test_queue_failed_and_unreadable_output_are_unverified(self):
        text = "## P\nNext step: laptop-queue jobs carry it.\n"
        boards = [board("acme/widgets")]
        failed = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", None, "the command exited 1")),
        )
        self.assertEqual(
            failed["steps"][0]["references"][0]["verdict"], "unverified"
        )
        self.assertEqual(failed["substrates"]["queue"]["state"], "failed")
        odd = section_for(
            text, boards,
            subs=substrates(queue=("queue-status", "all quiet here\n", "")),
        )
        self.assertEqual(
            odd["steps"][0]["references"][0]["verdict"], "unverified"
        )

    def test_worker_substrate_live_and_empty(self):
        text = "## P\nNext step: the running worker carries it.\n"
        boards = [board("acme/widgets")]
        live = section_for(
            text, boards,
            subs=substrates(worker=("worker-list", "worker-a\n", "")),
        )
        self.assertEqual(live["steps"][0]["verdict"], "ok")
        empty = section_for(
            text, boards,
            subs=substrates(worker=("worker-list", "\n", "")),
        )
        self.assertEqual(empty["steps"][0]["verdict"], "dead")

    def test_loop_reads_the_boards(self):
        text = "## P\nNext step: HQ's own claim loop carries it.\n"
        live = section_for(text, [board("acme/widgets", claims=1)])
        self.assertEqual(live["steps"][0]["verdict"], "ok")
        by_prs = section_for(text, [board("acme/widgets", prs={5})])
        self.assertEqual(by_prs["steps"][0]["verdict"], "ok")
        quiet = section_for(text, [board("acme/widgets")])
        self.assertEqual(
            quiet["steps"][0]["references"][0]["verdict"], "not-live"
        )
        unread = section_for(
            text, [board("acme/widgets", problem="could not read")]
        )
        self.assertEqual(
            unread["steps"][0]["references"][0]["verdict"], "unverified"
        )

    def test_the_owner_is_a_human_gate_not_a_verification(self):
        section = section_for(
            "## P\nNext step: Vira's release lifts the hold.\n",
            [board("acme/widgets")],
        )
        step = section["steps"][0]
        self.assertEqual(step["verdict"], "human-gated")
        self.assertEqual(step["references"][0]["verdict"], "human")
        self.assertEqual(section["state"], "sound")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(
            any("cannot verify a person" in line for line in lines)
        )

    def test_unverified_outranks_the_human_gate(self):
        section = section_for(
            "## P\nNext step: the worker runs until Vira reviews.\n",
            [board("acme/widgets")],
        )
        self.assertEqual(section["steps"][0]["verdict"], "unverified")
        self.assertEqual(section["state"], "partial")

    def test_no_steps_is_a_named_state(self):
        section = section_for(
            "# Checkpoint\n\nNo step lines here.\n",
            [board("acme/widgets", prs={10})],
        )
        self.assertEqual(section["state"], "no-steps")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(any("no next steps" in line for line in lines))

    def test_a_live_reference_carries_a_step_with_unverified_company(self):
        section = section_for(
            "## P\nNext step: the worker advances PR #10.\n",
            [board("acme/widgets", prs={10})],
        )
        step = section["steps"][0]
        self.assertEqual(step["verdict"], "ok")
        self.assertEqual(section["state"], "sound")
        lines = statusmechanism.section_lines(section)
        self.assertTrue(any("not verified" in line for line in lines))
