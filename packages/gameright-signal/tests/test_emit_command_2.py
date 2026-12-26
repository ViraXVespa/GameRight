from __future__ import annotations
from emitcommandkit import *  # noqa: F401,F403
import json
from gameright.signal.runtimeadapter import RuntimeAdapter  # noqa: E402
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
                "--door", "the rename chain", "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("the rename chain", out)
        self.assertIn("signal", out)
        self.assertIn("status", out)
        self.assertFalse(self.emissions.exists())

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
                "--door", "signal.bogus", "--file", str(self.emissions))
            self.assertNotEqual(code, 0)
            self.assertIn("bogus", out)
            self.assertIn("journal", out)
            code, out = self.emit(
                "started", "--worker", "w-4", "--line", "A line stands here",
                "--door", "status.journal", "--file", str(self.emissions))
            self.assertNotEqual(code, 0)
            self.assertIn("states its work whole", out)
        self.assertFalse(self.emissions.exists())

    def test_a_stated_door_with_no_map_standing_is_not_carried(self):
        # Where no map stands over the wrapper, the statement
        # cannot resolve: the emission lands carrying no door,
        # and the act's own lines state the door was not
        # carried and why — the absence is stated, not
        # papered over.
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        with _standing_in(self.tmp_path):
            code, out = self.emit(
                "started", "--worker", "w-5", "--issue", "GameRight#1229",
                "--desk", "GameRight desk", "--line", "Emitting with no map standing",
                "--door", "signal", "--started-at", "110",
                "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        self.assertIn("is not carried", out)
        self.assertIn("no door", out)

        first = json.loads(self.emissions.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(first["worker"]["door"], "")

        events = adapter.poll(now=210.0)
        self.assertEqual([e.type for e in events], ["worker.started"])
        self.assertEqual(events[0].door, "")

    def test_emit_refuses_a_door_outside_the_grammar_and_writes_nothing(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--door", "d" * 121, "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("120 characters", out)
        self.assertFalse(self.emissions.exists())

    def test_emit_refuses_a_phase_the_loop_does_not_state(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--phase", "polish", "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("polish", out)
        self.assertFalse(self.emissions.exists())

    def test_emit_under_a_deployment_names_its_emissions_file(self):
        deployment = self.tmp_path / "deployment"
        deployment.mkdir()
        code, out = self.emit(
            "started", "--worker", "w-2", "--line", "Standing the deployment up",
            "--deployment", str(deployment))
        self.assertEqual(code, 0, out)
        self.assertTrue((deployment / "emissions.jsonl").is_file())

    def test_emit_refuses_a_missing_line_and_writes_nothing(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("no viewer line", out)
        self.assertFalse(self.emissions.exists())

    def test_emit_refuses_an_over_limit_line_naming_the_count(self):
        line = " ".join(["word"] * 16)
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", line,
            "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("carries 16", out)
        self.assertFalse(self.emissions.exists())
