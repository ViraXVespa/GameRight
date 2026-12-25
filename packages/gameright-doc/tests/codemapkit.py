"""Doc code-map tests: the format core, the four builders, CLI dispatch."""

import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))







MAP = """# Live code map

Status: index

| System | Live files |
|--------|------------|
| Alpha | `scripts/alpha.gd` + `alpha_hud.gd`, `scripts/alpha_util.gd`; folder `scripts/alpha/` |
| Beta | `scripts/beta.gd`, `scripts/beta/` (`scripts/beta/beta_run.gd`) |
| Gamma | No live files. |
"""


EMPTY_MAP = """# Live code map

| System | Live files |
|--------|------------|
"""


SCRIPTS = (
    "scripts/alpha.gd",
    "scripts/alpha_hud.gd",
    "scripts/alpha_util.gd",
    "scripts/alpha/deep.gd",
    "scripts/beta.gd",
    "scripts/beta/beta_run.gd",
)


def make_tree(root: Path, map_text: str = MAP, scripts=SCRIPTS) -> Path:
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design" / "code-map.md").write_text(map_text, encoding="utf-8")
    for rel in scripts:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("extends Node\n", encoding="utf-8")
    return root


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def map_text(self) -> str:
        return (self.root / "design" / "code-map.md").read_text(encoding="utf-8")


CM_MAP = """# Codemap

## Row format

| Column | Meaning |
|---|---|
| ID | Stable identifier, `CM-<area>-<name>`, lowercase with hyphens. |
| Area | The design area the row belongs to. |
| Design doc | The doc in `design/` that owns this piece of the design. |
| Code | Where the code lives. The only column that may name code locations. |
| Status | `planned`, `active`, or `retired`. |

## Seed rows

| ID | Area | Design doc | Code | Status |
|---|---|---|---|---|
| CM-systems | systems | design/systems/ (per-system docs) | — | planned |
| CM-systems-progression | systems | design/systems/progression.md | game/services/progression.gd (the progression service); game/progression/xp_curve.gd (the pure curve math) | active |
| CM-overview | overview | design/overview.md | — | planned |
"""


def make_cm_tree(root: Path, cm_text: str = CM_MAP) -> Path:
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design" / "codemap.md").write_text(cm_text, encoding="utf-8")
    return root


SRC_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Core | `src/main.gd`, `src/player.gd` |
| Data | `tools/data/defs.gd` |
"""


SRC_SCRIPTS = ("src/main.gd", "src/player.gd", "tools/data/defs.gd")


def make_src_tree(root: Path, routes_text: str | None = "code_roots: [src, tools/data]\n") -> Path:
    make_tree(root, map_text=SRC_MAP, scripts=SRC_SCRIPTS)
    if routes_text is not None:
        (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
    return root


PY_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Catalog | `src/catalog/bricks.py`, `src/catalog/scenarios.py` |
| Comfy | `src/comfy/client.py` |
"""


PY_FILES = (
    "src/catalog/bricks.py",
    "src/catalog/scenarios.py",
    "src/comfy/client.py",
)


def make_python_tree(root: Path, map_text: str = PY_MAP, files=PY_FILES) -> Path:
    make_tree(root, map_text=map_text, scripts=())
    (root / "design" / "routes.yaml").write_text(
        "code_roots: [src]\n", encoding="utf-8")
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("def main():\n    pass\n", encoding="utf-8")
    return root


PKG_MAP = """# Live code map

| System | Live files |
|--------|------------|
| PkgA | `src/pkg_a/__init__.py`, `src/pkg_a/cli.py`, `src/pkg_a/core.py` |
| PkgB | `src/pkg_b/__init__.py`, `src/pkg_b/cli.py`, `src/pkg_b/core.py` |
| PkgC | `src/pkg_c/__init__.py` |
"""


PKG_FILES = (
    "src/pkg_a/__init__.py",
    "src/pkg_a/cli.py",
    "src/pkg_a/core.py",
    "src/pkg_b/__init__.py",
    "src/pkg_b/cli.py",
    "src/pkg_b/core.py",
    "src/pkg_c/__init__.py",
)


# The issue #147 proof, rebuilt small: the same tree with exactly
# two listings dropped — one package's cli.py, one package's
# __init__.py — each sharing its basename with listings that stay.
PKG_MAP_DROPPED_B = PKG_MAP.replace(
    "| PkgB | `src/pkg_b/__init__.py`, `src/pkg_b/cli.py`, `src/pkg_b/core.py` |",
    "| PkgB | `src/pkg_b/__init__.py`, `src/pkg_b/core.py` |",
)


PKG_MAP_DROPPED = PKG_MAP_DROPPED_B.replace(
    "| PkgC | `src/pkg_c/__init__.py` |",
    "| PkgC | No live files. |",
)


def make_package_tree(root: Path, map_text: str = PKG_MAP, files=PKG_FILES) -> Path:
    make_tree(root, map_text=map_text, scripts=())
    (root / "design" / "routes.yaml").write_text(
        "code_roots: [src]\n", encoding="utf-8")
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("def main():\n    pass\n", encoding="utf-8")
    return root


SWEEP_PY_MAP = """# Live code map

| System | Live files |
|--------|------------|
| Pkg | `src/pkg/__init__.py` |
| Facade | `src/facade.py` |
| Plain | `src/plain.py` |
| Mixed | `scripts/hub.gd`, `src/toolkit/__init__.py` |
"""


SWEEP_PY_FILES = (
    "src/pkg/__init__.py",
    "src/pkg/core.py",
    "src/pkg/util.py",
    "src/pkg/sub/__init__.py",
    "src/pkg/sub/inner.py",
    "src/pkg/notpkg/module.py",
    "src/facade.py",
    "src/facade/__init__.py",
    "src/facade/other.py",
    "src/facade/thing.py",
    "src/plain.py",
    "scripts/hub.gd",
    "scripts/hub/hub_helper.gd",
    "src/toolkit/__init__.py",
    "src/toolkit/engine.py",
)


def make_sweep_py_tree(root: Path) -> Path:
    (root / "design").mkdir(parents=True, exist_ok=True)
    (root / "design" / "code-map.md").write_text(SWEEP_PY_MAP, encoding="utf-8")
    for rel in SWEEP_PY_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# module\n", encoding="utf-8")
    return root
