import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)


PY = sys.executable


SCRIPTS = {
    "ok.py": "import sys\nsys.exit(0)\n",
    "bad.py": (
        "import sys\n"
        "print('the changelog has no entry for this change')\n"
        "sys.exit(3)\n"
    ),
    "loud.py": (
        "import sys\n"
        "for i in range(25):\n"
        "    print(f'line {i}')\n"
        "sys.exit(1)\n"
    ),
    "slow.py": "import time\ntime.sleep(5)\n",
    "marker.py": (
        "import pathlib, sys\n"
        "pathlib.Path(sys.argv[1]).write_text('ran', encoding='utf-8')\n"
    ),
}


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_files(root, files)
    return tmp, root


def declaration(entries: list[tuple[str, str, str, int | None]]) -> str:
    lines = ["checks:"]
    for name, run, fix, timeout in entries:
        lines.append(f"  {name}:")
        lines.append(f"    run: {run}")
        lines.append(f"    fix: {fix}")
        if timeout is not None:
            lines.append(f"    timeout: {timeout}")
    return "\n".join(lines) + "\n"


def script_run(root: Path, script: str, extra: str = "") -> str:
    return f"{PY} {root / script}{extra}"


ROADMAP = """mode: pillars

pillars:
  P1: The harness

items:
  - id: alpha-build
    title: Alpha build
    pillar: P1
    issue: 41
    status: in-progress
    want: >-
      Build the alpha.
  - id: beta-build
    title: "Beta build: the second phase"
    pillar: P1
    issue: 42, 43
    status: planned
    want: >-
      Build the beta. It also cites #44
      and #45 in its second phase.
  - id: gamma-notes
    title: Gamma notes
    pillar: P1
    manual: >-
      certified by hand, not by an issue
    status: done
    want: >-
      Notes that carry #99 as a bare mention.
  - id: delta-build
    title: Delta build
    pillar: P1
    status: in-progress
    want: >-
      Build the delta. It also cites #46.
"""
