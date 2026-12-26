from __future__ import annotations
import re
from pathlib import Path
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from .headings import PYPROJECT_REL, _INIT_VERSION_RE, _PIN_RE, _PYPROJECT_VERSION_RE


def discover_version_files(root: Path) -> list[Path]:
    """Every file in the tree that carries the unified version.

    Discovery-based, not a hard-coded list: the root ``pyproject.toml``
    and every ``packages/*/pyproject.toml`` with a static ``version``,
    plus every ``__init__.py`` under a ``src/`` tree that assigns
    ``__version__``. The unified version line is only real if the
    stamper's reach grows (and shrinks) with the tree — packages the
    split adds, renames, or folds away are covered automatically,
    with no path list to remember to update.
    """
    found: list[Path] = []
    pyprojects = [root / PYPROJECT_REL]
    packages = root / "packages"
    if packages.is_dir():
        pyprojects += sorted(packages.glob("*/pyproject.toml"))
    for pyproject in pyprojects:
        if pyproject.is_file() and _carries_version(pyproject, _PYPROJECT_VERSION_RE):
            found.append(pyproject)
    src_roots = [root / "src"]
    if packages.is_dir():
        src_roots += sorted(packages.glob("*/src"))
    for src in src_roots:
        if src.is_dir():
            for init in sorted(src.rglob("__init__.py")):
                if _carries_version(init, _INIT_VERSION_RE):
                    found.append(init)
    return found


def _carries_version(path: Path, pattern: re.Pattern) -> bool:
    """True when ``path`` reads as UTF-8 and matches the version pattern.

    A file that cannot be read as UTF-8 cannot be shown to carry the
    version, so discovery passes it by — the lockstep read reports it
    as carrying nothing, and the desync surfaces there instead of as
    a traceback mid-release."""
    try:
        return bool(pattern.search(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError):
        return False


def read_version_file(path: Path) -> Version | None:
    """The version a version file currently carries, if it carries one.

    A file that cannot be read as UTF-8 carries nothing readable, so
    it reports None — the lockstep posture: a desync surfaces as a
    disagreement, never as a traceback."""
    pattern = _INIT_VERSION_RE if path.name == "__init__.py" else _PYPROJECT_VERSION_RE
    try:
        match = pattern.search(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return parse_version(match.group(2)) if match else None


def metapackage_pins(root: Path) -> dict[str, Version | None]:
    """The root metapackage's exact pins: dist name -> pinned version.

    The metapackage is a pure dependency list over the toolset
    distributions at the unified version (exact ``==`` pins — matched
    versions are the supported configuration). The pins are part of
    the version line: the stamper rewrites them at release time, and
    the lockstep check below folds them in under
    ``pyproject.toml#<dist>`` keys.
    """
    pyproject = root / PYPROJECT_REL
    if not pyproject.is_file():
        return {}
    try:
        text = pyproject.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    return {
        match.group(2): parse_version(match.group(3))
        for match in _PIN_RE.finditer(text)
    }


def version_lockstep(root: Path) -> dict[str, Version | None]:
    """Every discovered version file (repo-relative) and its version.

    The lockstep test asserts the values all agree; a file the
    discovery finds but cannot read reports None, which disagrees
    with everything — a desync surfaces as a test failure, never as
    silent drift. The root metapackage's exact pins ride along under
    ``pyproject.toml#<dist>`` keys: a pin left behind by a release is
    the same desync as a stale version string.
    """
    lockstep = {
        path.relative_to(root).as_posix(): read_version_file(path)
        for path in discover_version_files(root)
    }
    for name, pinned in metapackage_pins(root).items():
        lockstep[f"{PYPROJECT_REL}#{name}"] = pinned
    return lockstep


def _stamp_version_files(root: Path, version: Version) -> None:
    """Write the released version into every discovered version file.

    This is the one place tooling writes a version, and it happens inside
    the release PR — reviewed like any other change — never after a merge.
    """
    for path in discover_version_files(root):
        pattern = (
            _INIT_VERSION_RE if path.name == "__init__.py" else _PYPROJECT_VERSION_RE
        )
        text = pattern.sub(rf"\g<1>{version}\g<3>", path.read_text(encoding="utf-8"))
        if path == root / PYPROJECT_REL:
            # The metapackage's exact pins are version carriers too:
            # a release that stamps the dists but not the pins would
            # publish an umbrella pointing at the previous line.
            text = _PIN_RE.sub(rf"\g<1>{version}\g<4>", text)
        path.write_text(text, encoding="utf-8")
