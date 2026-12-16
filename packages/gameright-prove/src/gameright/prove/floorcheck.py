"""floor-check — the tree's declared language-version
floors, honored (issue #843).

Split out of ``prove.py`` along the check boundaries
(issue #307); the generic answer to DepthDriver's local
``tools/floor_check.py``, which this check replaces.

A floor is a promise a tree makes in its own
declarations: ``requires-python`` in a pyproject, the
feature version in a project.godot. The promise is
only as good as the surfaces that honor it — the code
itself, and the CI that runs the code. PR CI habitually
runs the newest interpreter only, so a call the floor
does not have (the instance the placeholder was born
from: ``Path.read_text(newline=)``, a 3.13 parameter,
landing in a 3.11-floor tree) passes every PR gate and
fails a day later on the floor leg or the nightly —
and on any machine between the floor and the newest,
the same break presents as a local quirk and gets
routed around instead of reported. This check is the
PR-time gate that names it, per surface:

- **python** — every .py file under a declared floor
  is parsed with the floor's grammar
  (``ast.parse(feature_version=...)``: grammar-level
  syntax newer than the floor — PEP 695 type
  statements and type parameters — fails here) and
  scanned for the catalogued stdlib names and kwargs
  added after the floor. The tables below are the
  replaced tool's, carried over whole: stdlib calls
  added in 3.12 / 3.13, verified against
  docs.python.org (What's New and the library pages)
  on 2026-12-13. A use resolves through the file's
  imports, so a local name that merely spells the
  same is not flagged; kwarg entries match on the
  method name, the receivers being conventional, and
  the message names the owner. A file's floor is its
  nearest declaring pyproject (the root's, a
  package's); a file under no declaration is counted
  and named in the summary, never silently judged
  against a floor nobody declared for it. (PEP 701's
  f-string relaxations are lexical — a newer host
  parser cannot re-impose the old tokenising — so
  those ride on the floor leg and the nightly, like
  a method call on a value the imports cannot
  resolve.)
- **ci** — the tree's workflow files
  (.github/workflows/*.yml, *.yaml): a pinned
  ``python-version`` below the tree's *lowest*
  declared Python floor verifies nothing the tree
  declares — no package in it can run there — and is
  named per workflow. Versions between the lowest
  and highest declared floors are the tree's own
  matrix business (a floor leg is deliberate; this
  check does not second-guess it). A Godot version
  pin (a ``GODOT_VERSION`` setting, a ``godot-X.Y`` /
  ``Godot_vX.Y`` download name) below the lowest
  declared Godot floor is named the same way.
- **godot** — a project.godot's ``config/features``
  first entry declares the Godot floor for its
  subtree. GDScript carries no grammar a stdlib
  parser can hold against a floor, so the godot
  surface's judged content is its pins (the ci
  surface above) — the floor itself is reported, and
  a tree with a floor and no pins stands judged with
  none found, never unjudged.

A pyproject whose ``requires-python`` stands but
names no ``>=`` floor is a declaration problem,
named as one: the declaration exists and cannot be
honored as read. A tree declaring no floor anywhere
stands INFO — nothing to judge, never a vacuous
pass. The check reads only.
"""
from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

from gameright.core.found import Found, _missing_root, _rel, _walk

SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    "build", "dist", ".tox", ".eggs",
}

# Stdlib names added after the floor -> the version that added them
# (docs.python.org, verified 2026-12-13; carried from the replaced
# tool, whose header records the verification).
GATED_NAMES: dict[str, str] = {
    "asyncio.create_eager_task_factory": "3.12",
    "asyncio.eager_task_factory": "3.12",
    "inspect.getasyncgenlocals": "3.12",
    "inspect.getasyncgenstate": "3.12",
    "inspect.markcoroutinefunction": "3.12",
    "itertools.batched": "3.12",
    "math.sumprod": "3.12",
    "os.path.isjunction": "3.12",
    "os.path.splitroot": "3.12",
    "pathlib.Path.is_junction": "3.12",
    "pathlib.Path.walk": "3.12",
    "random.binomialvariate": "3.12",
    "sys.last_exc": "3.12",
    "sys.monitoring": "3.12",
    "threading.setprofile_all_threads": "3.12",
    "threading.settrace_all_threads": "3.12",
    "types.get_original_bases": "3.12",
    "typing.TypeAliasType": "3.12",
    "typing.override": "3.12",
    "base64.z85decode": "3.13",
    "base64.z85encode": "3.13",
    "copy.replace": "3.13",
    "dbm.sqlite3": "3.13",
    "pathlib.PurePath.full_match": "3.13",
    "typing.ReadOnly": "3.13",
    "typing.TypeIs": "3.13",
    "warnings.deprecated": "3.13",
}

# (method, kwarg) -> (the stdlib owner, the version that added the
# kwarg): a call using a keyword the floor's method does not take.
GATED_KWARGS: dict[tuple[str, str], tuple[str, str]] = {
    ("read_text", "newline"): ("pathlib.Path.read_text", "3.13"),
    ("glob", "case_sensitive"): ("pathlib.Path.glob", "3.12"),
    ("glob", "recurse_symlinks"): ("pathlib.Path.glob", "3.13"),
    ("rglob", "case_sensitive"): ("pathlib.Path.rglob", "3.12"),
    ("rglob", "recurse_symlinks"): ("pathlib.Path.rglob", "3.13"),
    ("match", "case_sensitive"): ("pathlib.PurePath.match", "3.12"),
    ("relative_to", "walk_up"): ("pathlib.PurePath.relative_to", "3.12"),
    ("NamedTemporaryFile", "delete_on_close"):
        ("tempfile.NamedTemporaryFile", "3.12"),
    ("rmtree", "onexc"): ("shutil.rmtree", "3.12"),
    ("add_argument", "deprecated"): ("argparse.add_argument", "3.13"),
    ("add_parser", "deprecated"): ("argparse.add_parser", "3.13"),
}


