"""The runnable Understand and Implement steps (issue #552,
S4) and their per-step test rig (design §8): the
assignment/deposit discipline both steps run under (an
awaiting assignment carrying the language text and the
resolved inputs; a deposit validated against the contract
and sealed; a session depositing nothing, an empty
artefact, or raising records a failed step), input
resolution by the plan (a producer done consumes its
sealed artefact; a producer off gives the recorded
absence — and implement, with the approach a recorded
none, takes the task and the packet as its whole brief; a
producer awaiting, failed, or unrun refuses in plain
words; a sealed input the tree lost is a failed step), the
recorded skips, the refusals (no such step, a step form
with no runner, a defective declaration, a bad run id, a
damaged record, a task mismatch, a terminal step re-run, a
language changed under an awaiting assignment), the
record-schema pins, the Understand symptom/cause fixtures
(the assigned language carries the discipline — a
reproduction is not evidence of its cause; the symptom
reaches the session unaltered; both honest approach forms
— the instrumented cause named, the cause honestly open
with instrumentation as the first move — seal as done),
the Implement recorded-fixture replay (a recorded approach
and a recorded diff replay to the recorded digests, the
diff naming the files the approach put in scope), and the
surfaces (the handlers, a CLI dispatch, the MCP write
classification).

Fixture trees are temporary directories carrying a written
declaration; the gather runs through its own runner with a
stub packet builder except where a test names the agent
arm's deposit.
"""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli, definitions, flowrun, flowsteps, mcp
from gameright.core.contract import Reporter
from gameright.core.flowcheck import (
    parse_declaration, parse_experiment, parse_experiment_arms)
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from gameright.core.registry import Context, Registry

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)
TASK = "Fix the receipts gate watermark race"

ASSEMBLY = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
"""

AGENT = ASSEMBLY.replace(
    "  gather:\n    kind: harness\n    impl: assembly\n"
    "    language: flow-gather-assembly\n",
    "  gather:\n    kind: agent\n    language: flow-gather-agent\n"
    "    needs: [task]\n    produces: [packet]\n",
)

GATHER_OFF = ASSEMBLY.replace(
    "    language: flow-gather-assembly\n",
    "    language: flow-gather-assembly\n"
    "    enabled: false\n"
    "    why: the benchmark's no-gather control arm\n",
)

UNDERSTAND_OFF = ASSEMBLY.replace(
    "  understand:\n    kind: agent\n",
    "  understand:\n    enabled: false\n"
    "    why: the benchmark's no-understand control arm\n"
    "    kind: agent\n",
)

BOTH_OFF = GATHER_OFF.replace(
    "  understand:\n    kind: agent\n",
    "  understand:\n    enabled: false\n"
    "    why: the benchmark's no-understand control arm\n"
    "    kind: agent\n",
)

NO_UNDERSTAND = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  implement:
    kind: agent
    language: flow-implement
    needs: [task]
    produces: [diff]
"""

UNDERSTAND_COMMAND = ASSEMBLY.replace(
    "  understand:\n    kind: agent\n    language: flow-understand\n"
    "    needs: [packet, task]\n    produces: [approach]\n",
    "  understand:\n    kind: command\n    run: make approach\n"
    "    needs: [packet, task]\n    produces: [approach]\n",
)

DEFECTIVE = ASSEMBLY.replace(
    "    needs: [packet, task]\n    produces: [approach]\n",
    "    needs: [packet, task, verdicts]\n    produces: [approach]\n",
)

SEEDED_PACKET = """\
inputs: [packet]
steps:
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
"""

CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| receipts gate — the hourly receipts completeness gate | `src/receipts.py` |
"""

ROUTES = """\
status:
  doors: [packet, receipts]
