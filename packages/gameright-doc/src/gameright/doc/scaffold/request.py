from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _fail, _missing_root, _pass, _root, read_routes
from gameright.core.starter import _DECIDED_SECTION, _run_cli
from gameright.core.doclayout import tree_path, tree_rel
from .names import DESIGN, INDEX_REL, KEBAB_RE, PROTOCOL, ROUTES_REL, _Refused, _UNSAFE, _slug_when, _title
from .documents import _design_doc, _protocol_doc, _prove_available
from .index import _index_names, _pick_table
from .routes import _routes_with_entry
from .vocabulary import declared_vocabularies


def _check_request(root: Path, opts: dict) -> tuple[str, str, bool, str, str, str]:
    """The request's name, folder and text options, refused in plain words
    when they cannot land in the index table or the routes file."""
    name = str(opts.get("name") or "")
    folder = str(opts.get("folder") or DESIGN)
    dry = bool(opts.get("dry_run"))
    if folder not in (DESIGN, PROTOCOL):
        raise _Refused(f"--folder {folder!r} must be design or protocol.")
    if not KEBAB_RE.match(name):
        raise _Refused(
            f"{name or '(no name)'} must be a lowercase kebab name "
            "(letters, digits, dashes); it names the file "
            f"{folder}/<name>.md and its routes entry."
        )
    if name == "readme":
        raise _Refused(
            f"{folder}/README.md is the folder's index itself; "
            "pick another name."
        )
    for label, value in (
        ("--read-when", str(opts.get("read_when") or "")),
        ("--covers", str(opts.get("covers") or "")),
        ("--title", str(opts.get("title") or "")),
    ):
        if any(mark in value for mark in _UNSAFE):
            raise _Refused(
                f"{label} {value!r} cannot carry a '|', a double "
                "quote or a newline: it lands in an index table "
                "cell or a quoted routes scalar, where those "
                "break the shape."
            )
    rel = tree_rel(root, f"{folder}/{name}.md")
    title = str(opts.get("title") or "") or _title(name)
    index_rel = INDEX_REL[folder]
    return name, folder, dry, rel, title, index_rel


def _read_folder(
    root: Path, folder: str, index_rel: str,
) -> tuple[Path, Path, docio.TextFile, dict, docio.TextFile]:
    # ---- the folder must be adopted, and its files readable --------
    index_path = tree_path(root, index_rel)
    if not index_path.is_file():
        raise _Refused(
            f"no {index_rel} under {root}: the {folder}/ folder is "
            "not adopted here, and a scaffold does not half-create "
            "a folder system. `gameright setup starter` lays the "
            "design/protocol system down; scaffold into it after."
        )
    routes_path = tree_path(root, ROUTES_REL)
    if not routes_path.is_file():
        raise _Refused(
            f"no {ROUTES_REL} under {root}: there is no routing "
            "file for the new doc's entry to join. `gameright "
            "setup starter` lays the design/protocol system down; "
            "scaffold into it after."
        )
    try:
        index_file = docio.read_text(index_path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{index_rel} is not readable UTF-8 text; refusing to edit it.") from None
    routes_data, problem = read_routes(routes_path)
    if problem:
        raise _Refused(problem)
    assert routes_data is not None
    try:
        routes_file = docio.read_text(routes_path)
    except (OSError, UnicodeDecodeError):
        raise _Refused(f"{ROUTES_REL} is not readable UTF-8 text; refusing to edit it.") from None
    return index_path, routes_path, index_file, routes_data, routes_file


def _require_free(
    root: Path, name: str, folder: str, rel: str, index_rel: str,
    index_file: docio.TextFile, routes_file: docio.TextFile, routes_data: dict,
) -> str:
    # ---- the name must be free on every leg -------------------------
    taken: list[str] = []
    if tree_path(root, rel).is_file():
        taken.append(f"the file {rel} already exists")
    if rel in routes_file.text:
        taken.append(f"{ROUTES_REL} already names {rel}")
    entry_key = name if folder == DESIGN else name.replace("-", "_")
    section = routes_data.get("doors" if folder == DESIGN else "gates")
    if isinstance(section, dict) and entry_key in section:
        taken.append(f"{ROUTES_REL} already has a {'door' if folder == DESIGN else 'gate'} named {entry_key}")
    if _index_names(index_file.text, rel):
        taken.append(f"{index_rel} already carries a row for {rel}")
    if taken:
        raise _Refused(
            f"cannot scaffold {rel}: {'; '.join(taken)}. "
            "Pick a new name, or update the existing doc in place."
        )
    return entry_key


def _resolve_vocabulary(
    folder: str, index_rel: str, opts: dict, index_file: docio.TextFile,
) -> tuple[str, str]:
    # ---- the vocabularies are the tree's own ------------------------
    kinds, lifecycles = declared_vocabularies(index_file.text)
    kind = str(opts.get("kind") or "")
    lifecycle = str(opts.get("lifecycle") or "")
    if folder == DESIGN:
        if not kinds:
            raise _Refused(
                f"{index_rel} declares no kind vocabulary in its "
                "status key, so there is no declared word for the "
                "new doc's Status header; declare the kinds there "
                "first (the starter's key is the shape)."
            )
        if kind and kind not in kinds:
            raise _Refused(
                f"--kind {kind!r} is not one of the kinds "
                f"{index_rel} declares ({', '.join(kinds)}); pick "
                "a declared one, or amend the status key first if "
                "a new kind is deliberate."
            )
        if not kind:
            if "current plan" in kinds:
                kind = "current plan"
            else:
                raise _Refused(
                    "no --kind given and this tree declares no "
                    f"'current plan' kind to default to (it "
                    f"declares: {', '.join(kinds)}); name one "
                    "with --kind."
                )
    else:
        if not lifecycles:
            raise _Refused(
                f"{index_rel} declares no lifecycle vocabulary in "
                "its status key, so there is no declared word for "
                "the new doc's Status line; declare the lifecycle "
                "set there first (the starter's key is the shape)."
            )
        if lifecycle and lifecycle not in lifecycles:
            raise _Refused(
                f"--lifecycle {lifecycle!r} is not one of the "
                f"lifecycles {index_rel} declares "
                f"({', '.join(lifecycles)}); pick a declared one, "
                "or amend the status key first if a new word is "
                "deliberate."
            )
        if not lifecycle:
            if "open" in lifecycles:
                lifecycle = "open"
            else:
                raise _Refused(
                    "no --lifecycle given and this tree declares "
                    f"no 'open' lifecycle to default to (it "
                    f"declares: {', '.join(lifecycles)}); name "
                    "one with --lifecycle."
                )
    return kind, lifecycle
