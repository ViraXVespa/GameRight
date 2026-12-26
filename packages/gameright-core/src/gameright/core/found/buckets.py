from __future__ import annotations
from pathlib import Path
from typing import NamedTuple
from .routesdata import _routes_data


# --------------------------------------------------------------------------
# routes buckets — conflicts_with / boot_max / fetch_ban / boot_budgets
# --------------------------------------------------------------------------


def _str_list_bucket(root: Path, key: str) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for one ``{name: [string, ...]}`` routes bucket.

    The three enforcement buckets of design/routes.yaml —
    ``conflicts_with``, ``boot_max`` and ``fetch_ban`` — share one
    shape: a mapping of name to list of strings. A tree declares a
    bucket only when it means it: no routes file, no key, or an
    empty ``{}`` all come back as None (undeclared), and the
    consumers judge nothing by an undeclared bucket — the surfaces
    are à la carte, like every other routes declaration. A declared
    bucket whose shape is broken (the bucket is not a mapping, an
    entry is not a list, an item is not a plain string) comes back
    as a problem in plain words instead: the declaration is the one
    input the verdicts stand on, so a broken one is reported, never
    silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or key not in data:
        return None, ""
    raw = data[key]
    if not isinstance(raw, dict):
        return None, (
            f"design/routes.yaml {key} must be a mapping of name to "
            f"list, e.g. {key}: with one entry per name — got a single "
            "value instead"
        )
    if not raw:
        return None, ""
    entries: dict[str, list[str]] = {}
    for name, value in raw.items():
        if not isinstance(value, list) or not value:
            return None, (
                f"design/routes.yaml {key} entry {name!r} must be a "
                "list of one or more entries"
            )
        items: list[str] = []
        for item in value:
            if not isinstance(item, str) or not item.strip():
                return None, (
                    f"design/routes.yaml {key} entry {name!r} must "
                    f"list plain names or paths, got {item!r}"
                )
            items.append(item.strip())
        entries[str(name)] = items
    return entries, ""


def conflicts_with(root: Path) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for the tree's declared ``conflicts_with``.

    conflicts_with names routed things — doors, jobs, gates, docs —
    that must never be read together because their triggers overlap
    in meaning: ``{source: [target, ...]}``. Undeclared (see
    _str_list_bucket) comes back None.
    """
    return _str_list_bucket(root, "conflicts_with")


def boot_max(root: Path) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for the tree's declared ``boot_max``.

    boot_max caps what one boot path may send a reader to:
    ``{boot path name: [doc, ...]}`` — the maximal read set for
    that path, the boot doc and the tree's agents file included.
    Undeclared (see _str_list_bucket) comes back None.
    """
    return _str_list_bucket(root, "boot_max")


def fetch_ban(root: Path) -> tuple[dict[str, list[str]] | None, str]:
    """(entries, problem) for the tree's declared ``fetch_ban``.

    fetch_ban bans phrases in one named doc: ``{doc: [phrase,
    ...]}`` — the phrases an agent following that doc would act on
    wrongly (the demo's bans were fetch instructions its own boot
    docs must never carry). Undeclared (see _str_list_bucket)
    comes back None.
    """
    return _str_list_bucket(root, "fetch_ban")


class BootBudgets(NamedTuple):
    """A tree's declared boot byte budgets (issue #187).

    ``files`` caps one boot file's on-disk size; ``sets`` caps the
    summed size of a group of files read together, as
    ``name -> (byte budget, files)``; ``unbudgeted`` names boot
    files deliberately left without a per-file budget. The demo
    kept these numbers in a separate bot-only data file
    (tools/data/bot_budgets.json); GameRight declares them in
    design/routes.yaml beside the boot_max they govern, in a
    top-level ``boot_budgets`` section, so the declaration travels
    with the routing it constrains and every load-graph run — not
    only a bot-mode one — enforces it.
    """

    files: dict[str, int]
    sets: dict[str, tuple[int, tuple[str, ...]]]
    unbudgeted: tuple[str, ...]


def _budget_bytes(raw: object, where: str) -> tuple[int, str]:
    """(bytes, problem) for one declared budget value."""
    if isinstance(raw, str) and raw.strip().isdigit():
        return int(raw.strip()), ""
    return 0, f"design/routes.yaml boot_budgets {where} must be a whole number of bytes, got {raw!r}"


def boot_budgets(root: Path) -> tuple[BootBudgets | None, str]:
    """(budgets, problem) for the tree's declared ``boot_budgets``.

    Undeclared — no routes file, no boot_budgets key, or an empty
    ``{}`` — comes back None and no budget is enforced: a tree
    opts into byte budgets by declaring them. A declared section
    with an unknown key, a non-numeric budget, or a set without
    its bytes/files pair comes back as a problem in plain words.
    """
    data, problem = _routes_data(root)
    if problem:
        return None, problem
    if not isinstance(data, dict) or "boot_budgets" not in data:
        return None, ""
    raw = data["boot_budgets"]
    if not isinstance(raw, dict):
        return None, (
            "design/routes.yaml boot_budgets must be a mapping with "
            "files, sets and unbudgeted sections"
        )
    if not raw:
        return None, ""
    for key in raw:
        if key not in ("files", "sets", "unbudgeted"):
            return None, (
                f"design/routes.yaml boot_budgets has an unknown section "
                f"{key!r}: the sections are files, sets and unbudgeted"
            )
    files: dict[str, int] = {}
    raw_files = raw.get("files") or {}
    if not isinstance(raw_files, dict):
        return None, "design/routes.yaml boot_budgets files must be a mapping of doc to byte budget"
    for posix, value in raw_files.items():
        cap, problem = _budget_bytes(value, f"files entry {posix!r}")
        if problem:
            return None, problem
        files[str(posix)] = cap
    sets: dict[str, tuple[int, tuple[str, ...]]] = {}
    raw_sets = raw.get("sets") or {}
    if not isinstance(raw_sets, dict):
        return None, "design/routes.yaml boot_budgets sets must be a mapping of set name to its bytes and files"
    for name, spec in raw_sets.items():
        if not isinstance(spec, dict) or "bytes" not in spec or "files" not in spec:
            return None, (
                f"design/routes.yaml boot_budgets set {name!r} must declare "
                "both bytes and files"
            )
        cap, problem = _budget_bytes(spec["bytes"], f"set {name!r} bytes")
        if problem:
            return None, problem
        members = spec["files"]
        if not isinstance(members, list) or not members or not all(
            isinstance(member, str) and member.strip() for member in members
        ):
            return None, (
                f"design/routes.yaml boot_budgets set {name!r} files must "
                "be a list of one or more docs"
            )
        sets[str(name)] = (cap, tuple(member.strip() for member in members))
    unbudgeted = raw.get("unbudgeted") or []
    if not isinstance(unbudgeted, list) or not all(
        isinstance(entry, str) and entry.strip() for entry in unbudgeted
    ):
        return None, "design/routes.yaml boot_budgets unbudgeted must be a list of docs"
    return (
        BootBudgets(
            files=files,
            sets=sets,
            unbudgeted=tuple(entry.strip() for entry in unbudgeted),
        ),
        "",
    )
