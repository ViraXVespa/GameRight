"""The shipped dispatch/finish wrapper (issue #1018):
``gameright signal emit`` appends one emission record, in the
runtime adapter's contract shape, to a deployment's emissions
file — and the adapter's intake derives the movement from what
the command wrote. The line discipline is the denomination's:
a line is required, refused over the limit, never trimmed.
Driven through the real CLI surface, as the group's other
commands are.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402
from gameright.signal.runtimeadapter import RuntimeAdapter  # noqa: E402


def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


class EmitCommandTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.logs = self.tmp_path / "logs"
        self.emissions = self.tmp_path / "emissions.jsonl"

    def tearDown(self):
        self._tmpdir.cleanup()

    def emit(self, *args: str) -> tuple[int, str]:
        return _run(["signal", "emit", *args], self.logs)

    def test_emit_writes_the_contract_shape_and_the_adapter_derives_it(self):
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        code, out = self.emit(
            "started", "--worker", "w-1", "--issue", "GameRight#1018",
            "--desk", "GameRight desk", "--line", "Building the runtime source",
            "--label", "Runtime source build", "--parent", "w-parent",
            "--started-at", "110", "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        code, out = self.emit(
            "finished", "--worker", "w-1", "--issue", "GameRight#1018",
            "--desk", "GameRight desk", "--line", "Runtime source landed",
            "--proof", "PR #1", "--started-at", "110", "--finished-at", "200",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)

        lines = self.emissions.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        first = json.loads(lines[0])
        self.assertEqual(first["act"], "started")
        self.assertEqual(first["worker"]["worker_id"], "w-1")
        self.assertEqual(first["worker"]["parent"], "w-parent")

        events = adapter.poll(now=210.0)
        self.assertEqual([e.type for e in events], ["worker.started", "worker.finished"])
        self.assertEqual(events[0].line, "Building the runtime source")
        self.assertEqual(events[0].label, "Runtime source build")
        self.assertEqual(events[0].refs["parent"], "w-parent")
        self.assertEqual(events[1].refs["proof_ref"], "PR #1")

    def test_a_stated_phase_rides_the_emission_end_to_end(self):
        # The #1079 specimen: a phase stated at the wrapper
        # stands in the contract record the wrapper writes,
        # and the adapter's intake derives a lifecycle event
        # carrying it — the worker's own signal, end to end.
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        code, out = self.emit(
            "started", "--worker", "w-3", "--issue", "GameRight#1079",
            "--desk", "GameRight desk", "--line", "Signalling the GUIP phase",
            "--phase", "gather", "--started-at", "110",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        code, out = self.emit(
            "finished", "--worker", "w-3", "--issue", "GameRight#1079",
            "--desk", "GameRight desk", "--line", "The phase step landed",
            "--phase", "prove", "--proof", "PR #2",
            "--started-at", "110", "--finished-at", "200",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)

        first = json.loads(self.emissions.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(first["worker"]["phase"], "gather")

        events = adapter.poll(now=210.0)
        self.assertEqual([e.type for e in events], ["worker.started", "worker.finished"])
        self.assertEqual(events[0].phase, "gather")
        self.assertEqual(events[1].phase, "prove")

    def test_a_stated_door_rides_the_emission_end_to_end(self):
        # The #1157 specimen: a door stated at the wrapper by
        # the dispatching desk stands in the contract record
        # the wrapper writes, and the adapter's intake derives
        # a lifecycle event carrying it — on both acts.
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        code, out = self.emit(
            "started", "--worker", "w-4", "--issue", "GameRight#1157",
            "--desk", "GameRight desk", "--line", "Supplying the door field",
            "--door", "the rename chain", "--started-at", "110",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        code, out = self.emit(
            "finished", "--worker", "w-4", "--issue", "GameRight#1157",
            "--desk", "GameRight desk", "--line", "The door supply landed",
            "--door", "the rename chain", "--proof", "PR #3",
            "--started-at", "110", "--finished-at", "200",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)

        first = json.loads(self.emissions.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(first["worker"]["door"], "the rename chain")

        events = adapter.poll(now=210.0)
        self.assertEqual([e.type for e in events], ["worker.started", "worker.finished"])
        self.assertEqual(events[0].door, "the rename chain")
        self.assertEqual(events[1].door, "the rename chain")

    def test_emit_refuses_a_door_outside_the_grammar_and_writes_nothing(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--door", "d" * 121, "--file", str(self.emissions))
        self.assertNotEqual(code, 0)
        self.assertIn("120 characters", out)
        self.assertFalse(self.emissions.exists())

    def test_emit_refuses_a_phase_the_loop_does_not_denominate(self):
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


if __name__ == "__main__":
    unittest.main()