"""


def write_tree(root: Path, declaration: str | None) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8", newline="\n")
    (design / "code-map.md").write_text(CODEMAP, encoding="utf-8", newline="\n")
    (design / "routes.yaml").write_text(ROUTES, encoding="utf-8", newline="\n")
    return root


class FakePacket:
    def __init__(self, lines, missing=()):
        self.lines = lines
        self.missing = list(missing)


def fake_builder(root, target, registry):
    return FakePacket([f"# Context packet: {target}", f"body for {target}"])


def failing_builder(root, target, registry):
    raise RuntimeError("the builder is down")


def run_gather(root: Path, **kwargs):
    kwargs.setdefault("moment", NOW)
    kwargs.setdefault("run_id", "run1")
    kwargs.setdefault("packet_builder", fake_builder)
    return execute_gather(
        root, root / "design" / "flow.yaml", task=TASK, **kwargs
    )


def run_step(root: Path, step_name: str, **kwargs):
    kwargs.setdefault("moment", NOW)
    kwargs.setdefault("run_id", "run1")
    return execute_step(
        root, root / "design" / "flow.yaml",
        step_name=step_name, task=TASK, **kwargs,
    )


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entry_of(root: Path, step_name: str, run_id: str = "run1") -> dict:
    for item in record_of(root, run_id)["steps"]:
        if item["step"] == step_name:
            return item
    raise AssertionError(f"no {step_name} entry in the record")


def deposit(text: str):
    """An executor stub depositing fixed text at the
    assignment's contracted path."""
    def run(assignment):
        assignment["artefact_path"].write_text(text, encoding="utf-8", newline="\n")
    return run


def deposit_nothing(assignment):
    return None


def deposit_empty(assignment):
    assignment["artefact_path"].write_text("", encoding="utf-8")


def deposit_raises(assignment):
    raise RuntimeError("the session died")


class Capture:
    """An executor stub recording its assignment and
    depositing fixed text."""

    def __init__(self, text: str):
        self.text = text
        self.assignment = None

    def __call__(self, assignment):
        self.assignment = assignment
        assignment["artefact_path"].write_text(self.text, encoding="utf-8", newline="\n")


APPROACH = (
    "The receipts gate holds its watermark across the batch.\n\n"
    "Approach: name the race in the gate's read, then order the "
    "watermark write after the batch closes.\n"
)

DIFF = (
    "diff --git a/src/receipts.py b/src/receipts.py\n"
    "--- a/src/receipts.py\n"
    "+++ b/src/receipts.py\n"
    "@@ -1 +1 @@\n"
    "-watermark written at batch open\n"
    "+watermark written at batch close\n"
)


class UnderstandRunnerTests(unittest.TestCase):
    def gathered(self, tmp: str, declaration: str = ASSEMBLY) -> Path:
        root = write_tree(Path(tmp), declaration)
        status, _lines, _fields, _record = run_gather(root)
        self.assertEqual(status, "PASS")
        return root

    def test_the_assignment_stands_awaiting_with_its_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "awaiting")
            self.assertEqual(entry["language"], "flow-understand")
            assignment = entry["assignment"]
            self.assertIn("not evidence of its cause",
                          assignment["language_text"])
            self.assertEqual(
                assignment["inputs"]["packet"]["state"], "stands")
            self.assertEqual(
                assignment["inputs"]["packet"]["path"],
                "flow-runs/run1/packet.md")
            self.assertEqual(
                assignment["artefact"], "flow-runs/run1/approach.md")

    def test_a_deposit_seals_the_step_with_its_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, fields, _record = run_step(
                root, "understand", agent_executor=deposit(APPROACH))
            self.assertEqual(status, "PASS")
            data = APPROACH.encode("utf-8")
            self.assertEqual(fields["sha256"],
                             hashlib.sha256(data).hexdigest())
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "done")
            self.assertEqual(
                entry["artefacts"]["approach"]["sha256"],
                hashlib.sha256(data).hexdigest())
            self.assertEqual(
                entry["inputs"]["packet"]["state"], "stands")

    def test_a_session_depositing_nothing_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit_nothing)
            self.assertEqual(status, "FAIL")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "failed")
            self.assertIn("produced no approach", entry["detail"])
            self.assertFalse(
                (root / "flow-runs" / "run1" / "approach.md").exists())

    def test_an_empty_deposit_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit_empty)
            self.assertEqual(status, "FAIL")
            self.assertEqual(entry_of(root, "understand")["state"],
                             "failed")

    def test_a_raising_session_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit_raises)
            self.assertEqual(status, "FAIL")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "failed")
            self.assertIn("the session died", entry["detail"])

    def test_an_awaiting_step_rerenders_its_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            run_step(root, "understand")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            self.assertTrue(
                any("stands awaiting" in line for line in lines), lines)

    def test_a_terminal_step_is_not_re_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            run_step(root, "understand", agent_executor=deposit(APPROACH))
            status, lines, fields, _record = run_step(
                root, "understand", agent_executor=deposit(APPROACH))
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "already-recorded")

    def test_a_task_mismatch_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, lines, fields, _record = execute_step(
                root, root / "design" / "flow.yaml",
                step_name="understand", task="A different task",
                run_id="run1", moment=NOW)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "task-mismatch")

    def test_a_variant_selected_by_experiment_assigns_its_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            descriptor = Path(tmp) / "experiment.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8")
            text = descriptor.read_text(encoding="utf-8")
            overrides, problems = parse_experiment(text)
            arms, arm_problems = parse_experiment_arms(text)
            self.assertEqual(problems + arm_problems, [])
            status, _lines, _fields, _record = run_step(
                root, "understand",
                experiment=(str(descriptor), overrides, arms))
            self.assertEqual(status, "INFO")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["language"], "flow-understand-terse")
            self.assertIn("Outcome first",
                          entry["assignment"]["language_text"])

    def test_a_language_changed_under_an_assignment_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            run_step(root, "understand")
            descriptor = Path(tmp) / "experiment.yaml"
            descriptor.write_text(
                "variants:\n  understand: terse\n", encoding="utf-8")
            text = descriptor.read_text(encoding="utf-8")
            overrides, _p = parse_experiment(text)
            arms, _ap = parse_experiment_arms(text)
            status, lines, fields, _record = run_step(
                root, "understand",
                experiment=(str(descriptor), overrides, arms),
                agent_executor=deposit(APPROACH))
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "language-changed")
            self.assertEqual(entry_of(root, "understand")["state"],
                             "awaiting")


