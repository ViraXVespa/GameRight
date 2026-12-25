from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)
from .gdtool import _elide, _gdtool_gate, _gdtool_refusal, _gdtool_timeout, _gdtool_unattributed, _run_gdtool, _unreadable
from .files import _emit


_STYLE_ROW = re.compile(r"^(.+):(\d+): Error: (.*) \(([^()]*)\)$")


def style_check(
    root: Path, *, limit: int = 24, timeout: int = 120
) -> Found:
    """Style lint over a tree, via gdlint.

    Read-only: gdlint's findings are the result, each row carrying
    the file, the line, the rule that fired and its words. A file
    the program cannot parse files as UNREADABLE, as in the format
    check. The tree's own gdlintrc, where one stands at its root,
    is the program's to read — the lint judges by the tree's
    declared rules, not by a second set of ours."""
    refusal = _gdtool_refusal("prove style", limit=limit, timeout=timeout)
    if refusal is not None:
        return refusal
    early, exe, rels = _gdtool_gate(
        root, "gdlint", "prove style", "a tree to lint"
    )
    if early is not None:
        return early
    code, _out, err, timed_out = _run_gdtool(exe, rels, root, timeout)
    if timed_out:
        return _gdtool_timeout("prove style", "gdlint", timeout, len(rels))
    err_lines = err.splitlines()
    wanted = set(rels)
    problems: list[tuple[str, int, str, str]] = []
    for line in err_lines:
        m = _STYLE_ROW.match(line)
        if m and m.group(1) in wanted:
            problems.append(
                (m.group(1), int(m.group(2)), m.group(4), m.group(3))
            )
    unreadable = _unreadable(err_lines, rels)
    rows = [
        f"STYLE\t{rel}:{n}\t{rule}\t{_clip(message)}"
        for rel, n, rule, message in problems
    ]
    rows += [
        f"UNREADABLE\t{rel}\t{_clip(complaint)}"
        for rel, complaint in sorted(unreadable.items())
    ]
    if code is None or (code != 0 and not rows):
        return _gdtool_unattributed("prove style", "gdlint", err, len(rels))
    return Found(
        lines=_elide(rows, limit),
        status="FAIL" if rows else "PASS",
        fields={
            "files": len(rels),
            "problems": len(problems),
            "unreadable": len(unreadable),
        },
    )


def style_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        style_check(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", 24) or 24),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
        ),
    )