def _label(version: tuple[int, int]) -> str:
    return ".".join(str(v) for v in version)


def _walk_files(root: Path) -> list[Path]:
    """Every file under root outside the skip dirs, sorted."""
    out: list[Path] = []
    for dirpath, filenames in _walk(root):
        if any(part in SKIP_DIRS for part in dirpath.relative_to(root).parts):
            continue
        for name in filenames:
            out.append(dirpath / name)
    return sorted(out)


def python_floor(text: str) -> tuple[tuple[int, int] | None, bool]:
    """(floor, declared) for one pyproject's text: the
    ``>=X.Y`` its requires-python names; declared stands
    when a requires-python stands at all."""
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None, False
    spec = str((doc.get("project") or {}).get("requires-python") or "")
    if not spec:
        return None, False
    m = re.search(r">=\s*(\d+)\.(\d+)", spec)
    if not m:
        return None, True
    return (int(m.group(1)), int(m.group(2))), True


def godot_floor(text: str) -> tuple[int, int] | None:
    """The Godot floor one project.godot declares: the
    first entry of config/features (``"4.2"`` in
    ``PackedStringArray("4.2", ...)``)."""
    m = re.search(r"config/features\s*=\s*PackedStringArray\(\s*\"(\d+)\.(\d+)\"", text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def _bindings(tree: ast.Module) -> dict[str, str]:
    """Local name -> dotted path, from the file's imports."""
    out: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out[a.asname or a.name.split(".")[0]] = \
                    a.name if a.asname else a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for a in node.names:
                out[a.asname or a.name] = f"{node.module}.{a.name}"
    return out


def _dotted(node: ast.AST, bindings: dict[str, str]) -> str | None:
    if isinstance(node, ast.Name):
        return bindings.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value, bindings)
        return f"{base}.{node.attr}" if base else None
    if isinstance(node, ast.Call):
        return _dotted(node.func, bindings)
    if isinstance(node, ast.Subscript):
        return _dotted(node.value, bindings)
    return None


def check_source(source: str, name: str, floor: tuple[int, int]) -> list[str]:
    """The floor problems in one file's source (empty = floor-clean)."""
    label = _label(floor)
    try:
        tree = ast.parse(source, filename=name, feature_version=floor)
    except SyntaxError as e:
        return [f"{name}:{e.lineno or 0}: syntax the {label} grammar "
                f"rejects ({e.msg}) — newer than the floor, Python {label}"]
    problems: list[str] = []
    bindings = _bindings(tree)
    named: set[str] = set()

    def flag(dotted: str, lineno: int) -> None:
        # Only a name added AFTER the floor is a violation:
        # the catalogue names every post-floor addition, and
        # a name the floor itself carries is the floor's own
        # stdlib. (The replaced tool's fixed floor stood
        # below every entry, so its table never had to say
        # this; the generic check judges any declared floor.)
        added = tuple(int(p) for p in GATED_NAMES[dotted].split("."))
        if added <= floor or dotted in named:
            return
        named.add(dotted)
        problems.append(f"{name}:{lineno}: {dotted} needs Python "
                        f"{GATED_NAMES[dotted]}; the floor is {label}")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:  # importing a gated name fails itself
                if a.name in GATED_NAMES:
                    flag(a.name, node.lineno)
        elif isinstance(node, ast.ImportFrom):
            if node.module and not node.level:
                for a in node.names:
                    target = f"{node.module}.{a.name}"
                    if target in GATED_NAMES:
                        flag(target, node.lineno)
        elif isinstance(node, ast.Attribute):
            dotted = _dotted(node, bindings)
            if dotted in GATED_NAMES:
                flag(dotted, node.lineno)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            dotted = bindings.get(node.id)
            if dotted in GATED_NAMES:
                flag(dotted, node.lineno)
        elif isinstance(node, ast.Call):
            func = node.func
            method = func.attr if isinstance(func, ast.Attribute) else \
                func.id if isinstance(func, ast.Name) else None
            if method:
                for kw in node.keywords:
                    hit = GATED_KWARGS.get((method, kw.arg or ""))
                    if hit:
                        owner, version = hit
                        added = tuple(int(p) for p in version.split("."))
                        if added <= floor:
                            continue
                        problems.append(
                            f"{name}:{node.lineno}: {owner}({kw.arg}=...) "
                            f"needs Python {version}; the floor is {label}")
    return problems


_PY_VERSION_LINE = re.compile(r"python-version:\s*(.+)")
_VERSION_TOKEN = re.compile(r"(\d+)\.(\d+)")
_GODOT_PIN = re.compile(
    r"(?:GODOT_VERSION|godot[-_ ]version)[\"']?\s*[:=]\s*[\"']?(\d+)\.(\d+)"
    r"|(?:godot-|Godot_v)(\d+)\.(\d+)",
    re.IGNORECASE,
)


def _nearest_floor(path: Path, floors: dict[Path, tuple[int, int]]) -> tuple[int, int] | None:
    """The floor declared by the nearest ancestor directory
    of ``path`` standing in ``floors`` (keyed by directory)."""
    current = path.parent
    while True:
        if current in floors:
            return floors[current]
        if current.parent == current:
            return None
        current = current.parent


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
