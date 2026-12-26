import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, scenarioprofile, skills
from gameright.core.registry import GROUP_NAMES, load_registry






def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI
    job): the starter itself refuses without the doc
    toolset, so the end-to-end witness stands only there —
    the step-7 independence legs run each package's suite
    alone (the full-surface guard's stated convention)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def make_tree(files):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def notes(posture):
    return (
        "# Setup notes\n\n## Scenario\n\n"
        + scenarioprofile.render_block("shared", "2026-12-17", posture)
        + "\n"
    )


def run_cli(argv, cwd, log_root):
    stream = io.StringIO()
    old = os.getcwd()
    os.chdir(cwd)
    try:
        code = cli.main(argv, stream=stream, log_root=Path(log_root))
    finally:
        os.chdir(old)
    return code, stream.getvalue().splitlines()
