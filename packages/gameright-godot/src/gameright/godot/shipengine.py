"""Ship's Godot version and pinned-engine resolution.

Godot 4.8's ``--version`` is two-part (``4.8.stable.official.<hash>``);
4.7.2 stays three-part (``4.7.2.stable.official.<hash>``). Export
templates live in the folder named by the numeric fields plus the
channel (``4.8.stable``, ``4.7.2.stable``).

A machine with two pinned installs must not take the lexical-first
pin: ``Godot_v4.7.2`` sorts ahead of ``Godot_v4.8``. The tree's
``project.godot`` ``config/features`` version is the authority;
with none declared, the newer pin wins. 4.7.2 is reached when the
tree names it (or an explicit binary is passed), not by sort order.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from gameright.core.deps import find_program

_FEATURES = re.compile(r"(?m)^config/features\s*=\s*(.*)$")
_FEATURE_VERSION = re.compile(r'"(\d+\.\d+(?:\.\d+)?)"')
_PIN_VERSION = re.compile(r"Godot_v(\d+(?:\.\d+)*)", re.IGNORECASE)


def parse_templates_version(text: str) -> tuple[str, str]:
    """(templates folder, problem) from one ``--version`` line.

    Three-part ``4.7.2.stable...`` keeps its four-field folder.
    Two-part ``4.8.stable...`` keeps its three-field folder.
    Anything else is unreadable, in the same words as before.
    """
    line = text.strip()
    fields = line.split(".")
    if len(fields) < 3 or not fields[0].isdigit() or not fields[1].isdigit():
        return "", f"unreadable Godot version string: {line!r}"
    if fields[2].isdigit():
        if len(fields) < 4 or not fields[3]:
            return "", f"unreadable Godot version string: {line!r}"
        return ".".join(fields[:4]), ""
    if not fields[2]:
        return "", f"unreadable Godot version string: {line!r}"
    return ".".join(fields[:3]), ""


def version_line(exe: Path) -> tuple[int, str]:
    """(exit code, last output line) of ``exe --version``."""
    try:
        proc = subprocess.run(
            [str(exe), "--version"],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        return 124, "timed out after 60s"
    except OSError as exc:
        return 126, str(exc)
    tail = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, (tail[-1] if tail else "")


def templates_version(exe: Path) -> tuple[str, str]:
    """(templates folder version, problem) for a Godot binary."""
    code, tail = version_line(exe)
    if code != 0:
        return "", f"the Godot binary at {exe} did not answer --version"
    return parse_templates_version(tail)


def export_templates_dir(version: str) -> Path:
    """Where the editor reads export templates for a version, per OS."""
    if sys.platform == "darwin":
        return (
            Path.home()
            / "Library"
            / "Application Support"
            / "Godot"
            / "export_templates"
            / version
        )
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
        return base / "Godot" / "export_templates" / version
    data_home = Path(
        os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    )
    return data_home / "godot" / "export_templates" / version


def templates_problem(exe: Path) -> tuple[str, str]:
    """(version, problem): problem is "" when the export templates
    for the binary's version are installed."""
    version, problem = templates_version(exe)
    if problem:
        return "", problem
    folder = export_templates_dir(version)
    if not (folder / "version.txt").is_file():
        return version, (
            f"export templates for Godot {version} are not installed "
            f"(looked in {folder}): they are a separate download from "
            "the editor, the same release as the binary — install "
            "them before exporting"
        )
    return version, ""


def numeric_version(text: str) -> str:
    """The leading numeric fields of a version or templates folder."""
    parts: list[str] = []
    for piece in text.split("."):
        if not piece.isdigit():
            break
        parts.append(piece)
    return ".".join(parts)


def _parts(text: str) -> tuple[int, ...]:
    raw = numeric_version(text)
    if not raw:
        return ()
    return tuple(int(piece) for piece in raw.split("."))


def same_engine(resolved: str, declared: str) -> bool:
    """True when one version is the other, or a patch under it.

    ``config/features`` names the minor (``4.8``, ``4.7``). A
    three-part binary ``4.7.2`` is that ``4.7`` tree's engine.
    """
    have, want = _parts(resolved), _parts(declared)
    if not have or not want:
        return False
    width = min(len(have), len(want))
    return have[:width] == want[:width]


def declared_feature(root: Path | None) -> str:
    """The engine version ``project.godot`` names, or ""."""
    if root is None:
        return ""
    project = Path(root) / "project.godot"
    if not project.is_file():
        return ""
    try:
        text = project.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    line = _FEATURES.search(text)
    if line is None:
        return ""
    found = _FEATURE_VERSION.findall(line.group(1))
    return found[0] if found else ""


def order_pinned_godot(paths: list[str], declared: str) -> list[str]:
    """Pins matching ``declared`` first; otherwise newer numeric first.

    Lexical order is the defect: ``4.7.2`` sorts before ``4.8``.
    """

    def key(path: str) -> tuple:
        match = _PIN_VERSION.search(Path(path).name)
        ver = match.group(1) if match else ""
        rank = 0 if declared and ver and same_engine(ver, declared) else 1
        return (rank, tuple(-part for part in _parts(ver)), path)

    return sorted(paths, key=key)


def find_ship_godot(
    explicit: str | None,
    root: Path | None = None,
    *,
    home: Path | None = None,
    environ=None,
    which=None,
    exists=None,
) -> Path | None:
    """``find_program("godot")`` with the pin glob ordered for ship.

    Explicit path, then ``$GODOT_BIN``, then PATH, then the ordered
    pins — an explicit binary is never replaced by a pin.
    """
    declared = declared_feature(root)

    def glob_home(pattern: str) -> list[str]:
        base = Path.home() if home is None else Path(home)
        matches = [str(path) for path in base.glob(pattern)]
        return order_pinned_godot(matches, declared)

    return find_program(
        "godot",
        explicit,
        environ=environ,
        which=which,
        exists=exists,
        glob_home=glob_home,
        home=home,
    )


def engine_face(
    root: Path, exe: Path, version: str | None
) -> tuple[str, str, dict]:
    """(problem, note, fields) comparing the binary to the declaration.

    Both strings are empty when the tree names no engine. ``version``
    is the templates folder already read, or None to read ``--version``
    here. A mismatch is a problem, never a quiet pass.
    """
    declared = declared_feature(root)
    if not declared:
        return "", "", {}
    if version is None:
        version, problem = templates_version(exe)
        if problem:
            version = ""
    resolved = numeric_version(version) if version else ""
    fields = {"declared_engine": declared}
    if resolved:
        fields["engine"] = resolved
    if not resolved:
        return (
            f"the tree declares engine {declared} (project.godot "
            f"config/features) but {exe} produced no readable version "
            "to compare with it",
            "",
            fields,
        )
    if not same_engine(resolved, declared):
        return (
            f"resolved Godot {resolved} ({exe}) does not match the "
            f"tree's declared engine {declared} (project.godot "
            "config/features); this check will not pass a reading "
            "taken on the other engine",
            "",
            fields,
        )
    return (
        "",
        f"engine: resolved {resolved} matches the tree's declared "
        f"{declared} (project.godot config/features)",
        fields,
    )