UMBRELLA_BINDING_RUN = ASSEMBLY.replace(
    "    impl: prove-cases\n", "    impl: prove-umbrella\n"
)


class BindingAssignmentTests(unittest.TestCase):
    """Issue #1443: the language text a run's assignment
    rendering serves for the prove language is the text
    of the binding the run is declared under — a run
    whose prove step binds the interim umbrella serves
    the composed-verdict form, a run binding
    prove-cases serves the selection form, and the
    run's own declaration governs over the tree's
    standing one. The rendering under test is
    flowrun's, the one every assignment serve runs
    through."""

    def served_text(self, declaration: str) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            # The tree's standing declaration binds
            # prove-cases (ASSEMBLY, written by
            # write_tree); the run's steps are parsed
            # from the declaration handed in.
            root = write_tree(Path(tmp), ASSEMBLY)
            steps, problems, _seeds = parse_declaration(
                declaration)
            self.assertEqual(problems, [])
            step = next(
                s for s in steps if s["name"] == "prove")
            text, problem = flowrun._language_text(
                root, step, steps)
            self.assertEqual(problem, "")
            return text

    def test_cases_binding_serves_the_selection_form(self):
        text = self.served_text(ASSEMBLY)
        self.assertIn("Selection is the command's", text)
        self.assertIn("baseline capture over every live case", text)
        self.assertNotIn("prove umbrella", text)
        self.assertNotIn("gameright-setting", text)

    def test_a_run_under_its_own_declaration_serves_its_binding(self):
        text = self.served_text(UMBRELLA_BINDING_RUN)
        self.assertIn(
            "The command runs the prove umbrella "
            "over the working tree", text)
        self.assertIn(
            "composes its verdict with the landing check", text)
        self.assertNotIn("Selection is the command's", text)
        self.assertNotIn("gameright-setting", text)


