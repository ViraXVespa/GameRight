from __future__ import annotations
import tempfile
from pathlib import Path
from .. import cisetup, generategate, mergeregen
from ..commitrender import EXCLUDED_SURFACES, README_REL, _invocation, _render_surface, _run_cli
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from ..mergeregen import surface_generated
from .all import _merge_in_progress
from .pull import _pull
from .render_declared import _render_declared
from .stage_outputs import _stage_outputs


def generate_all_run(
    root: Path, *, pull: bool = True, merge: bool = False,
    full: bool = False,
) -> Found:
    """The pre-PR act: pull the default branch in, remake
    every branch-rendered generated surface over the pulled
    tree, and stage what the renders changed. The
    publish-rendered surfaces (GR #2027) stand outside the
    remake: they render at the Pages publish, and the report
    names them rather than carrying their renders into the
    branch.

    Refuses — in plain words, rendering nothing — when the
    tree is not a git tree, when its surfaces cannot be
    read, and on the pull's own refusals (a merge in
    progress, a detached head, a merge the pull stopped,
    and — since issue #1676 — a pull that would move the
    branch when no merge was asked: `merge` is the ask).
    A render that fails or does not settle refuses after
    its surface, naming it; the surfaces already remade
    stand remade in the working tree, unstaged, and the
    act is re-runnable.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to pull and remake the generated surfaces of")
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not inside a git working tree, so "
                "there is no branch to pull into and no tree "
                "to remake. Nothing was rendered."
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree"},
        )
    top = Path(out.strip())
    lines: list[str] = []
    claims_ref = "HEAD"
    pulled_ref = ""
    if pull:
        pull_lines, claims_ref, refusal = _pull(top, merge=merge)
        if refusal is not None:
            return refusal
        lines += pull_lines
        pulled_ref = claims_ref if claims_ref != "HEAD" else ""
    else:
        lines.append(
            "Pull: stood down by --no-pull; the remake judges "
            "the standing tree."
        )
        if _merge_in_progress(top):
            return Found(
                lines=[
                    "A merge stands in progress in this tree, "
                    "so nothing was rendered: a remake over a "
                    "half-merged tree would bake the merge's "
                    "unfinished state into the generated "
                    "files. Finish the merge (or abort it), "
                    "then run the act again."
                ],
                status="FAIL",
                fields={"error": "merge-in-progress"},
            )
    declared, problems = surface_generated(top)
    if problems:
        lines = [
            "The tree's generated surfaces could not be read, "
            "so nothing was rendered:"
        ]
        lines += [f"  problem: {problem}" for problem in problems]
        return Found(
            lines=lines, status="FAIL", fields={"error": "surfaces-unreadable"}
        )
    excluded = [key for key in EXCLUDED_SURFACES if key in declared]
    for key in excluded:
        del declared[key]
    # The publish-rendered surfaces stand outside the
    # remake (GR #2027): they render at the Pages publish,
    # so the pre-PR remake no longer carries them into the
    # branch — the in-branch form the decoupling retires.
    # They are named in the report, never rendered here.
    merge_keys = [
        key for key, surface in declared.items() if surface.placement == "publish"
    ]
    for key in merge_keys:
        del declared[key]
    if merge_keys:
        lines.append(
            "Publish-rendered: the "
            + ", ".join(merge_keys)
            + " surface(s) stand outside the remake — they "
            "render at the Pages publish by `gameright setup "
            "merge-render`, so no branch carries their "
            "renders (GR #2027)."
        )
    if not declared:
        lines.append(
            "This tree carries no generated surface with a "
            "render, so there is nothing to remake."
        )
        return Found(
            lines=lines,
            status="PASS",
            fields={"pulled_ref": pulled_ref, "surfaces": "", "remade": "", "files": "", "gated": ""},
        )
    board_dir = tempfile.TemporaryDirectory(prefix="gameright-generate-board-")
    board_snapshot = (
        Path(board_dir.name) / "board-records.json" if "roadmap" in declared else None
    )
    remade: dict[str, list[str]] = {}
    fresh: list[str] = []
    gated: list[str] = []
    # The gate (issue #1717): the recorded state and the
    # tree's priced identities, taken once up front. `--full`
    # leaves both standing empty and the run renders in the
    # standing form throughout; a tree git cannot price does
    # the same, the gate simply not standing there.
    gate_state: dict | None = None
    gate_ids: dict[str, str] | None = None
    if not full:
        gate_state = generategate.load_state(top)
        gate_ids = generategate.tree_file_ids(top)
        if gate_ids is None:
            gate_state = None
    # The roadmap's board input, priced before any render:
    # the capture act takes the whole board read — in its
    # composed one-request form when the board fits the
    # scope — into a snapshot both render passes then stand
    # on, and the snapshot's digest is the gate's board
    # extra. A capture that does not stand leaves the
    # roadmap ungated this run and its passes in the
    # standing form, exactly as an ungated run renders them.
    board_captured = False
    board_extra = ""
    render_snapshot = board_snapshot
    if gate_ids is not None and "roadmap" in declared:
        capture_path = Path(board_dir.name) / "board-capture.json"
        code, output = _run_cli(
            top,
            [
                "doc", "roadmap", "capture", "--root", str(top),
                "--board-records-out", str(capture_path),
            ],
            "gameright-generate-capture-",
        )
        if code == 0 and " captured=1" in output and capture_path.is_file():
            board_captured = True
            board_extra = cisetup._file_digest(
                Path(board_dir.name), "board-capture.json"
            )
            render_snapshot = capture_path
        elif code == 0 and " captured=0" in output and "RESULT PASS" in output:
            board_captured = True
            board_extra = "board:uncited"
            render_snapshot = capture_path
    _kind, _kind_value = _render_declared(top, declared, board_captured, board_extra, board_snapshot, render_snapshot, claims_ref, gate_state, gate_ids, remade, fresh, gated, lines, board_dir)
    if _kind == "return":
        return _kind_value
    _kind, _r0 = _stage_outputs(top, declared, remade, fresh, gated, excluded, lines)
    if _kind == "return":
        return _r0
    staged = _r0
    return Found(
        lines=lines,
        status="PASS",
        fields={
            "pulled_ref": pulled_ref,
            "surfaces": ",".join(declared),
            "remade": ",".join(remade),
            "fresh": ",".join(fresh),
            "gated": ",".join(gated),
            "files": ",".join(staged),
        },
    )


def generate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup generate``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The pre-PR generation",
        "the pull and the staging — there is no branch to "
        "pull into and no index to stage into",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = generate_all_run(
        root,
        pull=not bool(getattr(ctx.args, "no_pull", False)),
        merge=bool(getattr(ctx.args, "merge", False)),
        full=bool(getattr(ctx.args, "full", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
