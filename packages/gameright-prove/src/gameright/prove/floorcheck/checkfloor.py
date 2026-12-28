from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _rel, _walk
from .check import _GODOT_PIN, _PY_VERSION_LINE, _VERSION_TOKEN, _nearest_floor, check_source
from .walk import _label, _walk_files, godot_floor, python_floor


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ()}


def floor_check(root: Path) -> Found:
    """Judge a tree's declared language-version floors.

    The declarations are the tree's own (see the module
    docstring): pyproject requires-python floors, per
    directory subtree; project.godot feature floors;
    and the CI pins in the workflow files, judged
    against the lowest declared floor of their language.
    """
    if not root.is_dir():
        return _missing_root(root, "a tree to floor-check")
    files = _walk_files(root)

    py_floors: dict[Path, tuple[int, int]] = {}
    declaration_problems: list[str] = []
    for path in files:
        if path.name != "pyproject.toml":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        floor, declared = python_floor(text)
        if floor is not None:
            py_floors[path.parent] = floor
        elif declared:
            declaration_problems.append(
                f"{_rel(root, path)}: requires-python stands but names "
                "no >= floor — the declaration cannot be honored as read"
            )

    gd_floors: dict[Path, tuple[int, int]] = {}
    for path in files:
        if path.name != "project.godot":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        floor = godot_floor(text)
        if floor is not None:
            gd_floors[path.parent] = floor

    if not py_floors and not gd_floors and not declaration_problems:
        return Found(
            lines=[
                "floor-check: no language-version floor is declared in "
                "this tree — no pyproject requires-python names a >= "
                "floor and no project.godot declares its feature "
                "version. Nothing was judged."
            ],
            status="INFO",
            fields={"state": "undeclared", "violations": 0},
        )

    lines: list[str] = []
    violations = 0

    # -- the python surface: the code against its own floors
    judged = 0
    undeclared_files = 0
    py_problems: list[str] = []
    for path in files:
        if path.suffix != ".py":
            continue
        floor = _nearest_floor(path, py_floors)
        if floor is None:
            undeclared_files += 1
            continue
        judged += 1
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        py_problems += check_source(source, _rel(root, path), floor)
    violations += len(py_problems)
    if py_floors:
        floors_named = ", ".join(
            f"{_label(v)} ({_rel(root, d / 'pyproject.toml')})"
            for d, v in sorted(py_floors.items())
        )
        lines.append(
            f"python: floors declared — {floors_named}; {judged} file(s) judged"
            + (f", {undeclared_files} file(s) under no declared floor" if undeclared_files else "")
            + "."
        )
    lines += [f"  {problem}" for problem in py_problems]

    # -- the ci surface: the workflow pins against the lowest floors
    ci_problems: list[str] = []
    workflow_dir = root / ".github" / "workflows"
    workflows: list[Path] = []
    if workflow_dir.is_dir():
        workflows = sorted(
            p for p in workflow_dir.iterdir()
            if p.suffix in (".yml", ".yaml") and p.is_file()
        )
    py_low = min(py_floors.values()) if py_floors else None
    gd_low = min(gd_floors.values()) if gd_floors else None
    for path in workflows:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        rel = _rel(root, path)
        if py_low is not None:
            for line in text.splitlines():
                m = _PY_VERSION_LINE.search(line)
                if not m:
                    continue
                for major, minor in _VERSION_TOKEN.findall(m.group(1)):
                    pinned = (int(major), int(minor))
                    if pinned < py_low:
                        ci_problems.append(
                            f"{rel}: python-version {_label(pinned)} is below "
                            f"the tree's lowest declared Python floor "
                            f"{_label(py_low)} — that leg verifies nothing "
                            "the tree declares"
                        )
        if gd_low is not None:
            for m in _GODOT_PIN.finditer(text):
                major = m.group(1) or m.group(3)
                minor = m.group(2) or m.group(4)
                pinned = (int(major), int(minor))
                if pinned < gd_low:
                    ci_problems.append(
                        f"{rel}: a Godot pin at {_label(pinned)} is below "
                        f"the tree's lowest declared Godot floor "
                        f"{_label(gd_low)} — that leg runs an engine the "
                        "tree does not declare"
                    )
    violations += len(ci_problems)
    if workflows and (py_low is not None or gd_low is not None):
        lines.append(
            f"ci: {len(workflows)} workflow file(s) judged against the "
            "lowest declared floors."
        )
    lines += [f"  {problem}" for problem in ci_problems]

    # -- the godot surface: the floors themselves, reported
    if gd_floors:
        floors_named = ", ".join(
            f"{_label(v)} ({_rel(root, d / 'project.godot')})"
            for d, v in sorted(gd_floors.items())
        )
        lines.append(
            f"godot: floors declared — {floors_named}; the surface's "
            "judged content is its pins (the ci surface above)."
        )

    lines += [f"  {problem}" for problem in declaration_problems]
    violations += len(declaration_problems)

    if violations:
        lines.append(
            f"floor-check: {violations} violation(s) of the declared "
            "floors stand above."
        )
        return Found(
            lines=lines,
            status="FAIL",
            fields={"state": "violations", "violations": violations},
        )
    lines.append(
        "floor-check: every judged surface honors the declared floors."
    )
    return Found(
        lines=lines,
        status="PASS",
        fields={"state": "honored", "violations": 0},
    )
