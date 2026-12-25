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
