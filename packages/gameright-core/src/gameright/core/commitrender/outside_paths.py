from __future__ import annotations
import io
import json
import tempfile
from pathlib import Path
from .. import __version__, contract, mergeregen
from ..cisetup import (
    ABSENT_DIGEST,
    BASELINE_RELS,
    COMMIT_EMAIL,
    COMMIT_NAME,
    RENDER_COMMANDS,
    render_invocation,
    render_toolset,
)
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import GeneratedSurface, _pattern_matches, surface_generated


def _outside_paths(root: Path) -> tuple[list[str], list[str]] | None:
    """(unstaged, untracked): the changes standing outside
    the commit being formed. None when git cannot say."""
    code, out, _err = _git(root, "diff", "--name-only", "-z")
    if code != 0:
        return None
    unstaged = [token for token in out.split("\0") if token]
    code, out, _err = _git(
        root, "ls-files", "--others", "--exclude-standard", "-z"
    )
    if code != 0:
        return None
    untracked = [token for token in out.split("\0") if token]
    return unstaged, untracked


def _recorded_baseline_paths(root: Path) -> set[str]:
    """Every path a standing size baseline records: the
    entries the baselines derivation re-derives, read out of
    the baseline files themselves (best-effort — an
    unreadable file records nothing here, and the derivation
    itself will refuse on it in its own words)."""
    recorded: set[str] = set()

    def collect(node: object) -> None:
        if isinstance(node, dict):
            path = node.get("path")
            if isinstance(path, str):
                recorded.add(path)
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    for rel in BASELINE_RELS:
        file = root / rel
        if not file.is_file():
            continue
        try:
            collect(json.loads(file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return recorded


def _touches(surface: GeneratedSurface, rel: str) -> bool:
    """Whether a path stands in a surface's inputs or
    outputs: its declared paths, its patterns, or its
    sources."""
    if rel in surface.paths:
        return True
    return any(
        _pattern_matches(pattern, rel)
        for pattern in (*surface.patterns, *surface.sources)
    )


def _baselines_triggered(root: Path, staged: list[str]) -> bool:
    """Whether the commit touches the baselines surface's
    inputs: a baseline file itself, a path a standing
    baseline records, or the docs territory the docs-size
    components aggregate (docs/, design/)."""
    recorded = _recorded_baseline_paths(root)
    for rel in staged:
        if rel in BASELINE_RELS or rel in recorded:
            return True
        if rel.startswith(("docs/", "design/")):
            return True
    return False


def _run_cli(root: Path, argv: list[str], prefix: str) -> tuple[int, str]:
    """One CLI render over the tree: the dispatch the
    merge resolver and the verify read share, through the
    installed registry (``cli.main``)."""
    from .. import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix=prefix) as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    return code, buffer.getvalue()


def _claims_ref(root: Path) -> tuple[str | None, str]:
    """The incoming ref the baselines derivation names for
    this commit: MERGE_HEAD while a merge stands in
    progress; otherwise a commit object written from the
    staged tree — the commit being formed, named so the
    derivation can read its recorded claims. The object is
    unreachable on purpose: it is a reading, never a branch.
    ("", a problem) when git cannot write it."""
    code, out, _err = _git(root, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")
    if code == 0 and out.strip():
        return "MERGE_HEAD", ""
    code, _out, _err = _git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    if code != 0:
        return "HEAD", ""
    code, tree, err = _git(root, "write-tree")
    if code != 0 or not tree.strip():
        return None, (
            "git could not write the staged tree, so the "
            f"baselines derivation has no incoming side to read: {err.strip()}"
        )
    code, sha, err = _git(
        root,
        "-c",
        f"user.name={COMMIT_NAME}",
        "-c",
        f"user.email={COMMIT_EMAIL}",
        "commit-tree",
        tree.strip(),
        "-p",
        "HEAD",
        "-m",
        "The commit being formed, named so the baselines "
        "derivation can read its claims (gameright setup hooks).",
    )
    if code != 0 or not sha.strip():
        return None, (
            "git could not name the commit being formed, so "
            "the baselines derivation has no incoming side to "
            f"read: {err.strip()}"
        )
    return sha.strip(), ""


def _render_surface(
    root: Path,
    key: str,
    *,
    board_snapshot: Path | None,
    board_pass: int,
    claims_ref: str | None,
    board_captured: bool = False,
) -> tuple[int, str]:
    """One surface's render over the tree: (exit code,
    output). The roadmap and baselines surfaces take their
    own forms (the board snapshot; the landing derivation's
    ref), in their own argv forms; every other surface
    dispatches through the merge resolver's per-surface
    render — the standing dispatch, restated for one
    surface at a time."""
    if key == "roadmap":
        argv = ["doc", "roadmap", "render", "--root", str(root)]
        if board_snapshot is not None:
            if board_pass == 2 or board_captured:
                argv += ["--board-records", str(board_snapshot)]
            else:
                argv += ["--board-records-out", str(board_snapshot)]
        return _run_cli(root, argv, "gameright-commitrender-")
    if key == "baselines":
        argv = [
            "prove",
            "baselines",
            "--save",
            "--landing-with",
            claims_ref or "HEAD",
            "--render",
            "--root",
            str(root),
        ]
        return _run_cli(root, argv, "gameright-commitrender-")
    return mergeregen.run_surface_render(root, key)


def _invocation(key: str, claims_ref: str | None) -> str:
    """The render's name for the failure lines: the standing
    invocation, with the baselines derivation naming the ref
    it actually derived against."""
    if key == "baselines":
        return (
            "gameright prove baselines --save --landing-with "
            f"{claims_ref or 'HEAD'} --render"
        )
    return f"gameright {render_invocation(key)}"
