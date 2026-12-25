from __future__ import annotations
import tomllib
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk
from .statements import DECLARATIONS
from .declarations import _CHECKS, _declaration_problems


def build_drift(root: Path, *, declarations: str = DECLARATIONS) -> Found:
    """Judge every restated fact the tree declares in its drift file."""
    if not root.is_dir():
        return _missing_root(root, "drift checking")
    decl_path = root / declarations
    if not decl_path.is_file():
        return Found(
            lines=[
                f"No drift declarations at {declarations} under {root}.",
                "The drift guard judges the restated facts a tree "
                "declares: a fact stated in more than one document, "
                "whose restatements must agree. This tree declares "
                "none, so nothing is guarded.",
                f"Declare the classes in {declarations} ([[class]] "
                "tables: kind value, set, copy or links, each naming "
                "its homes) and the guard will judge them.",
            ],
            status="INFO",
            fields={"declarations": declarations, "classes": 0, "drifted": 0},
        )
    try:
        raw = tomllib.loads(decl_path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        return Found(
            lines=[
                f"{declarations}: the declarations do not parse ({exc}); "
                "nothing was judged — a broken declaration must not "
                "read as a pass.",
            ],
            status="FAIL",
            fields={"declarations": declarations, "classes": 0, "drifted": 1},
        )
    classes, problems = _declaration_problems(raw)
    lines = [
        "# drift: restated facts",
        f"root: {root}",
        f"declarations: {declarations} ({len(classes)} class(es) judged"
        + (f", {len(problems)} refused at declaration" if problems else "")
        + ")",
    ]
    statements = 0
    for cls in classes:
        before = len(problems)
        read, agreed = _CHECKS[cls["kind"]](root, cls, problems)
        statements += read
        if len(problems) == before:
            lines.extend(agreed)
    for problem in problems:
        lines.append(f"DRIFT {problem}")
    lines.append(
        f"classes: {len(classes)}; statements read: {statements}; "
        f"drifted: {len(problems)}")
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={
            "declarations": declarations,
            "classes": len(classes),
            "statements": statements,
            "drifted": len(problems),
        },
    )


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def drift(ctx) -> tuple[str, dict]:
    declared = getattr(ctx.args, "file", None)
    found = build_drift(
        _root(ctx),
        declarations=str(declared) if declared else DECLARATIONS,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
