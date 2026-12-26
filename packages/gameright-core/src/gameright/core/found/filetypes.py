from __future__ import annotations
from typing import NamedTuple
from .routesread import _content_line
from .routes import _yaml_scalar


# --------------------------------------------------------------------------
# file types — the project's declared cap-checked file types
# --------------------------------------------------------------------------

# The default cap for one file type, in bytes (issue #101, Vira's
# call): 10 KB is the default limit for any type, not a special case
# for one language — the same floor the Godot script-cap started from.
FILE_CAP_BYTES = 10_000


# The default type set, in order: (name, extensions). A tree that
# declares no file_types is capped on these; declaring the section
# replaces the set wholesale.
DEFAULT_FILE_TYPES = (
    ("python", (".py",)),
    ("gdscript", (".gd",)),
)


# The duplicate-basename scopes a type's dupe rule can take
# (issue #165): "roots" counts a basename across the type's whole
# code-root set, "package" counts it within one directory only,
# "off" does not check dupes for the type at all.
DUPE_SCOPES = ("roots", "package", "off")


class FileType(NamedTuple):
    """One cap-checked file type: its name, its extensions, its
    byte limit, its duplicate-basename scope (one of DUPE_SCOPES),
    the basenames its dupe rule allows anyway, and its sweep-band
    floor — the size at which a file under the limit becomes
    sweep pressure (the demo's second tier, issue #278). None
    means undeclared: the band floor derives from the limit at
    check time (half of it), so a limit override moves the band
    with it; a declared band is an absolute byte count and stays
    where the tree put it."""

    name: str
    extensions: tuple[str, ...]
    limit: int
    dupes: str = "roots"
    dupe_allow: tuple[str, ...] = ()
    band: int | None = None


def band_floor(entry: FileType) -> int:
    """The sweep-band floor for one file type: its declared band,
    or half its (effective) limit when it declares none."""
    return entry.band if entry.band is not None else entry.limit // 2


def _default_dupe_scope(exts: tuple[str, ...]) -> str:
    """The dupe scope a type gets when it declares none.

    The right scope is a fact about how the language resolves
    names, so it follows the type's extensions. GDScript
    registers ``class_name`` values project-wide, so two
    same-named scripts anywhere in the roots are one hazard:
    "roots". Python resolves modules by dotted path —
    ``attr.converters`` and ``attrs.converters`` are different
    modules — so a basename can only collide inside one
    directory: "package". Any other type keeps "roots", the
    conservative scope the check shipped with; a mixed type
    carrying .gd takes "roots" too, the name-global language
    governing the default.
    """
    if ".gd" in exts:
        return "roots"
    if ".py" in exts:
        return "package"
    return "roots"


def default_file_types() -> list[FileType]:
    """The default type set as FileType rows."""
    return [
        FileType(name, tuple(exts), FILE_CAP_BYTES, _default_dupe_scope(tuple(exts)))
        for name, exts in DEFAULT_FILE_TYPES
    ]


_FILE_TYPE_KEYS = ("extensions", "limit", "dupes", "dupe_allow", "band")


def _duplicate_section_names(text: str, section: str) -> list[str]:
    """Entry names declared twice in one top-level section, or [].

    parse_routes builds a mapping, so a repeated entry name silently
    overwrites its first declaration — the one shape the parser
    cannot report. This scan reads the section's own lines: the
    entry names are the keys at the section's shallowest indent."""
    names: list[str] = []
    in_section = False
    section_indent = 0
    entry_indent: int | None = None
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        if stripped == "-" or stripped.startswith("- "):
            continue
        key, sep, _value = stripped.partition(":")
        if not sep:
            continue
        if not in_section:
            if indent == 0 and _yaml_scalar(key) == section:
                in_section = True
                section_indent = indent
            continue
        if indent <= section_indent:
            break
        if entry_indent is None:
            entry_indent = indent
        if indent == entry_indent:
            names.append(_yaml_scalar(key))
    seen: set[str] = set()
    dupes: list[str] = []
    for name in names:
        if name in seen and name not in dupes:
            dupes.append(name)
        seen.add(name)
    return dupes


def _duplicate_file_type_names(text: str) -> list[str]:
    """Type names declared twice in the file_types section, or []."""
    return _duplicate_section_names(text, "file_types")
