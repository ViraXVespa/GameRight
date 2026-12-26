import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.agentroutes import PRESETS
from gameright.core.flowreview import execute_review, pick_seat, read_verdict, route_distance
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from gameright.core.routedecl import Profile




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


CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| receipts gate — the hourly receipts completeness gate | `src/receipts.py` |
"""


ROUTES = """\
boot:
  routes:
    local:
    cloud:
    web:
  profiles:
    local-builder:
      route: local
    cloud-reviewer:
      route: cloud
    web-reviewer:
      route: web
"""


ROUTES_ENGINE_ONLY = """\
boot:
  routes:
    local:
  profiles:
    local-builder:
      route: local
    local-reviewer:
      route: local
"""


ROUTES_SAME_ONLY = """\
boot:
  routes:
    local:
  profiles:
    local-builder:
      route: local
"""


ROUTES_NO_PROFILES = """\
boot:
  routes:
    local:
"""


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


PATCH = (
    "diff --git a/src/receipts.py b/src/receipts.py\n"
    "--- a/src/receipts.py\n"
    "+++ b/src/receipts.py\n"
    "@@ -1 +1 @@\n"
    "-watermark written at batch close\n"
    "+watermark written when the batch receipt is filed\n"
)


APPROVE = "APPROVE — the diff does what the approach names.\n"


def profile(name, route):
    return Profile(name=name, route=route, vector=dict(PRESETS[route]))


def write_tree(root: Path, routes: str | None = ROUTES) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "flow.yaml").write_text(ASSEMBLY, encoding="utf-8", newline="\n")
    (design / "code-map.md").write_text(CODEMAP, encoding="utf-8", newline="\n")
    if routes is not None:
        (design / "routes.yaml").write_text(routes, encoding="utf-8", newline="\n")
    return root


class FakePacket:
    def __init__(self, lines, missing=()):
        self.lines = lines
        self.missing = list(missing)


def fake_builder(root, target, registry):
    return FakePacket([f"# Context packet: {target}", f"body for {target}"])


def deposit(text: str):
    def run(assignment):
        assignment["artefact_path"].write_text(text, encoding="utf-8", newline="\n")
    return run


def deposit_nothing(assignment):
    return None


def deposit_empty(assignment):
    assignment["artefact_path"].write_text("", encoding="utf-8")


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def review_of(root: Path, run_id: str = "run1") -> dict:
    reviews = record_of(root, run_id).get("reviews") or []
    if not reviews:
        raise AssertionError("no review stands in the record")
    return reviews[0]


def build_run(root: Path) -> Path:
    status, lines, _fields, _record = execute_gather(
        root, root / "design" / "flow.yaml", task=TASK,
        run_id="run1", moment=NOW, packet_builder=fake_builder,
    )
    assert status == "PASS", lines
    status, lines, _fields, _record = execute_step(
        root, root / "design" / "flow.yaml", step_name="understand",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(APPROACH),
    )
    assert status == "PASS", lines
    status, lines, _fields, _record = execute_step(
        root, root / "design" / "flow.yaml", step_name="implement",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(DIFF),
    )
    assert status == "PASS", lines
    return root


def built_tree(tmp: str, routes: str | None = ROUTES) -> Path:
    return build_run(write_tree(Path(tmp), routes))


def run_review(root: Path, **kwargs):
    kwargs.setdefault("task", None)
    kwargs.setdefault("run_id", "run1")
    kwargs.setdefault("builder_name", "local-builder")
    kwargs.setdefault("moment", NOW)
    return execute_review(root, **kwargs)
