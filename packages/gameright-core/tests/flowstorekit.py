import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.flowcheck import (
    language_ref,
    parse_declaration,
    parse_experiment,
    read_flow,
)




NOW = datetime(2026, 12, 14, 9, 0, 0, tzinfo=timezone.utc)


SKILLS_DIR = (
    Path(__file__).resolve().parents[1]
    / "src" / "gameright" / "core" / "data" / "skills"
)


STEP_LANGUAGES = (
    "flow-gather-assembly",
    "flow-gather-agent",
    "flow-understand",
    "flow-implement",
    "flow-prove",
)


VARIANT_LANGUAGES = ("flow-gather-agent-terse", "flow-understand-terse")


AGENT_LANGUAGES = (
    "flow-gather-agent",
    "flow-gather-agent-terse",
    "flow-understand",
    "flow-understand-terse",
    "flow-implement",
)


HARNESS_LANGUAGES = ("flow-gather-assembly", "flow-prove")


# The shipped pipeline, declared against the bundled store:
# no tree-side language files stand anywhere in these tests'
# fixture trees unless a test writes one on purpose.
SHIPPED = """\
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


GATHER_AGENT = SHIPPED.replace(
    "  gather:\n    kind: harness\n    impl: assembly\n"
    "    language: flow-gather-assembly\n",
    "  gather:\n    kind: agent\n    language: flow-gather-agent\n"
    "    needs: [task]\n    produces: [packet]\n",
)


def write_tree(root: Path, declaration: str | None) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8")
    return root


def read(root: Path, experiment=None):
    return read_flow(root / "design" / "flow.yaml", root, NOW, experiment)