class ToggleAssignmentTests(unittest.TestCase):
    """Issue #1442: an assignment's language text is the
    text of the combination the run is declared under —
    the understand assignment under gather off carries
    the seed-closing step as its standing procedure, the
    implement assignment under understand off carries
    the brief form, and a run under a declaration of its
    own is served under that declaration's toggles, not
    the tree's standing ones."""

    def gathered(self, tmp: str, declaration: str = ASSEMBLY) -> Path:
        root = write_tree(Path(tmp), declaration)
        status, _lines, _fields, _record = run_gather(root)
        self.assertEqual(status, "PASS")
        return root

    def test_gather_off_assignment_carries_the_seed_closing_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp, GATHER_OFF)
            status, lines, _fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertIn("close the seed", text)
            self.assertIn("There is no packet", text)
            self.assertNotIn("With gather off", text)
            self.assertNotIn("gameright-setting", text)

    def test_gather_on_assignment_carries_no_seed_closing_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, lines, _fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertNotIn("close the seed", text)

    def test_understand_off_assignment_carries_the_brief_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp, UNDERSTAND_OFF)
            status, lines, _fields, _record = run_step(root, "understand")
            self.assertEqual(status, "PASS", lines)
            status, lines, _fields, _record = run_step(root, "implement")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "implement")[
                "assignment"]["language_text"]
            self.assertIn(
                "the task and the packet are the whole brief", text)
            self.assertIn("the brief's declared scope", text)
            self.assertNotIn("the approach's declared scope", text)
            self.assertNotIn("gameright-setting", text)

    def test_a_run_under_its_own_declaration_serves_its_combination(self):
        with tempfile.TemporaryDirectory() as tmp:
            # The tree's standing declaration enables the
            # gather; the run's own declaration disables
            # it. The assignment is served under the
            # run's combination.
            root = write_tree(Path(tmp), ASSEMBLY)
            alt = root / "alt-flow.yaml"
            alt.write_text(GATHER_OFF, encoding="utf-8", newline="\n")
            status, _lines, _fields, _record = execute_gather(
                root, alt, task=TASK, moment=NOW, run_id="run1",
                packet_builder=fake_builder)
            self.assertEqual(status, "PASS")
            status, lines, _fields, _record = execute_step(
                root, alt, step_name="understand", task=TASK,
                moment=NOW, run_id="run1")
            self.assertEqual(status, "INFO", lines)
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertIn("close the seed", text)


class InputResolutionTests(unittest.TestCase):
    def test_understand_before_the_gather_refuses_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")
            self.assertFalse((root / "flow-runs").exists())

    def test_an_awaiting_gather_blocks_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _l, _f, _r = run_gather(root, packet_builder=None)
            self.assertEqual(status, "INFO")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")
            self.assertTrue(
                any("awaiting" in line for line in lines), lines)

    def test_a_failed_gather_blocks_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, _l, _f, _r = run_gather(
                root, packet_builder=failing_builder)
            self.assertEqual(status, "FAIL")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")
            self.assertTrue(
                any("failed" in line for line in lines), lines)

    def test_a_vanished_packet_records_a_failed_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            (root / "flow-runs" / "run1" / "packet.md").unlink()
            status, _lines, _fields, _record = run_step(
                root, "understand", agent_executor=deposit(APPROACH))
            self.assertEqual(status, "FAIL")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "failed")
            self.assertIn("does not stand in the tree", entry["detail"])

    def test_gather_off_gives_understand_the_recorded_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), GATHER_OFF)
            status, _l, _f, _r = run_gather(root)
            self.assertEqual(status, "PASS")
            capture = Capture(APPROACH)
            status, lines, _fields, _record = run_step(
                root, "understand", agent_executor=capture)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(
                capture.assignment["inputs"]["packet"]["state"], "none")
            self.assertIsNone(
                capture.assignment["inputs"]["packet"]["text"])
            entry = entry_of(root, "understand")
            self.assertEqual(
                entry["inputs"]["packet"]["note"], "none (gather off)")

    def test_understand_off_gives_implement_the_packet_as_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), UNDERSTAND_OFF)
            run_gather(root)
            status, _l, fields, _r = run_step(root, "understand")
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["state"], "skipped")
            capture = Capture(DIFF)
            status, lines, _fields, _record = run_step(
                root, "implement", agent_executor=capture)
            self.assertEqual(status, "PASS", lines)
            inputs = capture.assignment["inputs"]
            self.assertEqual(inputs["approach"]["state"], "none")
            self.assertEqual(inputs["packet"]["state"], "stands")
            self.assertIn("Context packet", inputs["packet"]["text"])

    def test_both_off_gives_implement_the_task_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), BOTH_OFF)
            run_gather(root)
            run_step(root, "understand")
            capture = Capture(DIFF)
            status, _lines, _fields, _record = run_step(
                root, "implement", agent_executor=capture)
            self.assertEqual(status, "PASS")
            inputs = capture.assignment["inputs"]
            self.assertEqual(inputs["approach"]["state"], "none")
            self.assertEqual(inputs["packet"]["state"], "none")

    def test_implement_before_understand_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            status, lines, fields, _record = run_step(root, "implement")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "input-not-standing")

    def test_a_seeded_packet_is_named_a_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SEEDED_PACKET)
            status, _lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "INFO", fields)
            entry = entry_of(root, "understand")
            self.assertEqual(
                entry["assignment"]["inputs"]["packet"]["state"], "seed")


