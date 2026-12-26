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
