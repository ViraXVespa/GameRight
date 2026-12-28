from __future__ import annotations
import io
import subprocess
import sys
import tempfile
from pathlib import Path
from .. import generate, protocolsrc
from ..cisetup import (
    BASELINE_RELS,
    RENDER_COMMANDS,
    SCRIPT_RENDER_COMMANDS,
    SWEEP_WORKFLOW_REL,
    WORKFLOW_REL,
    _file_digest,
    detect_surfaces,
    renderable_surfaces,
    run_tree_workflows,
)
from ..found import Found, _git, _missing_root, _root, code_roots, git_stand_down
from .surfaces import GeneratedSurface, _merge_head, _pattern_matches, _showcase_paths


def run_surface_render(root: Path, key: str) -> tuple[int, str]:
    """One surface's render over the tree: (exit code, output).

    The standing render dispatch, restated for one surface
    at a time — the resolver renders the surface that
    owns the conflicted file, not the whole tree's set. The
    baselines surface is the one form of its own: its render
    is the landing derivation, and in a stopped merge the
    incoming ref it names is MERGE_HEAD; with no merge in
    progress the render refuses in its own words (the caller
    surfaces them), never a guessed ref.
    """
    if key == "registry":
        ok, lines = generate.run_tree_generate(root)
        return (0 if ok else 1), "\n".join(lines)
    if key == "protocol":
        ok, lines = protocolsrc.run_tree_protocol_sync(root)
        return (0 if ok else 1), "\n".join(lines)
    if key == "workflows":
        ok, lines = run_tree_workflows(root)
        return (0 if ok else 1), "\n".join(lines)
    if key in SCRIPT_RENDER_COMMANDS:
        proc = subprocess.run(
            [
                sys.executable,
                str(root / SCRIPT_RENDER_COMMANDS[key]),
                "--root",
                str(root),
            ],
            capture_output=True,
            text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr
    argv = [*RENDER_COMMANDS[key]]
    if key == "baselines":
        merge_head = _merge_head(root)
        if merge_head is None:
            return 1, (
                "the baselines derivation names the incoming "
                "ref of a merge, and no merge is in progress in "
                "this tree (no MERGE_HEAD), so there is no "
                "incoming side to derive against"
            )
        argv = [
            "prove",
            "baselines",
            "--save",
            "--landing-with",
            merge_head,
            "--render",
        ]
    argv += ["--root", str(root)]
    from .. import cli

    buffer = io.StringIO()
    with tempfile.TemporaryDirectory(prefix="gameright-mergeregen-") as logs:
        try:
            code = cli.main(argv, stream=buffer, log_root=Path(logs))
        except SystemExit:
            code = 2
    return code, buffer.getvalue()


def _surface_digests(
    root: Path, surface: GeneratedSurface
) -> dict[str, str]:
    """The surface's standing outputs, digested — the
    convergence read: a render that settles leaves the second
    pass's digests equal to the first's."""
    paths = list(surface.paths)
    if surface.key == "showcase":
        paths = list(_showcase_paths(root))
    return {rel: _file_digest(root, rel) for rel in paths}


def _stageable_paths(root: Path, surface: GeneratedSurface) -> list[str]:
    """The surface's declared paths git can stage: a path
    standing in the tree, or standing in the index (a
    deletion the render owns, staged as its removal). A
    declared path absent from both — a surface file this
    tree never carried, as a baseline exists only where
    its check runs — has nothing to stage, and naming it
    in the add would fail the whole staging on its
    pathspec (issue #1567)."""
    code, out, _err = _git(root, "ls-files", "-z")
    indexed = set(out.split("\0")) if code == 0 else set()
    return [
        rel
        for rel in _surface_digests(root, surface)
        if (root / rel).exists() or rel in indexed
    ]


def _source_blockers(
    surface: GeneratedSurface,
    conflicts: dict[str, tuple[int, ...]],
    own: set[str],
) -> list[str]:
    """The standing conflicts that refuse this surface's
    regeneration: anything under its sources, or — for the
    tree-wide baselines derivation — anything at all outside
    the surface's own files."""
    blockers: list[str] = []
    for rel in sorted(conflicts):
        if rel in own:
            continue
        if surface.tree_wide or any(
            _pattern_matches(pattern, rel) for pattern in surface.sources
        ):
            blockers.append(rel)
    return blockers
