from __future__ import annotations
from emitcommandkit import *  # noqa: F401,F403
from emitcommandkit import _standing_in


class EmitCommand_part2:
    def test_a_door_the_map_does_not_declare_is_refused_and_writes_nothing(self):
        # The entry's stated behavior where a map stands: a
        # name the map does not declare — the first supply's
        # batch names among them — is refused in plain words
        # naming the declared doors, and nothing is written.
        tree = self.fixture_tree()
        with _standing_in(tree):
            code, out = self.emit(
                "started", "--worker", "w-4", "--line", "A line stands here",
                "--door", "the rename chain")
        self.assertNotEqual(code, 0)
        self.assertIn("the rename chain", out)
        self.assertIn("signal", out)
        self.assertIn("status", out)
        self.assertEqual(self.captured, [])

    def test_an_address_with_a_job_the_door_does_not_carry_is_refused(self):
        # The job half of an address is checked against the
        # jobs the door declares, never asserted past them:
        # an undeclared job is refused naming the door's jobs,
        # and a job under a door that states its work whole
        # is refused on that ground.
        tree = self.fixture_tree()
        with _standing_in(tree):
            code, out = self.emit(
                "started", "--worker", "w-4", "--line", "A line stands here",
                "--door", "signal.bogus")
            self.assertNotEqual(code, 0)
            self.assertIn("bogus", out)
            self.assertIn("journal", out)
            code, out = self.emit(
                "started", "--worker", "w-4", "--line", "A line stands here",
                "--door", "status.journal")
            self.assertNotEqual(code, 0)
            self.assertIn("states its work whole", out)
        self.assertEqual(self.captured, [])

    def test_a_stated_door_with_no_map_standing_is_not_carried(self):
        # Where no map stands over the wrapper, the statement
        # cannot resolve: the emission lands carrying no door,
        # and the act's own lines state the door was not
        # carried and why — the absence is stated, not
        # papered over.
        with _standing_in(self.tmp_path):
            code, out = self.emit(
                "started", "--worker", "w-5", "--issue", "GameRight#1229",
                "--desk", "GameRight desk", "--line", "Emitting with no map standing",
                "--door", "signal", "--started-at", "110")
        self.assertEqual(code, 0, out)
        self.assertIn("is not carried", out)
        self.assertIn("no door", out)

        self.assertEqual(len(self.captured), 1)
        self.assertEqual(self.captured[0]["type"], "worker.started")
        self.assertEqual(self.captured[0]["door"], "")

    def test_emit_refuses_a_door_outside_the_grammar_and_writes_nothing(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--door", "d" * 121)
        self.assertNotEqual(code, 0)
        self.assertIn("120 characters", out)
        self.assertEqual(self.captured, [])

    def test_emit_refuses_a_phase_the_loop_does_not_state(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--phase", "polish")
        self.assertNotEqual(code, 0)
        self.assertIn("polish", out)
        self.assertEqual(self.captured, [])

    def test_emit_under_a_deployment_publishes_and_writes_no_file(self):
        # The deployment names the dispatch's layer, not a
        # file (GR #2820): the emission publishes through
        # the carriage in the act, and no emissions file
        # stands in the deployment afterwards.
        deployment = self.tmp_path / "deployment"
        deployment.mkdir()
        code, out = self.emit(
            "started", "--worker", "w-2", "--line", "Standing the deployment up",
            "--deployment", str(deployment))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.captured), 1)
        self.assertFalse((deployment / "emissions.jsonl").exists())

    def test_emit_refuses_a_missing_line_and_writes_nothing(self):
        code, out = self.emit(
            "started", "--worker", "w-1")
        self.assertNotEqual(code, 0)
        self.assertIn("no viewer line", out)
        self.assertEqual(self.captured, [])

    def test_emit_refuses_an_over_limit_line_naming_the_count(self):
        line = " ".join(["word"] * 16)
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", line)
        self.assertNotEqual(code, 0)
        self.assertIn("carries 16", out)
        self.assertEqual(self.captured, [])
