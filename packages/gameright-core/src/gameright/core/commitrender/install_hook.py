from __future__ import annotations
import sys
from pathlib import Path
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import GeneratedSurface, _pattern_matches, surface_generated
from .all import EMPTY_TREE, EXCLUDED_SURFACES, HOOK_MARKER, _exile_note, _hook_file, hook_script


def install_hook(
    root: Path, *, uninstall: bool = False, check: bool = False
) -> Found:
    """Write (or unwire, or read) this clone's commit-time
    regeneration hook.

    The install writes the generated shim into the clone's
    hooks directory and makes it executable; re-running
    rewrites the same text. A hook this tool did not write
    is never overwritten or removed — the acts refuse in
    plain words and leave it exactly as it stands. The check
    writes nothing: it reads the installed hook against a
    fresh generation and names it current, missing, drifted
    or foreign.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to wire the commit-time hook in")
    resolved = _hook_file(root)
    if isinstance(resolved, Found):
        return resolved
    top, path = resolved
    fresh = hook_script()
    standing = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    ours = standing is not None and HOOK_MARKER in standing
    if check:
        if standing is None:
            lines = [
                "No pre-commit hook stands in this clone's "
                f"hooks directory ({path.parent}), so "
                "generated surfaces do not regenerate at "
                "commit time here. `gameright setup hooks` "
                "writes it."
            ]
            note = _exile_note(path)
            if note:
                lines.append(note)
            return Found(
                lines=lines,
                status="FAIL",
                fields={"error": "hook-missing", "installed": 0},
            )
        if not ours:
            return Found(
                lines=[
                    f"A pre-commit hook stands at {path} that "
                    "this tool did not write; it is left exactly "
                    "as it stands, and no commit-time hook is "
                    "installed over it."
                ],
                status="FAIL",
                fields={"error": "hook-foreign", "installed": 0},
            )
        if standing != fresh:
            return Found(
                lines=[
                    f"The pre-commit hook at {path} differs "
                    "from what this gameright would write — an "
                    "older version wrote it, or it was edited "
                    "after the install. `gameright setup hooks` "
                    "refreshes it."
                ],
                status="FAIL",
                fields={"error": "hook-drifted", "installed": 1},
            )
        lines = [
            "The installed pre-commit hook is what this "
            "gameright would write; no drift."
        ]
        note = _exile_note(path)
        if note:
            lines.append(note)
        return Found(
            lines=lines,
            status="PASS",
            fields={"installed": 1},
        )
    if uninstall:
        if standing is None:
            return Found(
                lines=[
                    "No pre-commit hook stands in this clone, "
                    "so there is nothing of this tool's to "
                    "remove."
                ],
                status="PASS",
                fields={"installed": 0},
            )
        if not ours:
            return Found(
                lines=[
                    f"A pre-commit hook stands at {path} that "
                    "this tool did not write; it is left exactly "
                    "as it stands."
                ],
                status="PASS",
                fields={"installed": 0},
            )
        path.unlink()
        return Found(
            lines=[
                "The commit-time regeneration hook is out of "
                "this clone's hooks directory; generated "
                "surfaces no longer regenerate at commit time "
                "here until it is installed afresh."
            ],
            status="PASS",
            fields={"installed": 0},
        )
    if standing is not None and not ours:
        return Found(
            lines=[
                f"A pre-commit hook already stands at {path} "
                "that this tool did not write, and it is never "
                "overwritten. Move it aside, or fold its act "
                "into a hook of your own that also runs "
                "`gameright setup hooks`' command, then run "
                "the install again. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "hook-foreign", "installed": 0},
        )
    declared, problems = surface_generated(top)
    if problems:
        lines = ["The tree's generated surfaces could not be read:"]
        lines += [f"  problem: {problem}" for problem in problems]
        lines.append("Nothing was written.")
        return Found(lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(fresh, encoding="utf-8")
    path.chmod(0o755)
    covered = sorted(
        key
        for key, surface in declared.items()
        if key not in EXCLUDED_SURFACES and surface.placement != "publish"
    )
    lines = [
        f"The pre-commit hook stands at {path}: a commit in "
        "this clone regenerates the generated surfaces it "
        "touches and stages what they change into the commit "
        "being made. Its command:",
        f'  "{sys.executable}" -m gameright.core.commitrender pre-commit',
    ]
    if covered:
        lines.append(
            "The surfaces standing in this tree: " + ", ".join(covered) + "."
        )
    else:
        lines.append(
            "No generated surface stands in this tree today; "
            "the hook passes each commit in one read until one "
            "does."
        )
    merge_keys = sorted(
        key for key, surface in declared.items() if surface.placement == "publish"
    )
    if merge_keys:
        lines.append(
            "The publish-rendered surfaces ("
            + ", ".join(merge_keys)
            + ") stand outside the hook's set: they render at "
            "the Pages publish by `gameright setup "
            "merge-render`, so no commit regenerates them "
            "(GR #2027)."
        )
    if any(key in declared for key in EXCLUDED_SURFACES):
        lines.append(
            "The benchmark summaries stand outside the "
            "commit-time set: that component's retirement is "
            "graded on its own issue (#1231), and it is not "
            "re-rendered here."
        )
    note = _exile_note(path)
    if note:
        lines.append(note)
    return Found(
        lines=lines,
        status="PASS",
        fields={"installed": 1, "surfaces": ",".join(covered)},
    )


def _staged_paths(root: Path) -> list[str] | None:
    """The paths the commit being formed carries: the index
    against HEAD, or against the empty tree on a first
    commit. Rename/copy entries contribute both their paths.
    None when git cannot say."""
    code, _out, _err = _git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    base = "HEAD" if code == 0 else EMPTY_TREE
    code, out, _err = _git(
        root, "diff", "--cached", "--name-status", "-z", base
    )
    if code != 0:
        return None
    tokens = out.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if not status:
            continue
        if status[0] in "RC":
            if i + 1 < len(tokens):
                paths += [tokens[i], tokens[i + 1]]
            i += 2
        else:
            if i < len(tokens) and tokens[i]:
                paths.append(tokens[i])
            i += 1
    return paths
