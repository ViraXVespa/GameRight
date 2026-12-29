from __future__ import annotations
from pathlib import Path
from ..affecteddoors import (
    _door_doc_addresses,
    check_addresses,
    declared_path_addresses,
    door_universe,
    doors_of,
    package_doors,
    path_addresses,
    suite_keying,
)
from ..affectedmap import _import_graph, _match, _walk, module_name, test_module
from .discover import Declaration, Selection
from .declaration import _module_to_test_file, _reachability, all_test_files
from .readers import removed_surface_tests


def select_affected(
    root: Path, decl: Declaration, files: list[str], *, pr: bool = False
) -> Selection:
    changed = sorted(files)
    all_tests = all_test_files(root, decl)
    all_set = set(all_tests)
    reverse = _import_graph(root)
    touched, reached_files = _reachability(root, decl, reverse, changed, all_set)
    for f in changed:
        if any(_match(f, t) or f == t for t in decl.full_triggers):
            return Selection(
                {t: f"full trigger: {f}" for t in all_tests},
                True,
                f"full trigger: {f}",
                changed,
                touched,
            )
    selected: dict[str, str] = dict(touched)
    # The removal leg (issue #2123): a changed path that
    # does not stand in the tree is a removal (or a rename
    # away — the old name is the same shape from here). A
    # deletion's blast radius is its readers, and the
    # readers stand on paths the change never touches, so
    # the derivations above cannot see them: the consumer
    # graph (readers.py) derives the tests that reach the
    # removed surface, each with its chain, and they join
    # the selection before the no-tests skip below — a
    # removed surface's class is no answer to its readers.
    # A removed path no standing file consumes derives
    # nothing and falls through to its standing treatment.
    removed = [f for f in changed if not (root / f).exists()]
    answered_removed: set[str] = set()
    if removed:
        derived, answered_removed = removed_surface_tests(root, decl, removed)
        for t, chain in derived.items():
            selected.setdefault(t, chain)
    # The door keying (issue #1563) answers where the import
    # graph is silent: a changed file no test reaches keys to
    # its doors, and the suites keyed to those doors stand as
    # its verdict. A file no door keys either keeps the safe
    # default below — the keying narrows what the map can
    # judge, never what it cannot.
    keying, unkeyed = suite_keying(root, decl.test_roots, decl.suites)
    by_package = package_doors(root)
    doc_addresses = _door_doc_addresses(root)
    # The declared keying stands beside the graph (issues
    # #2092, #2189): two of the declaration's own statements
    # answer a changed file whether or not the graph reached
    # it, because each is a statement about the change class,
    # not a fallback for silence.
    # - The reader keying (#2092): a file a `readers:` entry
    #   names is answered by its named readers whole — a
    #   data file's readers are the verdict the graph cannot
    #   derive and a door cannot name — so the file does not
    #   also widen through its home suite below.
    # - The declared `paths:` keying (#2189): a file a
    #   `paths:` entry keys selects those doors' suites
    #   beside whatever the graph selected — the composed
    #   registry's defining surfaces are reached by their
    #   own package's tests and judged whole by suites no
    #   import edge reaches, so the graph speaking for the
    #   owning suite must not silence the declaration. The
    #   standing joins stay behind the graph, in the keying
    #   leg below, exactly as before.
    reader_answered: set[str] = set()
    for f in changed:
        if f in all_set:
            continue
        for pattern, names in decl.readers.items():
            if _match(f, pattern) or f == pattern:
                reader_answered.add(f)
                for name in names:
                    rel_test = _module_to_test_file(root, decl, name)
                    if rel_test is not None:
                        selected.setdefault(
                            rel_test,
                            f"{f} is read by {name} (reader keying, "
                            "issue #2092); the declaration names its "
                            "readers, and they stand as its verdict",
                        )
        if f not in reached_files and f not in answered_removed:
            # The graph is silent on this file, so the
            # standing keying leg below answers it whole —
            # its path_addresses read carries the declared
            # entries with the standing joins.
            continue
        if any(_match(f, p) for p in decl.no_tests):
            continue
        declared = declared_path_addresses(decl.paths, f)
        if declared:
            doors = doors_of(declared)
            for troot, suite_addresses in keying.items():
                if not set(doors_of(suite_addresses)) & set(doors):
                    continue
                for t in all_tests:
                    if t.startswith(troot + "/"):
                        selected.setdefault(
                            t,
                            f"{f} keys to {', '.join(declared)} (declared "
                            "keying, issue #1563), standing beside the "
                            "import graph (issue #2189)",
                        )
    unmapped: list[str] = []
    for f in changed:
        if f in all_set or f in reached_files or f in answered_removed or f in reader_answered:
            continue
        if any(_match(f, p) for p in decl.no_tests):
            continue
        addresses = path_addresses(
            root,
            f,
            path_keys=decl.paths,
            keying=keying,
            by_package=by_package,
            doc_addresses=doc_addresses,
        )
        doors = doors_of(addresses)
        if not doors:
            # A path standing in a doorless suite — the root
            # suite the map declares a verdict on the whole
            # tree, or a suite no door governs — keys to that
            # suite itself (issue #2007): the suite's own
            # files are its own to judge, and the safe
            # default's corpus was the price of the map
            # having no door to name for them. The longest
            # root containing the path is its home, as the
            # run plan reads it.
            home = max(
                (t for t in unkeyed if f == t or f.startswith(t + "/")),
                key=len,
                default=None,
            )
            if home is None:
                unmapped.append(f)
                continue
            for t in all_tests:
                if t.startswith(home + "/"):
                    selected.setdefault(
                        t,
                        f"{f} stands in {home}, a suite no door keys; "
                        "its own suite stands as its verdict "
                        "(doorless keying, issue #2007)",
                    )
            continue
        for troot, suite_addresses in keying.items():
            if not set(doors_of(suite_addresses)) & set(doors):
                continue
            for t in all_tests:
                if t.startswith(troot + "/"):
                    selected.setdefault(
                        t,
                        f"{f} keys to {', '.join(addresses)} (door keying, "
                        "issue #1563); no test imports it, so its door's "
                        "suite stands as its verdict",
                    )
    if unmapped:
        return Selection(
            {t: f"unmapped change: {unmapped[0]} — safe default, the whole suite" for t in all_tests},
            True,
            f"unmapped change: {', '.join(unmapped)}",
            changed,
            touched,
        )
    if not selected and any(
        not any(_match(f, p) for p in decl.no_tests) for f in changed
    ):
        return Selection(
            {t: "code changed with no test of its own — safe default, the whole suite" for t in all_tests},
            True,
            "code changed with no test of its own",
            changed,
            touched,
        )
    if pr:
        test_set = set(all_tests)
        for name in decl.always_run:
            rel = name if name in test_set else _module_to_test_file(root, decl, name)
            if rel:
                selected.setdefault(rel, "always-run: its verdict depends on the tree as a whole")
        for troot in decl.always_suites:
            for t in all_tests:
                if t.startswith(troot + "/"):
                    selected.setdefault(
                        t,
                        "always-run suite: its verdict depends on the tree as a whole",
                    )
    return Selection(selected, False, "", changed, touched)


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
