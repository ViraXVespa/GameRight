"""The runnable Gather step (issue #552, S3): target
derivation (the task-keyed adaptation — declared areas and
routes the task names, the task-text fallback named as
such, the cap), the assembly arm (determinism over the
same tree and task, the composed packet, a missing or
failing builder recorded as a failed step, never a
fabricated packet), the agent arm's contract (the awaiting
assignment with the language text in the record; a stub
session depositing a packet seals the step; a stub
depositing nothing, an empty packet, or raising records a
failed step), continuations (an awaiting run completed by
its id; a terminal step not re-run; a task mismatch
refused), the recorded skip (a disabled gather in the run
record, with its why), the refusals (no gather step, a
gather form with no core arm, a defective declaration, a
bad run id — nothing written), arm selection by experiment
descriptor (the flip both ways, the stretch arm refused by
name, arms on another step refused, a variant riding the
flipped language, a step's own language kept), and the
surfaces (the handler, a CLI dispatch, the MCP write
classification).

Fixture trees are temporary directories carrying a written
declaration and declared sources; the packet builder is a
deterministic stub except where a test names the real one.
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
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, definitions, flowcheck, flowrun, mcp
from gameright.core.contract import Reporter
from gameright.core.flowcheck import parse_experiment, parse_experiment_arms, read_flow
from gameright.core.flowrun import assemble_packet, derive_targets, execute_gather
from gameright.core.registry import Context, Registry, load_registry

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

GATHER_COMMAND = ASSEMBLY.replace(
    "  gather:\n    kind: harness\n    impl: assembly\n"
    "    language: flow-gather-assembly\n",
    "  gather:\n    kind: command\n"
    "    run: make packet\n"
    "    produces: [packet]\n",
)

NO_GATHER = """\
steps:
  implement:
    kind: agent
    language: flow-implement
    needs: [task]
    produces: [diff]
"""

CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| receipts gate — the hourly receipts completeness gate | `src/receipts.py` |
| status packet — the coordinator packet assembly | `src/packet.py` |
| flow runner — the runnable steps | `src/flowrun.py` |
"""

ROUTES = """\
status:
  doors: [packet, receipts]
prove:
  doors: [cases]
"""


def write_tree(
    root: Path,
    declaration: str | None,
    codemap: str | None = CODEMAP,
    routes: str | None = ROUTES,
) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8")
    if codemap is not None:
        (design / "code-map.md").write_text(codemap, encoding="utf-8")
    if routes is not None:
        (design / "routes.yaml").write_text(routes, encoding="utf-8")
    return root


class FakePacket:
    def __init__(self, lines, missing=()):
        self.lines = lines
        self.missing = list(missing)
        self.found = []


def fake_builder(root, target, registry):
    return FakePacket(
        [f"# Context packet: {target}", f"body for {target}"],
        missing=["README.md"],
    )


def run_gather(root: Path, declaration: str, **kwargs):
    kwargs.setdefault("moment", NOW)
    kwargs.setdefault("run_id", "run1")
    kwargs.setdefault("packet_builder", fake_builder)
    return execute_gather(
        root, root / "design" / "flow.yaml", task=TASK, **kwargs
    )


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "design" / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def gather_entry(root: Path, run_id: str = "run1") -> dict:
    return record_of(root, run_id)["steps"][0]


class DeriveTargetsTests(unittest.TestCase):
    def derive(self, task: str, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), None, **kwargs)
            return derive_targets(root, task)

    def test_an_area_named_in_the_task_is_the_target(self):
        targets = self.derive(TASK)
        self.assertEqual(targets, [("receipts gate", "code-map area")])

    def test_an_area_matched_by_its_words_not_its_phrase(self):
        # The task names the area's words out of order: the
        # declared name is the target, where a keyword gather
        # over the task text would chase scattered words.
        targets = self.derive("the gate for receipts lost its watermark")
        self.assertEqual(targets, [("receipts gate", "code-map area")])

    def test_a_route_named_in_the_task_is_a_target(self):
        targets = self.derive("route the prove cases door properly")
        self.assertIn(("prove", "route"), targets)

    def test_no_declared_name_matched_falls_back_to_the_task(self):
        targets = self.derive("polish the onboarding copy")
        self.assertEqual(
            targets, [("polish the onboarding copy", "the task text itself")]
        )

    def test_targets_are_capped_in_declaration_order(self):
        codemap = "# Code map\n\n| System | Files |\n| --- | --- |\n" + "".join(
            f"| {word} — the {word} system | `src/{word}.py` |\n"
            for word in ("alpha", "beta", "gamma", "delta", "epsilon", "zeta")
        )
        targets = self.derive(
            "alpha beta gamma delta epsilon zeta", codemap=codemap, routes=None
        )
        self.assertEqual(len(targets), flowrun.MAX_TARGETS)
        self.assertEqual(targets[0][0], "alpha")
        self.assertEqual(targets[-1][0], "epsilon")


