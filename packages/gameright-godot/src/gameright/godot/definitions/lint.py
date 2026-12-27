"""The lint group's command definitions.

One module per phase group, registered through the ``gameright.commands``
entry point (see this package's pyproject) — core discovers and merges
them with every other installed provider; nothing here is imported by
core. The lint group lives in the Godot toolset (step 5): its
post-write verification runs this package's gates."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, DRY, DRY_FORM, flag, read_form, value

from gameright.core.definitions import register_about

lint_root_arg = Arg(
    "root",
    help="Tree to work in (default: the target file's project, found by walking up to project.godot).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="split",
            group="lint",
            help="Split a GDScript into a facade plus cluster-folder helpers (a plan names what moves).",
            handler="gameright.godot.lint:split",
            args=(
                Arg("file", kind="positional", help="The .gd file to split, relative to the root."),
                lint_root_arg,
                Arg("plan", help="JSON plan file: {\"<facade stem>_<rest>\": [func/const/var names to move]}. Without it, the file's items are listed."),
                Arg("list", kind="flag", help="List the file's items with sizes, calls and outside callers; write nothing."),
                Arg("in-folder", kind="flag", help="The file is a helper in a facade-less cluster folder: new helpers go beside it."),
                Arg("dry-run", kind="flag", help="Run the full checks and report what would be written; write nothing."),
            ),
            access=lambda a: bool(value(a, "plan"))
    and not (flag(a, "dry_run") or flag(a, "list")),
            posture=read_form(DRY, DRY_FORM, specimens=({"plan": "plan.json"}, {})),
        )
    )
    registry.register(
        Command(
            name="move",
            group="lint",
            help="Move or rename a facade cluster (git mv) and rewrite every reference to it.",
            handler="gameright.godot.lint:move",
            args=(
                lint_root_arg,
                Arg("stem", help="Facade stem to move (with --from-dir / --to-dir)."),
                Arg("from-dir", help="Folder the cluster lives in now."),
                Arg("to-dir", help="Folder to move the cluster (or --files) to."),
                Arg("files", many=True, help="One file to move (repeat per file); with --to-dir."),
                Arg("plan", help="JSON plan file: {to_dir: [facade/helper .gd paths]} for a batch (one rewrite pass)."),
                Arg("map", help="JSON map file: {old_file: new_file} exact moves/renames; .uid sidecars follow."),
                Arg("list-cluster", help="Print the facade + cluster-folder helpers for this facade path and exit."),
                Arg("wrapper", kind="flag", help="Leave a one-line wrapper script at each old .gd path."),
                Arg("no-git", kind="flag", help="Use plain renames instead of git mv."),
                Arg("dry-run", kind="flag", help="Run the full checks (including the residual scan) and report; move nothing."),
            ),
            access=lambda a: not (flag(a, "dry_run") or value(a, "list_cluster")),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )
    registry.register(
        Command(
            name="requal",
            group="lint",
            help="Qualify names that moved to helper modules: bare uses become Mod.name.",
            handler="gameright.godot.lint:requal",
            args=(
                Arg("file", kind="positional", help="The .gd file to rewrite, relative to the root."),
                lint_root_arg,
                Arg("sym", many=True, help="NAME=Mod or NAME()=Mod (calls only): qualify NAME as Mod.NAME (repeatable; skips the auto lookup)."),
                Arg("check", kind="flag", help="Report unqualified moved names and callers of removed names; edit nothing."),
                Arg("all", kind="flag", help="Also rewrite matches inside comments and strings (default: list them, left as is)."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing."),
            ),
            access=lambda a: not (flag(a, "check") or flag(a, "dry_run")),
            posture=read_form((("check", True),), "the check mode", specimens=({}, {"check": True})),
        )
    )
    registry.register(
        Command(
            name="blanks",
            group="lint",
            help="Collapse consecutive blank lines to one (BOM and line endings kept; strings and fences are content).",
            handler="gameright.godot.lint:blanks",
            args=(
                lint_root_arg,
                Arg("path", many=True, help="File or folder to normalize (repeatable; default: the whole tree)."),
                Arg("ext", default="md,py,gd", help="Comma-separated suffixes to include (default md,py,gd)."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing."),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )

    registry.register(
        Command(
            name="hostify",
            group="lint",
            help="Advisory hostify / := scan over live .gd under the tree's code roots (restored from the demo's lint hostify): lists SHADOW_HOST, INFER_LOAD, INFER_FAC, INFER_GET, MOTION_UNQUALIFIED, CORRUPT_NAME and HOST_TRAILING_COMMA hits. Ends INFO whatever it finds; a tree with no live .gd says so. Reads only.",
            handler="gameright.godot.lint:hostify",
            args=(lint_root_arg,),
            access="read",
        )
    )


    registry.register(
        Command(
            name="pysplit",
            group="lint",
            help="Outline a Python file's top-level units, split it mechanically from a plan, or list stale references to a split path.",
            handler="gameright.godot.lint:pysplit",
            args=(
                Arg("outline", help="Python file to outline: kind, key, lines, bytes and same-file uses per top-level unit."),
                Arg("plan", help="JSON split plan to apply (source: x.py -> x/ package; test: flat numbered files + kit)."),
                Arg("refs", help="Old path of a split file: list tracked files still naming it."),
                Arg("root", help="Repo root (default: the git toplevel of the target)."),
                Arg("cap", type="int", help="Size cap in bytes a piece must stay under (default 10000)."),
                Arg("dry-run", kind="flag", help="With --plan: render and check every piece, write nothing."),
                Arg("force", kind="flag", help="With --plan: overwrite existing target files."),
            ),
            access=lambda a: bool(value(a, "plan"))
    and not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({"plan": "plan.json"}, {"dry_run": True})),
        )
    )

    register_about(registry, "lint")
