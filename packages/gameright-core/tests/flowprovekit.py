import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src")
)

from gameright.core.flowprove import _diff_change_set, execute_prove
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from gameright.core.judge import Judge






NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)


TASK = "Fix the guard's patrol timing"


PY = sys.executable


FAKE_JUDGE = Judge("gameright-prove", "9.9.9-test", "installed", Path("/fake"))


DECLARATION = """\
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


UMBRELLA = DECLARATION.replace("impl: prove-cases", "impl: prove-umbrella")


IMPLEMENT_OFF = DECLARATION.replace(
    "  implement:\n    kind: agent\n",
    "  implement:\n    enabled: false\n"
    "    why: the baseline capture arm\n"
    "    kind: agent\n",
)


PROVE_OFF = DECLARATION.replace(
    "  prove:\n    kind: harness\n",
    "  prove:\n    enabled: false\n"
    "    why: the no-prove control arm\n"
    "    kind: harness\n",
)


NO_PROVE = DECLARATION.replace(
    "  prove:\n    kind: harness\n    impl: prove-cases\n"
    "    language: flow-prove\n",
    "",
)


PROVE_AGENT = DECLARATION.replace(
    "  prove:\n    kind: harness\n    impl: prove-cases\n"
    "    language: flow-prove\n",
    "  prove:\n    kind: agent\n    language: flow-prove\n"
    "    needs: [diff]\n    produces: [verdicts]\n",
)


CODE_MAP = """\
# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
"""


CASES = f"""\
cases:
  guard-holds:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  guard-broken:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/fail_result.py'
    judge: result
    classes: [drift]
  boot-clean:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""


CASES_PASSING = f"""\
cases:
  guard-holds:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot-clean:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""


SCRIPTS = {
    "tools/pass_result.py": "print('RESULT PASS')\n",
    "tools/fail_result.py": (
        "import sys\nprint('RESULT FAIL the patrol broke')\nsys.exit(1)\n"
    ),
    "tools/exit_ok.py": "print('booting clean')\n",
}


APPROACH = "The patrol's timing is the outcome; instrument, then fix.\n"


DIFF_COMBAT = (
    "diff --git a/src/combat/guard.gd b/src/combat/guard.gd\n"
    "--- a/src/combat/guard.gd\n"
    "+++ b/src/combat/guard.gd\n"
    "@@ -1 +1 @@\n"
    "-extends Node\n"
    "+extends Node  # patrol timer fixed\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def make_tree(
    declaration: str = DECLARATION, cases: str | None = CASES_PASSING
) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "design/flow.yaml", declaration)
    write(root, "design/code-map.md", CODE_MAP)
    if cases is not None:
        write(root, "design/prove_cases.yaml", cases)
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    for rel, text in SCRIPTS.items():
        write(root, rel, text)
    return root


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@t",
         "-c", "user.name=t", *argv],
        check=True, capture_output=True, text=True,
    )


class FakePacket:
    def __init__(self, lines, missing=()):
        self.lines = lines
        self.missing = list(missing)


def fake_builder(root, target, registry):
    return FakePacket([f"# Context packet: {target}", "body"])


def deposit(text: str):
    def run(assignment):
        assignment["artefact_path"].write_text(text, encoding="utf-8", newline="\n")
    return run


def run_chain(root: Path, diff: str = DIFF_COMBAT) -> None:
    """Gather (assembly, stub builder) → understand →
    implement, leaving the run's diff standing sealed."""
    status, _l, _f, _r = execute_gather(
        root, root / "design" / "flow.yaml", task=TASK,
        run_id="run1", moment=NOW, packet_builder=fake_builder,
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, root / "design" / "flow.yaml", step_name="understand",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(APPROACH),
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, root / "design" / "flow.yaml", step_name="implement",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(diff),
    )
    assert status == "PASS", status


def run_prove(root: Path, **kwargs):
    kwargs.setdefault("moment", NOW)
    kwargs.setdefault("run_id", "run1")
    kwargs.setdefault("judge", FAKE_JUDGE)
    return execute_prove(
        root, root / "design" / "flow.yaml", task=TASK, **kwargs
    )


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entry_of(root: Path, step_name: str, run_id: str = "run1") -> dict:
    for item in record_of(root, run_id)["steps"]:
        if item["step"] == step_name:
            return item
    raise AssertionError(f"no {step_name} entry in the record")


def verdicts_of(root: Path, run_id: str = "run1") -> str:
    path = root / "flow-runs" / run_id / "verdicts.md"
    return path.read_text(encoding="utf-8")


LANDING_PASSING = f"""\
checks:
  boot-clean:
    run: {PY} tools/exit_ok.py
    fix: The boot check must pass before this change lands.
"""


LANDING_MISSED = f"""\
checks:
  boot-clean:
    run: {PY} tools/exit_ok.py
    fix: The boot check must pass before this change lands.
  patrol-standing:
    run: {PY} tools/exit_fail.py
    fix: Restore the patrol before this change lands.
"""


LANDING_MALFORMED = f"""\
checks:
  boot-clean:
    run: {PY} tools/exit_ok.py
"""
