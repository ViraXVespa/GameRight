import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.flowcheck import parse_declaration, read_flow




NOW = datetime(2026, 12, 15, 8, 0, 0, tzinfo=timezone.utc)


SHIPPED = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow/gather-assembly
  understand:
    kind: agent
    language: flow/understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow/implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow/prove
"""


PARK_PROVE_FAILED = """\
    failed:
      route: park
      question: The prove binding itself failed — is the prove setup sound?
      recommendation: Read the failure in the run record before rerunning.
      default: Start a new run once the setup is repaired.
      deadline: Before the next run is scheduled.
"""


PARK_UNPROVED = """\
    unproved:
      route: park
      question: Prove judged nothing — which case should have judged this change?
      recommendation: Name the missing case, then rerun prove.
      default: The run stands unproved and a new run is started.
      deadline: Before the change is called proved.
"""


TABLE = """\
stops:
  gather:
    failed: retry
  understand:
    failed: retry
  implement:
    failed: retry
  prove:
    fail:
      route: re-enter
      step: implement
""" + PARK_PROVE_FAILED + PARK_UNPROVED


LANGUAGES = (
    "flow/gather-assembly",
    "flow/understand",
    "flow/implement",
    "flow/prove",
)


def write_tree(root: Path, declaration: str | None) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    for ref in LANGUAGES:
        path = design / f"{ref}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {ref}\n\nStep language.\n", encoding="utf-8")
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8")
    return root


def read(root: Path):
    return read_flow(root / "design" / "flow.yaml", root, NOW)


def problems_of(text: str) -> list[str]:
    _steps, problems, _seeds = parse_declaration(text)
    return problems
