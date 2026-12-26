import io
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli
from gameright.core.registry import load_registry






COMMAND_IDS = {c.id for c in load_registry().commands()}


DOC_AVAILABLE = {"doc roadmap", "doc task"} <= COMMAND_IDS


CORE_FILES = [
    "AGENTS.md",
    "README.md",
    "ROADMAP.md",
    "roadmap-badge.json",
    "documentation/design/README.md",
    "documentation/design/overview.md",
    "documentation/design/constraints.md",
    "documentation/design/routes.yaml",
    "documentation/design/prove_rules.yaml",
    "documentation/design/first-topic.md",
    "documentation/design/code-map.md",
    "documentation/design/tunables.md",
    "documentation/design/refs/README.md",
    "documentation/state/benchmarks/README.md",
    "documentation/design/roadmap.yaml",
    "documentation/design/tasks/README.md",
    "documentation/design/tasks/start-here.md",
    "documentation/protocol/README.md",
    "documentation/protocol/agent-protocol.md",
    "documentation/protocol/work-cycle.md",
    "documentation/protocol/handoff.md",
    "documentation/protocol/prove.md",
    "documentation/protocol/tools.md",
    "documentation/protocol/doc-library.md",
    "documentation/protocol/release.md",
    "changelog/README.md",
    "SETUP_NOTES.md",
    ".github/workflows/gameright.yml",
]


def run_cli(argv: list[str]) -> tuple[int, list[str]]:
    stream = io.StringIO()
    with tempfile.TemporaryDirectory() as logs:
        code = cli.main(argv, stream=stream, log_root=Path(logs))
    return code, stream.getvalue().splitlines()


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }
