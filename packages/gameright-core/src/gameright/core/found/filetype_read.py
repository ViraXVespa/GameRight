from __future__ import annotations
from pathlib import Path
from ..doclayout import tree_path
from .filetypes import DUPE_SCOPES, FILE_CAP_BYTES, FileType, _FILE_TYPE_KEYS, _default_dupe_scope, _duplicate_file_type_names, default_file_types
from .routesdata import _routes_data


def file_types(root: Path) -> tuple[list[FileType], str]:
    """(types, problem) for a tree's effective cap-checked file types.

    Each type is a FileType (name, extensions, limit in bytes,
    dupe scope, allowed duplicate basenames). A project declares
    the languages it runs with a top-level ``file_types`` section
    in design/routes.yaml — the file that already declares the
    tree's code_roots to the tools:

        file_types:
          python:
            extensions: [.py]
            limit: 10000
            dupes: package
            dupe_allow: [converters.py]
            band: 5000

    Declaring the section replaces the default set (python +
    gdscript, 10,000 bytes each) wholesale; a declared type with
    no limit gets the default 10,000. A type may also declare
    ``dupes`` — the scope its duplicate-basename rule counts in
    (``roots``, ``package`` or ``off``; ``false`` spells ``off``
    and ``true`` spells the default scope) — and ``dupe_allow``,
    a list of basenames the rule allows anyway. Undeclared, the
    scope follows the type's extensions (see
    ``_default_dupe_scope``). A type may declare ``band`` — the
    sweep-band floor in bytes (issue #278): a file at or over the
    band and under the limit is sweep pressure, reported by the
    cap checks as a BAND row, never a failure. Undeclared, the
    band floor is half the type's limit — the demo's two tiers
    (10,000 ship floor, 5,000 sweep band). Undeclared file_types
    — no routes file, or no file_types key in it — the defaults
    apply and existing projects behave as the Godot cap always
    did.

    A routes.yaml that is present but unreadable, or a file_types
    value that is malformed (a type that is not a mapping, unknown
    keys, a missing or non-list extensions, an extension without
    its dot, a non-numeric or negative limit, an unknown dupe
    scope, a dupe_allow that is not a list of plain basenames, a
    non-numeric, negative or at-or-over-the-limit band, a
    duplicate type name), comes back as a problem in plain words:
    the declaration is the one input the cap verdicts stand on,
    so a broken one is reported by the verdict consumers, never
    silently defaulted past.
    """
    defaults = default_file_types()
    data, problem = _routes_data(root)
    if problem:
        return [], problem
    if not isinstance(data, dict) or "file_types" not in data:
        return defaults, ""
    try:
        text = (tree_path(root, 'design') / "routes.yaml").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return [], "design/routes.yaml cannot be read for its file_types"
    dupes = _duplicate_file_type_names(text)
    if dupes:
        return [], (
            "design/routes.yaml file_types declares the type "
            + ", ".join(repr(name) for name in dupes)
            + " more than once; each type may be declared once "
            "(the later declaration would silently replace the first)"
        )
    raw = data["file_types"]
    if not isinstance(raw, dict) or not raw:
        return [], (
            "design/routes.yaml file_types must be a mapping of type "
            "name to its extensions and limit, e.g. file_types: "
            "{python: {extensions: [.py], limit: 10000}} written in "
            "block style"
        )
    types: list[FileType] = []
    for name, spec in raw.items():
        if not isinstance(spec, dict):
            return [], (
                f"design/routes.yaml file_types type {name!r} must be a "
                "mapping with extensions and an optional limit, got "
                f"{spec!r}"
            )
        unknown = [key for key in spec if key not in _FILE_TYPE_KEYS]
        if unknown:
            return [], (
                f"design/routes.yaml file_types type {name!r} names "
                f"unknown key(s): {', '.join(unknown)} — a type "
                "declares only extensions, limit, dupes, dupe_allow "
                "and band"
            )
        exts_raw = spec.get("extensions")
        if not isinstance(exts_raw, list) or not exts_raw:
            return [], (
                f"design/routes.yaml file_types type {name!r} must "
                "declare extensions as a list of one or more file "
                "extensions, e.g. extensions: [.py]"
            )
        exts: list[str] = []
        for entry in exts_raw:
            if not isinstance(entry, str) or not entry.strip().startswith("."):
                return [], (
                    f"design/routes.yaml file_types type {name!r} "
                    f"extension {entry!r} does not start with a dot — "
                    "extensions are written with their dot, e.g. .py"
                )
            ext = entry.strip().lower()
            if ext not in exts:
                exts.append(ext)
        limit_raw = spec.get("limit", FILE_CAP_BYTES)
        if isinstance(limit_raw, str) and limit_raw.strip().lstrip("-").isdigit():
            limit = int(limit_raw.strip())
        elif isinstance(limit_raw, int) and not isinstance(limit_raw, bool):
            limit = limit_raw
        else:
            return [], (
                f"design/routes.yaml file_types type {name!r} limit "
                f"{limit_raw!r} is not a number of bytes — write the "
                f"cap as a plain number, e.g. limit: {FILE_CAP_BYTES}"
            )
        if limit < 0:
            return [], (
                f"design/routes.yaml file_types type {name!r} limit "
                f"{limit} is negative — a cap is 0 bytes or more"
            )
        band: int | None = None
        if "band" in spec:
            band_raw = spec["band"]
            if isinstance(band_raw, str) and band_raw.strip().lstrip("-").isdigit():
                band = int(band_raw.strip())
            elif isinstance(band_raw, int) and not isinstance(band_raw, bool):
                band = band_raw
            else:
                return [], (
                    f"design/routes.yaml file_types type {name!r} band "
                    f"{band_raw!r} is not a number of bytes — write the "
                    "band floor as a plain number, e.g. band: 5000"
                )
            if band < 0:
                return [], (
                    f"design/routes.yaml file_types type {name!r} band "
                    f"{band} is negative — a band floor is 0 bytes or more"
                )
            if band >= limit:
                return [], (
                    f"design/routes.yaml file_types type {name!r} band "
                    f"{band} is at or over its limit {limit} — the band "
                    "is the range under the limit (files at or over the "
                    "band and under the limit are sweep pressure), so a "
                    "band floor at or over the limit names no files; "
                    "write a band under the limit or drop the band key "
                    "for the default, half the limit"
                )
        dupes_raw = spec.get("dupes")
        if dupes_raw is None:
            dupes = _default_dupe_scope(tuple(exts))
        elif isinstance(dupes_raw, str):
            word = dupes_raw.strip().lower()
            if word in DUPE_SCOPES:
                dupes = word
            elif word == "false":
                dupes = "off"
            elif word == "true":
                dupes = _default_dupe_scope(tuple(exts))
            else:
                return [], (
                    f"design/routes.yaml file_types type {name!r} "
                    f"dupes {dupes_raw!r} is not a scope — write "
                    "roots (a basename counts across the whole code "
                    "roots), package (it counts within one directory "
                    "only), off, or false for off"
                )
        else:
            return [], (
                f"design/routes.yaml file_types type {name!r} dupes "
                f"must be one word — roots, package or off — got "
                f"{dupes_raw!r}"
            )
        allow_raw = spec.get("dupe_allow", [])
        if not isinstance(allow_raw, list):
            return [], (
                f"design/routes.yaml file_types type {name!r} must "
                "declare dupe_allow as a list of basenames the dupe "
                "rule allows, e.g. dupe_allow: [converters.py]"
            )
        allow: list[str] = []
        for entry in allow_raw:
            if (
                not isinstance(entry, str)
                or not entry.strip()
                or "/" in entry
                or "\\" in entry
            ):
                return [], (
                    f"design/routes.yaml file_types type {name!r} "
                    f"dupe_allow entry {entry!r} is not a plain file "
                    "name — entries are basenames the dupe rule "
                    "allows, e.g. dupe_allow: [converters.py]"
                )
            base = entry.strip().lower()
            if base not in allow:
                allow.append(base)
        types.append(
            FileType(str(name), tuple(exts), limit, dupes, tuple(allow), band)
        )
    return types, ""
