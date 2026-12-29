from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from ..affectedmap import _import_graph, _match, _walk, module_name, test_module


AFFECTED_FILE = "design/affected.yaml"


DEFAULT_FULL_TRIGGERS = (
    ".github/workflows/",
    "pyproject.toml",
    "setup.cfg",
    "design/affected.yaml",
)


DEFAULT_NO_TESTS = (
    "docs/",
    "*.md",
    "changelog/",
    ".gitignore",
    "LICENSE",
    "state/baseline-records/",
    "design/*-baseline.json",
    "generated/",
)


_SKIP_DIRS = {".git", "__pycache__", "build", "dist", "node_modules", ".venv"}


@dataclass
class Declaration:
    test_roots: list[str] = field(default_factory=list)
    full_triggers: tuple[str, ...] = DEFAULT_FULL_TRIGGERS
    always_run: tuple[str, ...] = ()
    no_tests: tuple[str, ...] = DEFAULT_NO_TESTS
    e2e: tuple[str, ...] = ()
    guards: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # The door keying (issue #1563): a test root's stated
    # door/job addresses, path patterns keyed to addresses,
    # and the suites the PR selection unions whole. Empty in
    # a tree that declares none — the derived keying (the
    # routes join through each suite's package) then stands
    # on its own, and a tree with no routes map keys nothing.
    suites: dict[str, tuple[str, ...]] = field(default_factory=dict)
    paths: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # The reader keying (issue #2092): a path or pattern
    # mapped to the test modules that read it — the verdict
    # for a data file the import graph cannot reach (it
    # encloses in no package, or in a package whose tests
    # are not its readers) and no door can name (a doorless
    # suite's data keys to the suite itself). Judged
    # against the tree at the read: a name resolving to no
    # standing test file refuses the declaration in plain
    # words, as an address past the routes map does.
    readers: dict[str, tuple[str, ...]] = field(default_factory=dict)
    always_suites: tuple[str, ...] = ()
    declared: bool = False
    # Nested trees discovery passed over (their tests are
    # their own, never this tree's selection); empty when the
    # roots were declared, since the declaration governs.
    nested_trees: list[str] = field(default_factory=list)


@dataclass
class Selection:
    selected: dict[str, str]  # test file (repo-relative) -> derivation
    full_suite: bool
    full_reason: str
    changed: list[str]
    # The pure import-graph reach of the change set (test
    # file -> derivation), computed before any fallback or
    # union: the yardstick the precision figure reads
    # (issue #1563) — what the change touches, stated apart
    # from what the run plan selects.
    touched: dict[str, str] = field(default_factory=dict)


def _as_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value:
        return [value]
    return []


def _is_nested_tree(root: Path, dirpath: Path) -> bool:
    """Whether ``dirpath`` roots a nested tree: a subtree
    carrying its own project marks (its own ``pyproject.toml``
    or its own ``design/`` directory) that is not the tree
    root itself and not one of this tree's packages (under
    ``packages/``). A nested tree's tests are its own — a
    benchmark subject's staged ``tree/`` is the standing
    case (issue #914)."""
    if dirpath == root:
        return False
    rel = dirpath.relative_to(root)
    if rel.parts and rel.parts[0] == "packages":
        return False
    return (dirpath / "pyproject.toml").is_file() or (dirpath / "design").is_dir()


def _discover(root: Path) -> tuple[list[str], list[str]]:
    """(test roots, nested trees) discovered on disk: the
    directories named ``tests`` (or the root ``tests`` shape)
    holding test_*.py files that belong to this tree, and the
    nested trees the walk passed over without claiming —
    both repo-relative, sorted."""
    out: list[str] = []
    nested: list[str] = []
    for dirpath, dirnames, filenames in _walk(root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS and not d.endswith(".egg-info")]
        if _is_nested_tree(root, dirpath):
            nested.append(dirpath.relative_to(root).as_posix())
            dirnames[:] = []
            continue
        if dirpath.name == "tests" and any(
            n.startswith("test_") and n.endswith(".py") for n in filenames
        ):
            out.append(dirpath.relative_to(root).as_posix())
    return sorted(out) or ["tests"], sorted(nested)


def _discover_test_roots(root: Path) -> list[str]:
    """Directories named ``tests`` (or the root ``tests`` shape)
    holding test_*.py files, repo-relative, sorted."""
    roots, _nested = _discover(root)
    return roots
