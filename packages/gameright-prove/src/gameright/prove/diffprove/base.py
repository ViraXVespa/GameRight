from __future__ import annotations
import contextlib
import importlib
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path
from gameright.core.found import (
    Found,
    _git,
    _missing_root,
    default_file_types,
    file_types,
)


def _godot_tool(module_name: str, func_name: str):
    """Resolve one Godot-side prove check from the ``gameright.godot``
    toolset, or None when that toolset is not installed.

    The prove group's Godot half (script-cap in ``gameright.godot``'s
    prove module, the runtime gates in its gates module) lives in
    the Godot toolset since step 5; on any install without it this
    returns None and the caller degrades to a plain-words INFO.
    Lazy and optional on purpose: the Godot checks must not become
    a hard dependency of this package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _godot_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the Godot toolset (gameright-godot), which "
            "is not installed for this Python.",
            "The prove group's Godot-side checks live there; install "
            "it to run them from the prove umbrella.",
        ],
        fields={"gameright_godot": "missing"},
    )


def _changed_paths(root: Path, range_spec: str | None) -> list[str] | None:
    """Changed paths for a git range, or the working tree when omitted.

    Returns None when git cannot read the range."""
    if range_spec:
        code, out, _err = _git(root, "diff", "--name-only", range_spec)
        if code != 0:
            return None
        return sorted({line for line in out.splitlines() if line.strip()})
    paths: set[str] = set()
    code, out, _err = _git(root, "diff", "--name-only", "HEAD")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    code, out, _err = _git(root, "ls-files", "--others", "--exclude-standard")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    return sorted(paths)


def _base_sha(root: Path, range_spec: str | None) -> str | None:
    """The commit a change set stands on: the merge-base
    for an A...B range, A for an A..B range, the named
    commit for a bare ref, HEAD for the working tree.
    None when git cannot resolve it — the red-on-main
    probe then has no base to stand on and carries
    nothing."""
    if range_spec and "..." in range_spec:
        left, _, right = range_spec.partition("...")
        code, out, _err = _git(
            root, "merge-base", left or "HEAD", right or "HEAD"
        )
    elif range_spec and ".." in range_spec:
        left = range_spec.split("..", 1)[0]
        code, out, _err = _git(root, "rev-parse", left or "HEAD")
    else:
        code, out, _err = _git(root, "rev-parse", range_spec or "HEAD")
    if code != 0:
        return None
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return lines[0] if lines else None


@contextlib.contextmanager
def _base_tree(root: Path, range_spec: str | None) -> Iterator[Path | None]:
    """A scratch checkout of the change set's base, or
    None when git cannot produce one. A git worktree in
    a temp folder beside the tree — never inside it, so
    the judged tree's own walks never see it — removed
    on exit, its registration pruned with it. A worktree
    rather than an archive export: the red-on-main probe
    (caserunner) runs a still-failing case there, and a
    case's own git reads must answer there as they do in
    any checkout. A base that cannot be checked out
    degrades the probe to the pre-discipline behaviour —
    the failure stands taxed — never the run itself."""
    sha = _base_sha(root, range_spec)
    if sha is None:
        yield None
        return
    scratch = Path(tempfile.mkdtemp(prefix="gameright-prove-base-"))
    target = scratch / "tree"
    code, _out, _err = _git(
        root, "worktree", "add", "--detach", "--quiet", str(target), sha
    )
    if code != 0:
        shutil.rmtree(scratch, ignore_errors=True)
        yield None
        return
    try:
        yield target
    finally:
        _git(root, "worktree", "remove", "--force", str(target))
        _git(root, "worktree", "prune")
        shutil.rmtree(scratch, ignore_errors=True)
