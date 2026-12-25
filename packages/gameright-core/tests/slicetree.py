"""The shared fixture tree for the slice suites (issue #1334):
a small git tree carrying the map (design/routes.yaml +
design/code-map.md), a door doc, a job doc that names files,
and two Python sources — the smallest tree the seed can judge
an address against."""
import subprocess
import tempfile
from pathlib import Path

ROUTES = """version: 1
doors:
  core:
    file: docs/core.md
    read_when: the core package
    systems: [gameright-core]
    jobs:
      changelog: docs/core.md
      slice: protocol/slice.md
"""

CODEMAP = """| System | Live files |
| --- | --- |
| gameright-core — the core system | `src/` |
"""

JOB_DOC = ("# Slice\n\nThe slice job doc names `src/alpha.py` (alpha_fn) "
           "and `docs/extra.md`, and `src/missing.py`.\n")


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@example.invalid",
         "-c", "user.name=t", *args],
        check=True, capture_output=True, text=True)


def make_tree() -> Path:
    root = Path(tempfile.mkdtemp(prefix="slice-tree-"))
    (root / "design").mkdir()
    (root / "docs").mkdir()
    (root / "protocol").mkdir()
    (root / "src").mkdir()
    (root / "design" / "routes.yaml").write_text(ROUTES, encoding="utf-8")
    (root / "design" / "code-map.md").write_text(CODEMAP, encoding="utf-8")
    (root / "docs" / "core.md").write_text(
        "# Core\n\nThe core door doc.\n\n## Rules\n\nBe careful.\n", encoding="utf-8")
    (root / "protocol" / "slice.md").write_text(JOB_DOC, encoding="utf-8")
    (root / "docs" / "extra.md").write_text("# Extra\n\nextra body\n", encoding="utf-8")
    (root / "src" / "alpha.py").write_text(
        "def alpha_fn():\n    return 1\n\n\ndef beta_fn():\n    return 2\n", encoding="utf-8")
    (root / "src" / "beta.py").write_text(
        "def gamma_fn():\n    return 3\n", encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "fixture")
    return root

def make_worktree() -> Path:
    """Create a linked slice worktree from make_tree() for plan/adjust/expand tests."""
    main = make_tree()
    wt = main.parent / f"{main.name}-wt"
    _git(main, "worktree", "add", "-q", "-b", "slice/test", str(wt), "HEAD")
    return wt
