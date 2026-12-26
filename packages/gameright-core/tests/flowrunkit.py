import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.flowrun import assemble_packet, derive_targets, execute_gather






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
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def gather_entry(root: Path, run_id: str = "run1") -> dict:
    return record_of(root, run_id)["steps"][0]