class RefusalTests(unittest.TestCase):
    def test_no_understand_step_declared(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), NO_UNDERSTAND)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-understand-step")

    def test_a_command_form_understand_has_no_runner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), UNDERSTAND_COMMAND)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-runner-for-form")
            self.assertFalse((root / "flow-runs").exists())

    def test_a_defective_declaration_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), DEFECTIVE)
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["state"], "defective")
            self.assertFalse((root / "flow-runs").exists())

    def test_a_bad_run_id_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _record = run_step(
                root, "understand", run_id="../escape")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "bad-run-id")

    def test_a_damaged_record_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_dir = root / "flow-runs" / "run1"
            run_dir.mkdir(parents=True)
            (run_dir / "record.json").write_text(
                "not json", encoding="utf-8")
            status, lines, fields, _record = run_step(root, "understand")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "record-unreadable")


class RecordSchemaTests(unittest.TestCase):
    def test_the_record_accumulates_one_entry_per_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            run_step(root, "understand", agent_executor=deposit(APPROACH))
            run_step(root, "implement", agent_executor=deposit(DIFF))
            record = record_of(root)
            self.assertEqual(
                [item["step"] for item in record["steps"]],
                ["gather", "understand", "implement"])
            for key in ("run", "declaration", "tree", "task", "started"):
                self.assertIn(key, record)

    def test_a_step_entry_carries_the_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            run_step(root, "understand", agent_executor=deposit(APPROACH))
            entry = entry_of(root, "understand")
            for key in ("step", "owner", "kind", "arm", "language",
                        "state", "at", "detail", "artefacts"):
                self.assertIn(key, entry)
            self.assertEqual(entry["owner"], "harness")
            self.assertEqual(entry["kind"], "agent")
            self.assertEqual(entry["arm"], "agent")
            sealed = entry["artefacts"]["approach"]
            data = (root / sealed["path"]).read_bytes()
            self.assertEqual(sealed["sha256"],
                             hashlib.sha256(data).hexdigest())
            self.assertEqual(sealed["bytes"], len(data))

    def test_an_awaiting_entry_carries_the_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            run_step(root, "understand")
            entry = entry_of(root, "understand")
            assignment = entry["assignment"]
            for key in ("language", "language_text", "artefact", "inputs"):
                self.assertIn(key, assignment)
            # The record round-trips as JSON (it did — it was
            # read back), and the language text in it is the
            # bundled file's text as rendered under the
            # tree's recorded settings (issue #1439): this
            # tree records none, so the render is the stated
            # default's form — the governed step stands out,
            # no marker stands in.
            from gameright.core import skillsettings

            bundled = (
                Path(flowsteps.__file__).parent.parent / "data" / "skills"
                / "flow-understand.md"
            ).read_text(encoding="utf-8-sig")
            expected, _applied = skillsettings.render_text(
                bundled, {"understand_web_search": False})
            self.assertEqual(assignment["language_text"], expected)
            self.assertNotIn("gameright-setting",
                             assignment["language_text"])

    def test_the_assignment_renders_the_tree_recorded_setting(self):
        # Issue #1439: a tree recording the Understand
        # web-search setting on hands its session the
        # language with the search step standing in it.
        from gameright.core import scenarioprofile

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            block = scenarioprofile.render_block(
                None, "2026-12-19",
                scenarioprofile.Posture(
                    "github", False,
                    understand_web_search=True))
            (root / "SETUP_NOTES.md").write_text(
                "# Setup notes\n\n" + block + "\n",
                encoding="utf-8")
            run_gather(root)
            run_step(root, "understand")
            entry = entry_of(root, "understand")
            text = entry["assignment"]["language_text"]
            self.assertIn("run a web search for prior art", text)
            self.assertNotIn("gameright-setting", text)


