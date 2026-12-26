from __future__ import annotations
import argparse
from pathlib import Path
from .. import __version__, contract, mergeregen
from ..changelog import parse_diff
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from .commit_render_run import commit_render_run
from .install_hook import install_hook
from .verify_generated import verify_generated


def hooks(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup hooks``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The commit-time generation hook",
        "the hook's install and its act — there is no git "
        "configuration to hold it and no commit for it to ride",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    modes = [
        bool(getattr(ctx.args, "uninstall", False)),
        bool(getattr(ctx.args, "check", False)),
    ]
    if sum(modes) > 1:
        found = Found(
            lines=[
                "The uninstall and check acts do not combine; "
                "name one, or none for the install."
            ],
            status="FAIL",
            fields={"error": "modes-combined"},
        )
    elif modes[0]:
        found = install_hook(root, uninstall=True)
    elif modes[1]:
        found = install_hook(root, check=True)
    else:
        found = install_hook(root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def _diff_paths(diff: str) -> tuple[list[str], Found | None]:
    """The change set a ``--diff`` file names: (paths,
    problem). The file holds ``git diff --name-status``
    output — the dialect the changelog check consumes,
    parsed by its parser, so a rename names both its
    paths. A file that cannot be read, or one that names
    no path, is a refusal in plain words, never a scoped
    read over nothing: a scoped verification that judged
    no surface because its diff was empty would pass in
    silence (issue #1399)."""
    try:
        text = Path(diff).read_text(encoding="utf-8-sig")
    except OSError as exc:
        return [], Found(
            lines=[
                f"The diff file {diff} could not be read "
                f"({exc}), so no change set stands for the "
                "scoped read to judge against. Nothing was "
                "verified."
            ],
            status="FAIL",
            fields={"error": "diff-unreadable", "diff": diff},
        )
    paths = sorted({path for _status, path in parse_diff(text)})
    if not paths:
        return [], Found(
            lines=[
                f"The diff file {diff} names no changed "
                "path, so a scoped read over it would judge "
                "nothing and pass in silence. Nothing was "
                "verified: name the change set the read "
                "scopes to, or run the unscoped read."
            ],
            status="FAIL",
            fields={"error": "diff-names-nothing", "diff": diff},
        )
    return paths, None


def verify(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup verify``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The generated-surface verification",
        "the verify-only read over the committed tree — "
        "there is no committed state for it to judge",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    changed: list[str] | None = None
    diff = getattr(ctx.args, "diff", None) or None
    if diff is not None:
        changed, problem = _diff_paths(diff)
        if problem is not None:
            ctx.out.extend(problem.lines)
            return problem.status, dict(problem.fields)
    found = verify_generated(root, changed)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.commitrender``: the module
    as a script — the pre-commit invocation the installed
    hook's shim names. The act runs on the tree the working
    directory stands in, as git invokes it."""
    parser = argparse.ArgumentParser(
        prog="gameright.core.commitrender",
        description="The scripted half of `gameright setup hooks`.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser(
        "pre-commit",
        help="Regenerate the surfaces the commit being made "
        "touches and stage what they change into it (the "
        "installed hook's act).",
    )
    run.add_argument(
        "--root",
        default=None,
        help="Tree to act on (default: the git tree the "
        "working directory stands in).",
    )
    args = parser.parse_args(argv)

    def body(out: contract.Reporter) -> tuple[str, dict]:
        if args.root:
            top = Path(args.root)
        else:
            code, text, _err = _git(Path.cwd(), "rev-parse", "--show-toplevel")
            top = Path(text.strip()) if code == 0 and text.strip() else Path.cwd()
        found = commit_render_run(top)
        for line in found.lines:
            out.line(line)
        return found.status, dict(found.fields)

    return contract.run(body)
