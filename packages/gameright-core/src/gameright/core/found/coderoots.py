from __future__ import annotations
from pathlib import Path
from .routesdata import _routes_data


# --------------------------------------------------------------------------
# code roots — the project's declared live-code directories
# --------------------------------------------------------------------------

# The demo's live set (its gd_lib.live_gd): where a tree's own scripts
# live when the tree declares nothing else.
DEFAULT_CODE_ROOTS = ("scripts", "tools/data")


def code_roots(root: Path) -> tuple[list[str], str]:
    """(roots, problem) for a tree's effective code roots.

    A project declares where its own code lives with a top-level
    ``code_roots`` list in design/routes.yaml — the file that already
    declares the tree's layout to the tools (its doors route the
    design docs). Every consumer whose verdicts run over the project's
    scripts reads the declaration through here, so they all see the
    same universe: doc code-map check's live set, prove script-cap's
    stray homes, the lint group's live set. Undeclared — no routes
    file, or no code_roots key in it — the roots are the demo's live
    set (DEFAULT_CODE_ROOTS) and existing projects behave exactly as
    before.

    A routes.yaml that is present but unreadable, or a code_roots
    value that is not a list of tree-relative directory names, comes
    back as a problem in plain words: the declaration is the one input
    those verdicts stand on, so a broken one is reported by the
    verdict consumers, never silently defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "code_roots" not in data:
        return list(DEFAULT_CODE_ROOTS), ""
    raw = data["code_roots"]
    if not isinstance(raw, list) or not raw:
        return [], (
            "design/routes.yaml code_roots must be a list of one or more "
            "tree-relative directories, e.g. code_roots: [src]"
        )
    roots: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            return [], (
                "design/routes.yaml code_roots entries must be directory "
                f"names, got {entry!r}"
            )
        rel = entry.strip().replace("\\", "/").rstrip("/")
        if rel.startswith("/") or rel == "." or ".." in rel.split("/"):
            return [], (
                "design/routes.yaml code_roots entries must be directories "
                f"inside the tree, got {entry!r}"
            )
        if rel not in roots:
            roots.append(rel)
    return roots, ""


# --------------------------------------------------------------------------
# stray-ok folders — the project's declared fixture-script homes
# --------------------------------------------------------------------------


def stray_ok(root: Path) -> tuple[list[str], str]:
    """(folders, problem) for a tree's declared stray-ok folders.

    prove script-cap's stray rule judges a script outside the
    tree's code roots as a stray; the demo carried a hard-coded
    STRAY_OK set for the folders whose scripts legitimately live
    elsewhere. A tree restores that set as its own data with a
    top-level ``stray_ok`` list in design/routes.yaml (issue
    #283): the top-level folders whose scripts are fixture code —
    a benchmark's subject trees, a sample project — not live
    scripts in the wrong home. The declaration acquits only the
    stray rule: the size cap and the duplicate-basename rule
    still judge those files exactly as before. Undeclared — no
    routes file, or no stray_ok key in it — the list is empty
    and script-cap behaves exactly as it always has.

    A routes.yaml that is present but unreadable, or a stray_ok
    value that is not a list of single top-level folder names,
    comes back as a problem in plain words: the declaration is
    an input the stray verdict stands on, so a broken one is
    reported by the verdict's consumer, never silently
    defaulted past.
    """
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "stray_ok" not in data:
        return [], ""
    raw = data["stray_ok"]
    if not isinstance(raw, list) or not raw:
        return [], (
            "design/routes.yaml stray_ok must be a list of one or more "
            "top-level folder names, e.g. stray_ok: [examples]"
        )
    folders: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry.strip():
            return [], (
                "design/routes.yaml stray_ok entries must be folder "
                f"names, got {entry!r}"
            )
        rel = entry.strip().replace("\\", "/").rstrip("/")
        if rel.startswith("/") or "/" in rel or rel in (".", ".."):
            return [], (
                "design/routes.yaml stray_ok entries must be single "
                "top-level folder names inside the tree, got "
                f"{entry!r}"
            )
        if rel not in folders:
            folders.append(rel)
    return folders, ""