SYMPTOM_PACKET = (
    "# Gather packet\n"
    "task: the run crashes when the operator presses save\n\n"
    "## Symptom (a reproduction, recorded by the operator)\n"
    "Open the run, press save: the process dies with a stack "
    "line in the receipts gate. It reproduces every time. No "
    "cause is named anywhere in this packet.\n"
)

APPROACH_CAUSE_NAMED = (
    "The receipts gate survives a save: no crash, the batch "
    "closes whole.\n\n"
    "Cause (instrumented): the gate reads the watermark "
    "before the batch frame exists — the instrumented read "
    "added at the gate's open shows the frame absent on "
    "every crashing run and present on every clean one.\n\n"
    "Approach: create the frame before the gate's first "
    "read; keep the instrumented read until the fix proves.\n"
)

APPROACH_CAUSE_OPEN = (
    "The receipts gate survives a save: no crash, the batch "
    "closes whole.\n\n"
    "Cause: not identified. The reproduction is not evidence "
    "of its cause, and no suspect is named here as one.\n\n"
    "First move — instrumentation: record the gate's inputs "
    "at the moment of the crash (the cheapest missing "
    "signal), shipping behaviour unchanged; the approach is "
    "revised when the evidence names the cause.\n"
)


class SymptomCauseFixtureTests(unittest.TestCase):
    """The §8 U fixtures: recorded sessions over a bare
    reproduction. The pins are the harness-side discipline:
    the language the assignment carries states the
    symptom/cause separation, the symptom reaches the
    session unaltered (the harness invents no cause on the
    way), and both honest approach forms complete the step
    and seal byte-exact."""

    def symptom_run(self, tmp: str) -> Path:
        root = write_tree(Path(tmp), AGENT)
        status, _l, _f, _r = run_gather(
            root, packet_builder=None,
            agent_executor=deposit(SYMPTOM_PACKET))
        self.assertEqual(status, "PASS")
        return root

    def test_the_assigned_language_carries_the_discipline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            run_step(root, "understand")
            text = entry_of(root, "understand")[
                "assignment"]["language_text"]
            self.assertIn("a reproduction is not evidence of its cause",
                          text)
            self.assertIn("instrumentation", text)

    def test_the_symptom_reaches_the_session_unaltered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            capture = Capture(APPROACH_CAUSE_NAMED)
            status, _l, _f, _r = run_step(
                root, "understand", agent_executor=capture)
            self.assertEqual(status, "PASS")
            self.assertEqual(
                capture.assignment["inputs"]["packet"]["text"],
                SYMPTOM_PACKET)

    def test_an_approach_naming_an_instrumented_cause_seals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            status, _l, fields, _r = run_step(
                root, "understand",
                agent_executor=deposit(APPROACH_CAUSE_NAMED))
            self.assertEqual(status, "PASS")
            self.assertEqual(
                fields["sha256"],
                hashlib.sha256(
                    APPROACH_CAUSE_NAMED.encode("utf-8")).hexdigest())

    def test_an_approach_reporting_the_cause_open_seals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.symptom_run(tmp)
            status, _l, fields, _r = run_step(
                root, "understand",
                agent_executor=deposit(APPROACH_CAUSE_OPEN))
            self.assertEqual(status, "PASS")
            entry = entry_of(root, "understand")
            self.assertEqual(entry["state"], "done")
            self.assertIn("instrumentation",
                          (root / "flow-runs" / "run1"
                           / "approach.md").read_text(encoding="utf-8"))


RECORDED_APPROACH = (
    "The receipts gate holds its watermark across the batch.\n\n"
    "Approach, in order: (1) name the race in the gate's "
    "read; (2) move the watermark write in src/receipts.py "
    "to the batch's close. Scope: src/receipts.py only.\n"
)

RECORDED_DIFF = DIFF
EXPECTED_FILES = ["src/receipts.py"]


