from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    boot_budgets,
    boot_max,
    conflicts_with,
    fetch_ban,
    read_routes,
    routes_jobs,
)
from ..trackedfiles import repo_files
from .indexfails import _INDEX_EXEMPT_BUCKETS, _index_ref, _index_ref_column, _index_tables, _resolve_index_ref


def _facade_table_refs(root: Path, folder: str, facade_rel: str) -> set[str]:
    """Flat siblings under ``folder/`` named in a facade door's
    markdown tables (e.g. ``| Job | Open |`` or ``| Page | ... |``)."""
    facade_path = root / facade_rel
    if not facade_path.is_file():
        return set()
    text = facade_path.read_text(encoding="utf-8-sig", errors="replace")
    found: set[str] = set()
    prefix = f"{folder}/"
    for _headers, rows in _index_tables(text):
        for row in rows:
            for cell in row:
                ref = _index_ref(cell)
                if ref is None or ref.endswith("/"):
                    continue
                resolved = _resolve_index_ref(root, folder, ref)
                if resolved is None and not ref.startswith(prefix) and (root / folder / ref).is_file():
                    resolved = f"{folder}/{ref}"
                if resolved and resolved.startswith(prefix):
                    found.add(resolved)
    return found


def _index_agreement(
    root: Path, folder: str
) -> tuple[list[str], list[str], int, bool]:
    """One folder's index vs its files: (lines, fails, rows, present).

    Every governing row's Doc cell must resolve to a real file, and
    every doc the folder carries must carry a row — directly in the
    index, inside an indexed folder, or as a flat sibling linked
    from an indexed facade door's job/page table. A doc rowed
    twice in one table fails as a duplicate — one table claiming a
    doc twice leaves its Covers/Status ambiguous, the code-map's
    duplicate discipline — while the same doc named by two
    different tables (a foundation table and the topic lookup) is
    the prescribed shape, not a conflict. A folder with no index
    degrades to a plain line, not a failure: the surfaces are
    à la carte, so an unadopted index is a fact to state, never a
    violation, and never a vacuous PASS over an empty universe."""
    index_rel = f"{folder}/README.md"
    folder_path = root / folder
    if not folder_path.is_dir():
        return [], [], 0, False
    index_path = folder_path / "README.md"
    if not index_path.exists():
        return (
            [
                f"index {index_rel}: not present — the {folder} index "
                "is not adopted here, so its agreement is not checked"
            ],
            [],
            0,
            False,
        )
    if not index_path.is_file():
        return (
            [],
            [f"index {index_rel} is a directory, not a file: no index rows were read"],
            0,
            False,
        )
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    covered: set[str] = set()
    covered_dirs: list[str] = []
    fails: list[str] = []
    row_count = 0
    for headers, rows in _index_tables(text):
        column = _index_ref_column(headers)
        if column is None:
            continue
        seen: dict[str, int] = {}
        for row in rows:
            if column >= len(row):
                continue
            ref = _index_ref(row[column])
            if ref is None:
                continue
            row_count += 1
            resolved = _resolve_index_ref(root, folder, ref)
            seen[resolved or ref] = seen.get(resolved or ref, 0) + 1
            if resolved is None:
                fails.append(
                    f"index row in {index_rel} names a doc that is "
                    f"not in the tree: {ref}"
                )
            elif ref.endswith("/"):
                covered_dirs.append(resolved)
            else:
                covered.add(resolved)
        for target, count in sorted(seen.items()):
            if count > 1:
                fails.append(
                    f"index row in {index_rel} names {target} {count} "
                    "times in one table: one row per doc"
                )
    for facade_rel in sorted(list(covered)):
        if facade_rel.startswith(f"{folder}/") and facade_rel.endswith(".md"):
            covered.update(_facade_table_refs(root, folder, facade_rel))
    exempt = tuple(f"{folder}/{bucket}/" for bucket in _INDEX_EXEMPT_BUCKETS)
    carried = repo_files(root)
    docs: list[str] = []
    for path in sorted(folder_path.rglob("*.md")):
        rel = _rel(root, path)
        if path.name == "README.md":
            # An index itself — this folder's, or a subfolder's own
            # front door — is the naming system, not a doc it names.
            continue
        if rel.startswith(exempt):
            continue
        if carried is not None and rel not in carried:
            # Standing in the checkout but not carried by it: a
            # render (the code map renders into design/) — derived
            # content, owed no row as a hand doc (GR #3037).
            continue
        docs.append(rel)
    for rel in docs:
        if rel in covered or any(
            rel == folder_row or rel.startswith(folder_row + "/")
            for folder_row in covered_dirs
        ):
            continue
        fails.append(f"doc carries no row in {index_rel}: {rel}")
    return [f"index {index_rel}: {row_count} rows, {len(docs)} docs"], fails, row_count, True
