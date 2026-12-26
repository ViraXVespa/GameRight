import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src")
)

from gameright.core.flowprove import execute_prove
from gameright.core.flowrun import count_corrections, execute_gather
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


# Attempt 1's diff: the combat change the failing case
# judges, plus a notes file no case selects.
DIFF_FAIL = (
    "diff --git a/src/combat/guard.gd b/src/combat/guard.gd\n"
    "--- a/src/combat/guard.gd\n"
    "+++ b/src/combat/guard.gd\n"
    "@@ -1 +1 @@\n"
    "-extends Node\n"
    "+extends Node  # patrol timer fixed\n"
    "diff --git a/src/notes.txt b/src/notes.txt\n"
    "--- a/src/notes.txt\n"
    "+++ b/src/notes.txt\n"
    "@@ -1 +1 @@\n"
    "-draft\n"
    "+draft v2\n"
)


# The corrected diff: the combat change is dropped, the
# boot change is added, the notes change is kept — its
# selection reaches only the passing boot case.
DIFF_FIXED = (
    "diff --git a/src/boot/main.gd b/src/boot/main.gd\n"
    "--- a/src/boot/main.gd\n"
    "+++ b/src/boot/main.gd\n"
    "@@ -1 +1 @@\n"
    "-extends Node\n"
    "+extends Node  # boot order corrected\n"
    "diff --git a/src/notes.txt b/src/notes.txt\n"
    "--- a/src/notes.txt\n"
    "+++ b/src/notes.txt\n"
    "@@ -1 +1 @@\n"
    "-draft\n"
    "+draft v2\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def make_tree(cases: str | None = CASES) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "design/flow.yaml", DECLARATION)
    write(root, "design/code-map.md", CODE_MAP)
    if cases is not None:
        write(root, "design/prove_cases.yaml", cases)
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    for rel, text in SCRIPTS.items():
        write(root, rel, text)
    return root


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


def deposit_nothing(assignment):
    return None


def run_chain(root: Path, run_id: str = "run1", diff: str = DIFF_FAIL) -> None:
    """Gather → understand → implement attempt 1, leaving
    the run's diff standing sealed."""
    declaration = root / "design" / "flow.yaml"
    status, _l, _f, _r = execute_gather(
        root, declaration, task=TASK, run_id=run_id, moment=NOW,
        packet_builder=fake_builder,
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, declaration, step_name="understand", task=TASK,
        run_id=run_id, moment=NOW, agent_executor=deposit(APPROACH),
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, declaration, step_name="implement", task=TASK,
        run_id=run_id, moment=NOW, agent_executor=deposit(diff),
    )
    assert status == "PASS", status


def run_prove(root: Path, run_id: str = "run1"):
    return execute_prove(
        root, root / "design" / "flow.yaml", task=TASK,
        run_id=run_id, moment=NOW, judge=FAKE_JUDGE,
    )


def run_implement(root: Path, run_id: str = "run1", executor=None):
    return execute_step(
        root, root / "design" / "flow.yaml", step_name="implement",
        task=TASK, run_id=run_id, moment=NOW, agent_executor=executor,
    )


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entries_of(root: Path, step_name: str, run_id: str = "run1") -> list:
    return [
        item for item in record_of(root, run_id)["steps"]
        if item["step"] == step_name
    ]


def failed_run(root: Path) -> None:
    """A run standing at prove attempt 1 = FAIL."""
    run_chain(root)
    status, _l, fields, _r = run_prove(root)
    assert status == "FAIL" and fields["outcome"] == "FAIL", fields