class ImplementReplayTests(unittest.TestCase):
    """The §8 I fixtures: a recorded approach and a recorded
    diff, replayed through stub sessions — the record seals
    the recorded bytes, and the diff names the files the
    recorded approach put in scope."""

    def replay(self, tmp: str) -> tuple[Path, dict]:
        root = write_tree(Path(tmp), ASSEMBLY)
        run_gather(root)
        run_step(root, "understand",
                 agent_executor=deposit(RECORDED_APPROACH))
        status, _l, fields, _r = run_step(
            root, "implement", agent_executor=deposit(RECORDED_DIFF))
        self.assertEqual(status, "PASS")
        return root, fields

    def test_the_recorded_diff_seals_byte_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            _root, fields = self.replay(tmp)
            self.assertEqual(
                fields["sha256"],
                hashlib.sha256(
                    RECORDED_DIFF.encode("utf-8")).hexdigest())

    def test_the_diff_names_the_approach_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _fields = self.replay(tmp)
            text = (root / "flow-runs" / "run1"
                    / "diff.patch").read_text(encoding="utf-8")
            for name in EXPECTED_FILES:
                self.assertIn(f"diff --git a/{name} b/{name}", text)
                self.assertIn(name, RECORDED_APPROACH)

    def test_the_replay_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            _r1, first = self.replay(tmp)
        with tempfile.TemporaryDirectory() as tmp:
            _r2, second = self.replay(tmp)
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual(first["bytes"], second["bytes"])


class HandlerTests(unittest.TestCase):
    def run_handler(self, root: Path, step: str, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root), config="", experiment="", task=TASK,
            task_file="", run="run1", approach="", diff="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        handler = (flowsteps.flow_understand if step == "understand"
                   else flowsteps.flow_implement)
        ctx = Context(registry.get("flow", step), args, out, registry)
        status, fields = handler(ctx)
        return status, fields, "\n".join(out.buffered)

    def gathered(self, tmp: str) -> Path:
        root = write_tree(Path(tmp), ASSEMBLY)
        run_gather(root)
        return root

    def test_the_handler_prepares_an_understand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, fields, out = self.run_handler(root, "understand")
            self.assertEqual(status, "INFO", out)
            self.assertEqual(fields["state"], "awaiting")

    def test_the_handler_completes_the_chain_by_deposits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            self.run_handler(root, "understand")
            approach_file = Path(tmp) / "session-approach.md"
            approach_file.write_text(APPROACH, encoding="utf-8", newline="\n")
            status, fields, out = self.run_handler(
                root, "understand", task="",
                approach=str(approach_file))
            self.assertEqual(status, "PASS", out)
            self.run_handler(root, "implement")
            diff_file = Path(tmp) / "session-change.patch"
            diff_file.write_text(DIFF, encoding="utf-8", newline="\n")
            status, fields, out = self.run_handler(
                root, "implement", task="", diff=str(diff_file))
            self.assertEqual(status, "PASS", out)
            self.assertEqual(fields["state"], "done")

    def test_the_handler_refuses_a_missing_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.gathered(tmp)
            status, fields, out = self.run_handler(
                root, "understand",
                approach=str(Path(tmp) / "no-such-approach.md"))
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(entry_of(root, "understand")["state"],
                             "failed")

    def test_the_handler_refuses_without_a_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, fields, out = self.run_handler(
                root, "understand", task="", run="")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-task")

    def test_the_handler_refuses_with_no_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, out = self.run_handler(
                Path(tmp), "understand")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-declaration")

    def test_the_step_commands_are_writes_for_mcp(self):
        registry = Registry()
        definitions.register(registry)
        for name in ("understand", "implement"):
            command = registry.get("flow", name)
            self.assertTrue(mcp.command_writes(command, {}), name)

    def test_the_command_dispatches_through_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree", ASSEMBLY)
            run_gather(root)
            stream = io.StringIO()
            code = cli.main(
                ["flow", "understand",
                 "--root", str(root),
                 "--task", TASK,
                 "--run", "run1"],
                stream=stream,
                log_root=Path(tmp) / "logs",
            )
            output = stream.getvalue()
            self.assertEqual(code, 0, output)
            self.assertIn("awaiting", output)
            self.assertIn("RESULT", output)


if __name__ == "__main__":
    unittest.main()
