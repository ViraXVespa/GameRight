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
from statusmechanismkit import CHECKPOINT, CONFIG, make_tree


class GrammarTests(unittest.TestCase):
    def test_step_lines_parse_with_their_headings(self):
        steps = parse_next_steps(CHECKPOINT)
        self.assertEqual(len(steps), 2)
        self.assertEqual(steps[0]["context"], "Program 1 — Widgets")
        self.assertEqual(steps[1]["context"], "Program 2 — Gadgets")
        self.assertTrue(steps[0]["text"].startswith("the running worker"))

    def test_only_step_lines_are_steps(self):
        text = (
            "# Checkpoint\n\nThe next step is obvious.\n\n"
            "- Next step: a bullet is not a step line.\n\n"
            "Next steps are discussed here.\n"
        )
        self.assertEqual(parse_next_steps(text), [])

    def test_board_references_dedupe_and_keep_order(self):
        refs = extract_references(
            "advancing PRs #10/#11 toward merge, and #10 again, "
            "plus acme/widgets#12"
        )
        boards = [r for r in refs if r["kind"] == "board"]
        self.assertEqual(
            [(r["repo"], r["number"]) for r in boards],
            [("", 10), ("", 11), ("acme/widgets", 12)],
        )

    def test_queue_e_is_not_a_queue_reference(self):
        refs = extract_references("then five-games sweep → Queue E → ship prep")
        self.assertNotIn("queue", [r["kind"] for r in refs])

    def test_the_queue_spellings_match(self):
        for text in ("laptop-queue jobs behind it", "the queue job runs", "a laptop queue read"):
            kinds = [r["kind"] for r in extract_references(text)]
            self.assertIn("queue", kinds, text)

    def test_one_reference_per_kind(self):
        refs = extract_references("the workers wait on the other workers and the loop's loop")
        kinds = [r["kind"] for r in refs]
        self.assertEqual(kinds.count("worker"), 1)
        self.assertEqual(kinds.count("loop"), 1)


class ConfigTests(unittest.TestCase):
    def test_an_unknown_mechanism_kind_is_a_config_problem(self):
        config = CONFIG.replace("queue: queue-status", "flux: flux-status")
        tmp, root = make_tree({"design/status.yaml": config})
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(any("flux" in p for p in problems), problems)

    def test_profile_mechanisms_replace_the_top_level_map(self):
        text = (
            "repos:\n  - acme/widgets\nmechanisms:\n  queue: top-queue\n"
            "requesters:\n  hub:\n    mechanisms:\n      worker: hub-workers\n"
        )
        tmp, root = make_tree({"design/status.yaml": text})
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "hub", None, "", "")
        self.assertEqual(watch.mechanisms, {"worker": "hub-workers"})
        watch = statuspacket.resolve_watch(config, "other", None, "", "")
        self.assertEqual(watch.mechanisms, {"queue": "top-queue"})