class AssemblePacketTests(unittest.TestCase):
    def assemble(self, task: str = TASK, builder=fake_builder):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), None)
            return assemble_packet(root, task, None, builder)

    def test_deterministic_over_the_same_tree_and_task(self):
        first, _t, _m, problem = self.assemble()
        second, _t, _m, _p = self.assemble()
        self.assertEqual(problem, "")
        self.assertEqual(first, second)

    def test_the_packet_names_its_targets_and_missing_sources(self):
        text, targets, missing, problem = self.assemble()
        self.assertEqual(problem, "")
        self.assertEqual(targets, [("receipts gate", "code-map area")])
        self.assertIn("targets: receipts gate (code-map area)", text)
        self.assertIn("sources missing: README.md", text)
        self.assertIn("# Context packet: receipts gate", text)

    def test_a_failing_builder_is_a_problem_naming_the_target(self):
        def broken(root, target, registry):
            raise RuntimeError("kaput")

        _text, _t, _m, problem = self.assemble(builder=broken)
        self.assertIn("receipts gate", problem)
        self.assertIn("kaput", problem)

    def test_a_missing_builder_is_a_problem_naming_the_toolset(self):
        with mock.patch.object(flowrun, "_look_builder", return_value=None):
            _text, _t, _m, problem = self.assemble(builder=None)
        self.assertIn("gameright-look", problem)


class AssemblyRunTests(unittest.TestCase):
    def test_the_run_writes_the_packet_and_the_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _record = run_gather(root, ASSEMBLY)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "done")
            self.assertEqual(fields["arm"], "assembly")
            packet_path = root / "design" / "flow-runs" / "run1" / "packet.md"
            data = packet_path.read_bytes()
            self.assertEqual(fields["sha256"], hashlib.sha256(data).hexdigest())
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(entry["arm"], "assembly")
            self.assertEqual(entry["targets"], ["receipts gate"])
            self.assertEqual(
                entry["artefacts"]["packet"]["sha256"],
                hashlib.sha256(data).hexdigest(),
            )

    def test_two_runs_over_one_tree_assemble_identical_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            first_status, _l, first_fields, _r = run_gather(root, ASSEMBLY)
            second_status, _l, second_fields, _r = run_gather(
                root, ASSEMBLY, run_id="run2"
            )
            self.assertEqual(first_status, "PASS")
            self.assertEqual(second_status, "PASS")
            self.assertEqual(first_fields["sha256"], second_fields["sha256"])

    def test_a_missing_builder_records_a_failed_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            with mock.patch.object(flowrun, "_look_builder", return_value=None):
                status, lines, fields, _r = run_gather(
                    root, ASSEMBLY, packet_builder=None
                )
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["state"], "failed")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("gameright-look", entry["detail"])
            self.assertFalse(
                (root / "design" / "flow-runs" / "run1" / "packet.md").exists()
            )


