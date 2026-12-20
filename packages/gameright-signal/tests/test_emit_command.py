"""The shipped dispatch/finish wrapper (issue #1018):
``gameright signal emit`` appends one emission record, in the
runtime adapter's contract shape, to a deployment's emissions
file — and the adapter's intake derives the movement from what
the command wrote. The line discipline is the stated form's:
a line is required, refused over the limit, never trimmed.
Driven through the real CLI surface, as the group's other
commands are.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.runtimeadapter import RuntimeAdapter  # noqa: E402


@contextmanager
def _standing_in(root: Path):
    """Run the wrapped acts standing in ``root``: the wrapper
    resolves a stated door against the map of the tree it
    stands in, so a door specimen stands in its fixture tree."""
    previous = Path.cwd()
    os.chdir(root)
    try:
        yield
    finally:
        os.chdir(previous)


# A fixture tree's carried map: two doors — one dividing its
# work into jobs, one stating its work whole — in the routes
# file's own block style.
FIXTURE_ROUTES = """\
version: 1
doors:
  signal:
    file: docs/signal.md
    jobs:
      journal: docs/signal.md
      adapters: docs/signal.md
  status:
    file: docs/status.md
    jobs: {}
"""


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


if __name__ == "__main__":
    unittest.main()
