"""affected — affected-test selection for adopter CI (issue #844).

The coupled form of the placeholder every coupled tree
carries as ``tools/affected_tests.py`` (DepthDriver's is its
CI spine): one tree's answers hard-coded, copied and drifted
by every adopter. This command derives the answers from the
tree's own structure and declaration instead:

- **The declaration** is ``design/affected.yaml``, in the
  routes subset shape: ``test_roots``, ``full_triggers``
  (paths whose change selects the whole suite), ``always_run``
  (tree-wide tests, unioned into the PR selection),
  ``no_tests`` (words and generated surfaces), ``e2e``
  patterns, and ``guards`` (each guard's inputs). No
  declaration: test roots are discovered on disk and the
  standing defaults stand. A declaration that cannot be read
  is refused in plain words, never silently defaulted past.
- **The scope** is this tree's own tests. Discovery does not
  claim a ``tests`` directory that stands inside a nested
  tree — a subtree carrying its own project marks (its own
  ``pyproject.toml`` or its own ``design/`` directory) that
  is not one of this tree's packages (under ``packages/``)
  or the tree root itself. A staged copy of another project
  (a benchmark subject's ``tree/``) has its own suite, run
  in its own context by whoever staged it; run here as unit
  tests, its verdicts are not this tree's — one subject's
  test fails by design (issue #914). A tree that wants a
  different scope declares its ``test_roots``: the
  declaration governs, discovery is only its fallback. The
  selection names every nested tree it passed over, so the
  scope stands on the selection's face.
- **The derivation** is the tree's own import graph
  (``affectedmap``): a changed module selects the tests that
  reach it, each named with its derivation.
- **The safe default** is the placeholder's: a full trigger,
  an unmapped path, or a code change no test imports selects
  the whole suite. Words-only changes select nothing.
- **The CI surface** is generated, not copied: ``--emit-ci``
  (``affectedrun``) writes the workflow an adopter's CI runs.

Modes mirror the placeholder's: ``--pr`` unions always-run;
``--all`` the whole suite; ``--run`` runs the selection;
``--guard``/``--guards`` the guard gates; ``--e2e-needed``
the e2e gate; ``--files`` names the change set explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.found import _subset_scan_problem, parse_routes

from .affectedmap import _import_graph, _match, _walk, module_name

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


def _as_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value:
        return [value]
    return []


def load_declaration(root: Path) -> tuple[Declaration, str]:
    """(declaration, problem) for a tree.

    No declaration file is the derived-defaults case, not a
    problem. A file that stands but the subset scan cannot read
    is the problem the scan names."""
    path = root / AFFECTED_FILE
    if not path.is_file():
        roots, nested = _discover(root)
        return Declaration(test_roots=roots, nested_trees=nested), ""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return Declaration(), f"{AFFECTED_FILE} could not be read ({exc})."
    problem = _subset_scan_problem(text, "affected", lambda line: line[:80])
    if problem:
        return Declaration(), f"{AFFECTED_FILE} is not readable: {problem}."
    data = parse_routes(text)
    decl = Declaration(declared=True)
    decl.test_roots = _as_list(data.get("test_roots")) or _discover_test_roots(root)
    if "full_triggers" in data:
        decl.full_triggers = tuple(_as_list(data.get("full_triggers")))
    decl.always_run = tuple(_as_list(data.get("always_run")))
    if "no_tests" in data:
        decl.no_tests = tuple(_as_list(data.get("no_tests")))
    decl.e2e = tuple(_as_list(data.get("e2e")))
    guards = data.get("guards")
    if isinstance(guards, dict):
        decl.guards = {
            str(name): tuple(_as_list(patterns))
            for name, patterns in guards.items()
        }
    return decl, ""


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


def all_test_files(root: Path, decl: Declaration) -> list[str]:
    out: set[str] = set()
    for rel_root in decl.test_roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in _walk(base):
            dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
            for name in filenames:
                if name.startswith("test_") and name.endswith(".py"):
                    out.add((Path(dirpath) / name).relative_to(root).as_posix())
    return sorted(out)





def _reaching_tests(
    root: Path, decl: Declaration, reverse: dict[str, set[str]], start: str
) -> dict[str, str]:
    """Test files reaching module ``start`` through the import
    graph, each with its chain derivation (module <- module ...)."""
    tests = set(all_test_files(root, decl))
    test_modules = {module_name(root, t): t for t in tests}
    found: dict[str, str] = {}
    seen = {start}
    frontier = [(start, start)]
    while frontier:
        nxt: list[tuple[str, str]] = []
        for module, chain in frontier:
            for importer in sorted(reverse.get(module, ())):
                if importer in seen:
                    continue
                seen.add(importer)
                importer_chain = f"{importer} imports {chain}"
                if importer in test_modules:
                    found[test_modules[importer]] = importer_chain
                else:
                    nxt.append((importer, importer_chain))
        frontier = nxt
    return found


def select_affected(
    root: Path, decl: Declaration, files: list[str], *, pr: bool = False
) -> Selection:
    changed = sorted(files)
    all_tests = all_test_files(root, decl)
    for f in changed:
        if any(_match(f, t) or f == t for t in decl.full_triggers):
            return Selection(
                {t: f"full trigger: {f}" for t in all_tests},
                True,
                f"full trigger: {f}",
                changed,
            )
    reverse = _import_graph(root)
    selected: dict[str, str] = {}
    unmapped: list[str] = []
    for f in changed:
        if f in all_tests:
            selected[f] = "the changed file is itself a test"
            continue
        if any(_match(f, p) for p in decl.no_tests):
            continue
        if f.endswith(".py"):
            reached = _reaching_tests(root, decl, reverse, module_name(root, f))
            if reached:
                for test, chain in reached.items():
                    selected.setdefault(test, f"{f} changed; {chain}")
            else:
                unmapped.append(f)
            continue
        # A non-Python file: the tests of its nearest enclosing
        # Python package are the tests that read it; no package, no
        # mapping.
        parts = list(Path(f).parts[:-1])
        reached: dict[str, str] = {}
        for i in range(len(parts), 0, -1):
            pkg_dir = root.joinpath(*parts[:i])
            if (pkg_dir / "__init__.py").is_file():
                pkg = module_name(root, "/".join(parts[:i]) + "/__init__.py")
                reached = _reaching_tests(root, decl, reverse, pkg)
                break
        if reached:
            for test, chain in reached.items():
                selected.setdefault(test, f"{f} changed; {chain}")
        else:
            unmapped.append(f)
    if unmapped:
        return Selection(
            {t: f"unmapped change: {unmapped[0]} — safe default, the whole suite" for t in all_tests},
            True,
            f"unmapped change: {', '.join(unmapped)}",
            changed,
        )
    if not selected and any(
        not any(_match(f, p) for p in decl.no_tests) for f in changed
    ):
        return Selection(
            {t: "code changed with no test of its own — safe default, the whole suite" for t in all_tests},
            True,
            "code changed with no test of its own",
            changed,
        )
    if pr:
        test_set = set(all_tests)
        for name in decl.always_run:
            rel = name if name in test_set else _module_to_test_file(root, decl, name)
            if rel:
                selected.setdefault(rel, "always-run: its verdict depends on the tree as a whole")
    return Selection(selected, False, "", changed)


def _module_to_test_file(root: Path, decl: Declaration, name: str) -> str | None:
    for rel in all_test_files(root, decl):
        if test_module(rel) == name or rel == name:
            return rel
    return None


def guard_needed(decl: Declaration, guard: str, files: list[str]) -> bool:
    if any(
        _match(f, t) or f == t for f in files for t in decl.full_triggers
    ):
        return True
    return any(
        _match(f, p) for f in files for p in decl.guards.get(guard, ())
    )


def needed_guards(decl: Declaration, files: list[str]) -> list[str]:
    return sorted(g for g in decl.guards if guard_needed(decl, g, files))


def e2e_needed(decl: Declaration, files: list[str]) -> bool:
    return any(_match(f, p) for f in files for p in decl.e2e)