class AgentRunTests(unittest.TestCase):
    def test_prepare_records_the_assignment_and_awaits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = run_gather(root, AGENT)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "awaiting")
            self.assertEqual(entry["arm"], "agent")
            assignment = entry["assignment"]
            self.assertEqual(assignment["language"], "flow-gather-agent")
            self.assertIn("Gather — agent", assignment["language_text"])
            self.assertEqual(
                assignment["artefact"], "design/flow-runs/run1/packet.md"
            )
            self.assertFalse(
                (root / "design" / "flow-runs" / "run1" / "packet.md").exists()
            )

    def test_a_stub_session_depositing_a_packet_seals_the_step(self):
        def session(assignment):
            assignment["artefact_path"].write_text(
                "# Gather packet\n\nThe gathered context.\n", encoding="utf-8"
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "done")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(
                entry["artefacts"]["packet"]["sha256"], fields["sha256"]
            )

    def test_a_stub_session_depositing_nothing_records_a_failed_step(self):
        def session(assignment):
            return None

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "FAIL", lines)
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("produced no packet artefact", entry["detail"])

    def test_an_empty_packet_records_a_failed_step(self):
        def session(assignment):
            assignment["artefact_path"].write_text("", encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _lines, _fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "FAIL")
            self.assertIn("is empty", gather_entry(root)["detail"])

    def test_a_raising_session_records_a_failed_step_with_its_words(self):
        def session(assignment):
            raise RuntimeError("the session lost its context")

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _lines, _fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "FAIL")
            self.assertIn(
                "the session lost its context", gather_entry(root)["detail"]
            )

    def test_an_awaiting_run_is_completed_by_its_id(self):
        def session(assignment):
            assignment["artefact_path"].write_text(
                "# Gather packet\n", encoding="utf-8"
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _l, _f, _r = run_gather(root, AGENT)
            self.assertEqual(status, "INFO")
            status, lines, fields, _r = run_gather(
                root, AGENT, agent_executor=session
            )
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(gather_entry(root)["state"], "done")

    def test_a_terminal_step_is_not_rerun_under_the_same_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, _l, _f, _r = run_gather(root, ASSEMBLY)
            self.assertEqual(status, "PASS")
            status, lines, fields, _r = run_gather(root, ASSEMBLY)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "already-recorded")

    def test_a_task_mismatch_on_continuation_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _l, _f, _r = run_gather(root, AGENT)
            self.assertEqual(status, "INFO")
            status, lines, fields, _r = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task="a different task entirely",
                run_id="run1",
                moment=NOW,
            )
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "task-mismatch")


class SkipAndRefusalTests(unittest.TestCase):
    def test_a_disabled_gather_is_a_recorded_skip_with_its_why(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), GATHER_OFF)
            status, lines, fields, _r = run_gather(root, GATHER_OFF)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "skipped")
            entry = gather_entry(root)
            self.assertEqual(entry["state"], "skipped")
            self.assertIn("no-gather control arm", entry["detail"])
            self.assertFalse(
                (root / "design" / "flow-runs" / "run1" / "packet.md").exists()
            )

    def test_a_gather_with_no_core_arm_is_refused_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), GATHER_COMMAND)
            status, lines, fields, record = run_gather(root, GATHER_COMMAND)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-g-arm")
            self.assertIsNone(record)
            self.assertFalse((root / "design" / "flow-runs").exists())

    def test_no_gather_step_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), NO_GATHER)
            status, lines, fields, _r = run_gather(root, NO_GATHER)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-gather-step")

    def test_a_defective_declaration_runs_nothing(self):
        broken = ASSEMBLY.replace("kind: harness", "kind: wizard")
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), broken)
            status, lines, fields, _r = run_gather(root, broken)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "defective-declaration")
            self.assertFalse((root / "design" / "flow-runs").exists())

    def test_a_bad_run_id_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, lines, fields, _r = run_gather(
                root, ASSEMBLY, run_id="../escape"
            )
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "bad-run-id")


