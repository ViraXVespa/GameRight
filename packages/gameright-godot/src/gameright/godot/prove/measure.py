from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _rel, code_roots, stray_ok
from .files import SCRIPT_CAP_BYTES, _gd_files


def _script_cap_measure(
    root: Path,
    limit: int,
):
    """Measure the tree's scripts; a refusal comes back as the Found to return."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "cap puts every script over it. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "scripts to cap-check")
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the code roots script-cap "
                f"judges strays against, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "code-roots-unreadable", "checked": 0},
        )
    declared_ok, problem = stray_ok(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the stray_ok folders "
                f"script-cap acquits strays in, but they could not be "
                f"read: {problem}",
                "Fix the declaration (a top-level stray_ok list of "
                "top-level folder names, e.g. stray_ok: [examples]) "
                "or remove it to judge every folder outside the code "
                "roots as a stray home. Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "stray-ok-unreadable", "checked": 0},
        )
    files = _gd_files(root)
    if not files:
        return Found(
            lines=[
                f"No .gd files under {root}.",
                "Script-cap checks a Godot tree; this one has no scripts to check.",
            ],
            fields={"checked": 0},
        )
    own = [p for p in files if _rel(root, p).split("/")[0] != "addons"]
    vendored = len(files) - len(own)
    if not own:
        # Every script in the tree is vendored: the cap examined none
        # of the project's own code, so a PASS would be vacuous
        # (issue #64). Report it plainly, like the no-scripts case.
        return Found(
            lines=[
                f"script-cap: {len(files)} .gd files under {root}, "
                "every one of them vendored under addons/.",
                "Script-cap caps the project's own scripts; there were "
                "none to check, so this is not a PASS.",
            ],
            fields={"checked": 0, "vendored": vendored, "roots": ",".join(roots)},
        )
    stray_tops = {r.split("/")[0] for r in roots} | {"addons"} | set(declared_ok)
    by_name: dict[str, list[str]] = {}
    for path in own:
        by_name.setdefault(path.name.lower(), []).append(_rel(root, path))
    dupes = sorted((name, paths) for name, paths in by_name.items() if len(paths) > 1)
    stray = sorted(
        _rel(root, path)
        for path in files
        if _rel(root, path).split("/")[0] not in stray_tops
    )
    over = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in own
         if path.stat().st_size >= limit),
        key=lambda row: (-row[0], row[1]),
    )
    band = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in own
         if limit // 2 <= path.stat().st_size < limit),
        key=lambda row: (-row[0], row[1]),
    )
    lines = [f"script-cap: {len(own)} .gd files, cap {limit} bytes"]
    if vendored:
        lines.append(f"({vendored} vendored .gd files under addons/ not capped)")
    if declared_ok:
        acquitted = sum(
            1 for path in files if _rel(root, path).split("/")[0] in declared_ok
        )
        if acquitted:
            lines.append(
                f"({acquitted} .gd files under the declared stray_ok "
                f"folders ({', '.join(declared_ok)}) are fixture code: "
                "not strays, still capped and dupe-checked)"
            )
    lines += [f"OVER\t{size}\t{rel}" for size, rel in over]
    lines += [f"BAND\t{size}\t{rel}" for size, rel in band]
    lines += [f"DUPE\t{name}\t" + " | ".join(paths) for name, paths in dupes]
    lines += [f"STRAY\t{rel}" for rel in stray]
    if not (over or dupes or stray):
        lines.append("no oversize scripts, no duplicate basenames, no strays")
    fields = {
        "checked": len(own),
        "vendored": vendored,
        "over": len(over),
        "band": len(band),
        "dupes": len(dupes),
        "stray": len(stray),
        "limit": limit,
        "roots": ",".join(roots),
    }
    over_map = {rel: size for size, rel in over}
    dupe_map = {name: list(paths) for name, paths in dupes}
    measured = {_rel(root, path): path.stat().st_size for path in own}
    sliced = limit != SCRIPT_CAP_BYTES
    return (dupe_map, dupes, fields, lines, measured, over, over_map, own, problem, sliced,
            stray)

