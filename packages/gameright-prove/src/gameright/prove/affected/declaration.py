from __future__ import annotations
from pathlib import Path
from gameright.core.found import _subset_scan_problem, parse_routes
from ..affecteddoors import (
    _door_doc_addresses,
    check_addresses,
    door_universe,
    doors_of,
    package_doors,
    path_addresses,
    suite_keying,
)
from ..affectedmap import _import_graph, _match, _walk, module_name, test_module
from gameright.core.doclayout import tree_path
from .discover import AFFECTED_FILE, Declaration, _SKIP_DIRS, _as_list, _discover, _discover_test_roots


def load_declaration(root: Path) -> tuple[Declaration, str]:
    """(declaration, problem) for a tree.

    No declaration file is the derived-defaults case, not a
    problem. A file that stands but the subset scan cannot read
    is the problem the scan names."""
    path = tree_path(root, AFFECTED_FILE)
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
    suites = data.get("suites")
    if isinstance(suites, dict):
        decl.suites = {
            str(name): tuple(_as_list(addresses))
            for name, addresses in suites.items()
        }
    paths = data.get("paths")
    if isinstance(paths, dict):
        decl.paths = {
            str(pattern): tuple(_as_list(addresses))
            for pattern, addresses in paths.items()
        }
    readers = data.get("readers")
    if isinstance(readers, dict):
        decl.readers = {
            str(pattern): tuple(_as_list(names))
            for pattern, names in readers.items()
        }
    if decl.readers:
        # The reader keying is judged against the tree at
        # the read (issue #2092): a named reader that
        # resolves to no standing test file is a declaration
        # defect, refused in plain words — keying asserted
        # past the tree would select on a guess, the same
        # refusal a door address past the map draws.
        for pattern, names in decl.readers.items():
            for name in names:
                if _module_to_test_file(root, decl, name) is None:
                    return Declaration(), (
                        f"{AFFECTED_FILE} readers entry {pattern!r}: "
                        f"{name!r} names no standing test file in this tree."
                    )
    decl.always_suites = tuple(_as_list(data.get("always_suites")))
    if decl.suites or decl.paths:
        # The keying is judged against the routes map at the
        # read (issue #1563): an address naming a door the
        # map does not carry, or a job its door does not
        # carry, is a declaration defect, refused in plain
        # words like an unreadable declaration — keying
        # asserted past the map would select on a guess.
        universe, map_problem = door_universe(root)
        if map_problem:
            return Declaration(), (
                f"{AFFECTED_FILE} keys suites/paths by door, but the "
                f"routes map cannot be read to judge the keying: {map_problem}."
            )
        for where, mapping in (("suites", decl.suites), ("paths", decl.paths)):
            for key, addresses in mapping.items():
                problem = check_addresses(addresses, universe)
                if problem:
                    return Declaration(), (
                        f"{AFFECTED_FILE} {where} entry {key!r}: {problem}."
                    )
    return decl, ""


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


def _reached_for(
    root: Path, decl: Declaration, reverse: dict[str, set[str]], f: str
) -> dict[str, str]:
    """The tests reaching one changed file through the import
    graph: a Python file's own module reach, or — for a
    non-Python file — the reach of its nearest enclosing
    Python package (the tests that read it are the tests that
    import its package). Empty when the graph reaches no test
    from it at all."""
    if f.endswith(".py"):
        return _reaching_tests(root, decl, reverse, module_name(root, f))
    parts = list(Path(f).parts[:-1])
    for i in range(len(parts), 0, -1):
        pkg_dir = root.joinpath(*parts[:i])
        if (pkg_dir / "__init__.py").is_file():
            pkg = module_name(root, "/".join(parts[:i]) + "/__init__.py")
            return _reaching_tests(root, decl, reverse, pkg)
    return {}


def _reachability(
    root: Path,
    decl: Declaration,
    reverse: dict[str, set[str]],
    changed: list[str],
    all_set: set[str],
) -> tuple[dict[str, str], set[str]]:
    """(touched, reached files): the pure import-graph reach
    of the change set — every test a changed file reaches,
    with its derivation, and the files that reached at least
    one test (or are tests themselves). No fallbacks, no
    unions: the yardstick the precision figure reads
    (issue #1563), stated apart from what the run plan then
    selects."""
    touched: dict[str, str] = {}
    reached_files: set[str] = set()
    for f in changed:
        if f in all_set:
            touched.setdefault(f, "the changed file is itself a test")
            reached_files.add(f)
            continue
        if any(_match(f, p) for p in decl.no_tests):
            continue
        reached = _reached_for(root, decl, reverse, f)
        if reached:
            reached_files.add(f)
        for test, chain in reached.items():
            touched.setdefault(test, f"{f} changed; {chain}")
    return touched, reached_files


def _module_to_test_file(root: Path, decl: Declaration, name: str) -> str | None:
    for rel in all_test_files(root, decl):
        if test_module(rel) == name or rel == name:
            return rel
    return None
