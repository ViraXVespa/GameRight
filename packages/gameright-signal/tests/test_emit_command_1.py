from __future__ import annotations
from emitcommandkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.runtimeadapter import RuntimeAdapter  # noqa: E402
from emitcommandkit import FIXTURE_ROUTES, _run, _standing_in
from test_emit_command_2 import EmitCommand_part2


class EmitCommandTests(unittest.TestCase, EmitCommand_part2):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.logs = self.tmp_path / "logs"
        self.emissions = self.tmp_path / "emissions.jsonl"

    def tearDown(self):
        self._tmpdir.cleanup()

    def emit(self, *args: str) -> tuple[int, str]:
        return _run(["signal", "emit", *args], self.logs)

    def fixture_tree(self) -> Path:
        """A tree carrying the fixture map, standing in the
        test's scratch ground beside the emissions file."""
        tree = self.tmp_path / "tree"
        (tree / "design").mkdir(parents=True)
        (tree / "design" / "routes.yaml").write_text(FIXTURE_ROUTES, encoding="utf-8")
        return tree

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

    def test_a_stated_readonly_rides_the_emission_end_to_end(self):
        # The #1453 specimen, in the #1079 specimen's form: the
        # standing stated at the wrapper stands in the contract
        # record, and the adapter's intake derives a started
        # event carrying it in refs — where the pool-staffing
        # comparison reads the class. A finished act states
        # nothing: the class stands from the start.
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        code, out = self.emit(
            "started", "--worker", "w-ro", "--issue", "GameRight#1453",
            "--desk", "GameRight desk", "--line", "Reading the staffing form",
            "--readonly", "--started-at", "110",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)
        code, out = self.emit(
            "finished", "--worker", "w-ro", "--issue", "GameRight#1453",
            "--desk", "GameRight desk", "--line", "The reading stands filed",
            "--proof", "GR #1453", "--started-at", "110", "--finished-at", "200",
            "--file", str(self.emissions))
        self.assertEqual(code, 0, out)

        lines = self.emissions.read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(lines[0])["worker"]["readonly"], True)
        self.assertEqual(json.loads(lines[1])["worker"]["readonly"], False)

        events = adapter.poll(now=210.0)
        self.assertEqual([e.type for e in events], ["worker.started", "worker.finished"])
        self.assertEqual(events[0].refs["readonly"], True)

    def test_a_stated_door_resolves_against_the_standing_map(self):
        # The #1229 specimen (the #1157 specimen re-derived):
        # a door stated at the wrapper resolves against the
        # carried map of the tree the wrapper stands in — the
        # record carries the resolved door, the adapter's
        # intake derives lifecycle events carrying it, and
        # the journal the events land in carries it too, on
        # both acts. The finished act states the door.job
        # address; the field carries the door it resolves to.
        tree = self.fixture_tree()
        adapter = RuntimeAdapter(emissions_path=str(self.emissions))
        adapter.poll(now=100.0)  # baseline: the file does not stand yet
        with _standing_in(tree):
            code, out = self.emit(
                "started", "--worker", "w-4", "--issue", "GameRight#1229",
                "--desk", "GameRight desk", "--line", "Resolving the door field",
                "--door", "signal", "--started-at", "110",
                "--file", str(self.emissions))
            self.assertEqual(code, 0, out)
            self.assertIn("resolved against", out)
            code, out = self.emit(
                "finished", "--worker", "w-4", "--issue", "GameRight#1229",
                "--desk", "GameRight desk", "--line", "The resolved door landed",
                "--door", "signal.journal", "--proof", "PR #3",
                "--started-at", "110", "--finished-at", "200",
                "--file", str(self.emissions))
            self.assertEqual(code, 0, out)

        first = json.loads(self.emissions.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(first["worker"]["door"], "signal")

        events = adapter.poll(now=210.0)
        self.assertEqual([e.type for e in events], ["worker.started", "worker.finished"])
        self.assertEqual(events[0].door, "signal")
        self.assertEqual(events[1].door, "signal")

        journal = SqliteJournal(self.tmp_path / "journal.db")
        for event in events:
            journal.append(event)
        stored = [event for _seq, event in journal.read().events]
        self.assertEqual([e.door for e in stored], ["signal", "signal"])
