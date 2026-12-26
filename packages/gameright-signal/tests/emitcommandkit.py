from __future__ import annotations
import io
import os
import sys
from contextlib import contextmanager
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402




@contextmanager
def _standing_in(root: Path):
    """Run the wrapped acts standing in ``root``: the wrapper
    resolves a stated door against the map of the tree it
    stands in, so a door specimen stands in its fixture tree."""
    previous = Path.cwd()
    os.chdir(root)
    try:
        yield
    finally:
        os.chdir(previous)


# A fixture tree's carried map: two doors — one dividing its
# work into jobs, one stating its work whole — in the routes
# file's own block style.
FIXTURE_ROUTES = """\
version: 1
doors:
  signal:
    file: design/signal.md
    jobs:
      journal: design/signal.md
      adapters: design/signal.md
  status:
    file: docs/status.md
    jobs: {}
"""


def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()