class ArmSelectionTests(unittest.TestCase):
    def read(self, root: Path, experiment):
        return read_flow(root / "design" / "flow.yaml", root, NOW, experiment)

    def test_an_arms_only_descriptor_parses(self):
        overrides, problems = parse_experiment("arms:\n  gather: agent\n")
        self.assertEqual(problems, [])
        self.assertEqual(overrides, {})
        arms, arm_problems = parse_experiment_arms("arms:\n  gather: agent\n")
        self.assertEqual(arm_problems, [])
        self.assertEqual(arms, {"gather": "agent"})

    def test_the_descriptor_flips_the_declaration_to_the_agent_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, detail = self.read(root, ("exp.yaml", {}, {"gather": "agent"}))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["arms"], 1)
            gather = detail["steps"][0]
            self.assertEqual(gather["kind"], "agent")
            self.assertEqual(gather["language"], "flow-gather-agent")
            status, lines, fields, _r = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task=TASK,
                run_id="run1",
                moment=NOW,
                experiment=("exp.yaml", {}, {"gather": "agent"}),
            )
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["arm"], "agent")

    def test_the_descriptor_flips_the_declaration_to_the_assembly_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, lines, fields, _r = execute_gather(
                root,
                root / "design" / "flow.yaml",
                task=TASK,
                run_id="run1",
                moment=NOW,
                experiment=("exp.yaml", {}, {"gather": "assembly"}),
                packet_builder=fake_builder,
            )
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["arm"], "assembly")
            self.assertEqual(gather_entry(root)["kind"], "harness")

    def test_the_stretch_arm_is_refused_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, _detail = self.read(root, ("exp.yaml", {}, {"gather": "pick"}))
            self.assertEqual(found.status, "FAIL", found.lines)
            joined = "\n".join(found.lines)
            self.assertIn("stretch item", joined)
            self.assertIn("pick", joined)

    def test_arms_on_another_step_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, _detail = self.read(
                root, ("exp.yaml", {}, {"understand": "agent"})
            )
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertIn("arms belong to the gather step", "\n".join(found.lines))

    def test_an_unknown_arm_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, _detail = self.read(root, ("exp.yaml", {}, {"gather": "magic"}))
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertIn("not a G arm", "\n".join(found.lines))

    def test_a_variant_rides_the_flipped_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            found, detail = self.read(
                root,
                ("exp.yaml", {"gather": "terse"}, {"gather": "agent"}),
            )
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(
                flowcheck.language_ref(detail["steps"][0]),
                "flow-gather-agent-terse",
            )

    def test_a_steps_own_language_stands_under_a_flip(self):
        custom = AGENT.replace(
            "language: flow-gather-agent", "language: flow/triage"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), custom)
            language = root / "design" / "flow" / "triage.md"
            language.parent.mkdir(parents=True, exist_ok=True)
            language.write_text("# Triage gather\n", encoding="utf-8")
            found, detail = self.read(
                root, ("exp.yaml", {}, {"gather": "assembly"})
            )
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertTrue(
                any("the step's own language" in line for line in found.lines),
                found.lines,
            )
            self.assertEqual(detail["steps"][0]["language"], "flow/triage")
            self.assertEqual(detail["steps"][0]["kind"], "harness")


class HandlerTests(unittest.TestCase):
    def run_handler(self, root: Path, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root),
            config="",
            experiment="",
            task=TASK,
            task_file="",
            run="run1",
            packet="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        ctx = Context(registry.get("flow", "gather"), args, out, registry)
        status, fields = flowrun.flow_gather(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_prepares_an_agent_gather(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, fields, out = self.run_handler(root)
            self.assertEqual(status, "INFO", out)
            self.assertEqual(fields["state"], "awaiting")
            self.assertIn("awaiting", out)

    def test_the_handler_completes_an_agent_gather_by_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, _fields, _out = self.run_handler(root)
            self.assertEqual(status, "INFO")
            packet_file = Path(tmp) / "session-packet.md"
            packet_file.write_text("# Gather packet\n", encoding="utf-8")
            status, fields, out = self.run_handler(
                root, task="", packet=str(packet_file)
            )
            self.assertEqual(status, "PASS", out)
            self.assertEqual(fields["state"], "done")

    def test_the_handler_refuses_a_missing_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), AGENT)
            status, fields, out = self.run_handler(
                root, packet=str(Path(tmp) / "no-such-packet.md")
            )
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(gather_entry(root)["state"], "failed")

    def test_the_handler_refuses_without_a_task(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            status, fields, out = self.run_handler(root, task="", run="")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-task")

    def test_the_handler_refuses_with_no_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            status, fields, out = self.run_handler(root)
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-declaration")

    def test_flow_gather_is_a_write_for_mcp(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("flow", "gather")
        self.assertTrue(mcp.command_writes(command, {}))

    def test_the_command_dispatches_through_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp) / "tree", AGENT)
            stream = io.StringIO()
            code = cli.main(
                [
                    "flow", "gather",
                    "--root", str(root),
                    "--task", TASK,
                    "--run", "run1",
                ],
                stream=stream,
                log_root=Path(tmp) / "logs",
            )
            output = stream.getvalue()
            self.assertEqual(code, 0, output)
            self.assertIn("awaiting", output)
            self.assertIn("RESULT", output)


if __name__ == "__main__":
    unittest.main()
