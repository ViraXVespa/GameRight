import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.flowcheck import parse_declaration, read_flow




NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)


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
"""


LANGUAGES = (
    "flow/gather-assembly",
    "flow/understand",
    "flow/implement",
    "flow/triage",
    "flow/understand-terse",
)


def write_tree(root: Path, declaration: str | None, languages=LANGUAGES) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    for ref in languages:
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


BUNDLED = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
{gather}  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
{understand}  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
    needs: [diff]
    produces: [verdicts]
"""
