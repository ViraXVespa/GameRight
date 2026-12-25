from __future__ import annotations
from pathlib import Path
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from .build import build_starter
from .classify import classify_tree


# ---------------------------------------------------------------------------
# the command handler
# ---------------------------------------------------------------------------


def _starter_root(ctx) -> tuple[Path, bool]:
    """The starter's root, and whether the run created it.

    Every other command resolves its root by the marker walk
    and refuses plainly when no ancestor carries a marker
    (issue #137). The starter is the one exception, because
    it is the command that creates the markers: run bare in
    an empty directory — the documented clean case — no root
    can resolve, and refusing there makes the lay-down
    impossible in its in-place form (issue #567). So when no
    --root was given and no root resolves, the working
    directory itself is the root. The fallback is the
    caller's own directory, never an invented parent, and it
    changes only where the lay-down anchors, never what it
    writes."""
    if getattr(ctx.args, "root", None):
        return _root(ctx), False
    cwd = Path.cwd().resolve()
    root = _tree_root_from(cwd)
    if root is not None:
        return root, False
    return cwd, True


def starter(ctx):
    """Lay down the design/protocol starter (or, with
    --classify, print the classification worksheet for an
    existing corpus; or, with --check, read the route drift
    and write nothing)."""
    if getattr(ctx.args, "check", False):
        # The drift read (issue #557, slice S3): a plain read
        # under the ordinary root resolution — the starter's
        # self-created root is a lay-down act, and a check
        # creates nothing.
        from ..routedrift import check_route_drift

        found = check_route_drift(_root(ctx))
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root, created = _starter_root(ctx)
    if not getattr(ctx.args, "classify", False):
        # The read-only posture (issues #944, #1123): a lay-down
        # on a read-only tree stands down by name — except a run
        # naming a posture state, which is the posture's own
        # change act (the block is recorded and changed by a
        # starter run naming one, docs/setup.md) and proceeds
        # through build_starter, which reads the recorded
        # posture itself. The --check drift read above and the
        # --classify worksheet are reads and never reach here.
        naming_posture = (
            getattr(ctx.args, "source_control", None) is not None
            or getattr(ctx.args, "read_only", None) is not None
            or getattr(ctx.args, "understand_web_search", None) is not None
        )
        if not naming_posture:
            down = read_only_stand_down(
                root, "The starter", "its lay-down of the starter tree"
            )
            if down is not None:
                ctx.out.extend(down.lines)
                return down.status, dict(down.fields)
    if getattr(ctx.args, "classify", False):
        found = classify_tree(root)
    else:
        found = build_starter(
            root,
            topic=getattr(ctx.args, "topic", None) or "first-topic",
            surfaces=tuple(getattr(ctx.args, "surface", None) or ()),
            code_roots=tuple(getattr(ctx.args, "code_root", None) or ()),
            modules=tuple(getattr(ctx.args, "module", None) or ()),
            languages=tuple(getattr(ctx.args, "language", None) or ()),
            machines=tuple(getattr(ctx.args, "machine", None) or ()),
            tool_areas=tuple(getattr(ctx.args, "tool_area", None) or ()),
            routes=tuple(getattr(ctx.args, "route", None) or ()),
            agents=tuple(getattr(ctx.args, "agent", None) or ()),
            scenario=getattr(ctx.args, "scenario", None),
            engine=getattr(ctx.args, "engine", None),
            source_control=getattr(ctx.args, "source_control", None),
            read_only=getattr(ctx.args, "read_only", None),
            understand_web_search=getattr(
                ctx.args, "understand_web_search", None
            ),
            roadmap_mode=getattr(ctx.args, "roadmap_mode", None) or "milestones",
            force=bool(getattr(ctx.args, "force", False)),
        )
    if created:
        # The self-created root is said on the run's face,
        # ahead of the run's own lines: no ancestor carried a
        # marker, so this directory is the root by the
        # starter's own act, not by resolution.
        found = Found(
            lines=[
                "root: no project root resolved from the working "
                f"directory — no ancestor of {root} carries a "
                "project marker — so the working directory "
                "itself is the root: the starter creates its "
                "own root here (the documented clean case).",
                *found.lines,
            ],
            status=found.status,
            fields={
                **found.fields,
                "root": str(root),
                "root_source": "working-directory",
            },
        )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
