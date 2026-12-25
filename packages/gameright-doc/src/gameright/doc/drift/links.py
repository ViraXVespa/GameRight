from __future__ import annotations
import posixpath
from pathlib import Path
from urllib.parse import unquote
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk
from .statements import _LINK_RE, _SCHEME_RE, _glob_files, _read_lines


def _tracked_files(root: Path) -> set[str]:
    """Every tracked path, root-relative and posix — the set a link
    can actually land on. Falls back to the files on disk when git
    cannot answer (an exported tree still gets guarded)."""
    code, out, _err = _git(root, "ls-files", timeout=30)
    if code == 0 and out.strip():
        return {line.strip() for line in out.splitlines() if line.strip()}
    tracked: set[str] = set()
    for dirpath, filenames in _walk(root):
        for filename in filenames:
            tracked.add((dirpath / filename).relative_to(root).as_posix())
    return tracked


def _check_links(root: Path, cls: dict, problems: list[str]) -> tuple[int, list[str]]:
    """Relative Markdown links must resolve to tracked files."""
    name = cls["name"]
    tracked = _tracked_files(root)
    files: list[str] = []
    for glob in cls["files"]:
        files.extend(_glob_files(root, str(glob)))
    read = 0
    for rel in sorted(set(files)):
        lines = _read_lines(root, rel)
        if lines is None:
            continue
        for lineno, line in enumerate(lines, 1):
            for raw in _LINK_RE.findall(line):
                target = raw.strip().strip("<>").split(" ")[0].split("\t")[0]
                target = target.split("#")[0].split("?")[0]
                if not target or _SCHEME_RE.match(target) or target.startswith("//"):
                    continue
                read += 1
                resolved = posixpath.normpath(
                    posixpath.join(posixpath.dirname(rel), unquote(target)))
                if resolved in tracked or any(
                        t.startswith(resolved + "/") for t in tracked):
                    continue
                problems.append(
                    f"class {name!r}: {rel}:{lineno}: link ({raw.strip()}) "
                    f"resolves to {resolved}, which is not a tracked file")
    return read, [
        f"class {name!r} (links): {read} relative link(s) in "
        f"{len(set(files))} file(s) resolve to tracked files"]
