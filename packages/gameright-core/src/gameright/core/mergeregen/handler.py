from __future__ import annotations
import sys
from pathlib import Path
from ..found import Found, _git, _missing_root, _root, code_roots, git_stand_down
from .surfaces import DRIVER_NAME, GeneratedSurface, surface_for_path, surface_generated
from .driver import install_driver, list_generated
from .conflicts import resolve_merges


def drive(argv: list[str]) -> int:
    """The merge driver git invokes: ``%O %A %B %L %P``.

    Never merges, never regenerates (see the module
    docstring): the file stands conflicted and the finding
    stands on stderr, where git passes it through to the
    person running the merge. Exit 1 in every case — a file
    routed here that no surface declares is a stale routing,
    named as such, and it stands conflicted too. The one
    stand-down (GR #2027): a file a publish-rendered surface
    declares is a stale routing of the other kind — that
    surface renders at the publish, its outputs stand
    unversioned and it carries no decisions, so the driver
    takes the standing copy and exits 0, naming the
    staleness on stderr.
    """
    path = argv[4] if len(argv) > 4 else "this file"
    root = Path.cwd()
    code, out, _err = _git(root, "rev-parse", "--show-toplevel")
    declared: dict[str, GeneratedSurface] = {}
    if code == 0:
        root = Path(out.strip())
        declared, _problems = surface_generated(root)
    key = surface_for_path(declared, path) if declared else None
    if key is not None and declared[key].placement == "publish":
        # A publish-rendered surface routed here is a stale
        # routing (the install no longer writes it, GR
        # #2027): the file carries no decisions, its outputs
        # stand unversioned and it renders at the publish,
        # so the driver stands down — the standing copy is
        # taken and the merge proceeds, which is the
        # decoupling's whole point: the default branch
        # moving under this file is a non-issue.
        print(
            f"merge driver: {path} is a generated file (the {key} "
            "surface) that renders at the Pages publish, so it "
            "is not merged as text and not stopped on: the "
            "standing copy is taken, and the publish renders "
            "the surface from the landed tree (`gameright "
            "setup merge-render` renders it on demand). The "
            "routing that sent it here is stale for this "
            "surface; refresh it with `gameright setup "
            "merge-driver --install`.",
            file=sys.stderr,
        )
        return 0
    if key is None:
        print(
            f"merge driver: {path} was routed to the {DRIVER_NAME} "
            "merge driver, but no generated surface in this tree "
            "declares it — the routing in .gitattributes is stale "
            "for this tree. The file stands conflicted; resolve "
            "it by hand, or refresh the routing with "
            "`gameright setup merge-driver --install`.",
            file=sys.stderr,
        )
        return 1
    print(
        f"merge driver: {path} is a generated file (the {key} "
        "surface) and will not be merged as text.",
        file=sys.stderr,
    )
    print(
        "Regenerating it now is not safe: the merge is still "
        "being computed, so the tree holds pre-merge sources "
        "and a regeneration would bake one side in.",
        file=sys.stderr,
    )
    print(
        "Let the merge stop, resolve any source conflicts by "
        "hand, then run:",
        file=sys.stderr,
    )
    print("    gameright setup merge-driver --resolve", file=sys.stderr)
    print(
        "which regenerates every conflicted generated file "
        "from the merged sources and stages it.",
        file=sys.stderr,
    )
    return 1


def merge_driver(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup merge-driver``."""
    root = _root(ctx)
    down = git_stand_down(
        root, "The merge driver",
        "the driver's install and its resolution of merges — "
        "there is no git configuration to hold it and no "
        "merge for it to resolve",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    modes = [
        bool(getattr(ctx.args, "install", False)),
        bool(getattr(ctx.args, "uninstall", False)),
        bool(getattr(ctx.args, "list", False)),
    ]
    if sum(modes) > 1:
        found = Found(
            lines=[
                "The install, uninstall and list acts do not "
                "combine; name one, or none for the resolver."
            ],
            status="FAIL",
            fields={"error": "modes-combined"},
        )
    elif modes[0]:
        found = install_driver(root)
    elif modes[1]:
        found = install_driver(root, uninstall=True)
    elif modes[2]:
        found = list_generated(root)
    else:
        found = resolve_merges(root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.mergeregen %O %A %B %L %P``:
    the merge-driver invocation git's config records. The
    arguments are git's own substitutions, taken as they come.
    """
    return drive(list(sys.argv[1:] if argv is None else argv))

