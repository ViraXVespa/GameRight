import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step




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


UMBRELLA_BINDING_RUN = ASSEMBLY.replace(
    "    impl: prove-cases\n", "    impl: prove-umbrella\n"
)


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


RECORDED_APPROACH = (
    "The receipts gate holds its watermark across the batch.\n\n"
    "Approach, in order: (1) name the race in the gate's "
    "read; (2) move the watermark write in src/receipts.py "
    "to the batch's close. Scope: src/receipts.py only.\n"
)


RECORDED_DIFF = DIFF


EXPECTED_FILES = ["src/receipts.py"]
