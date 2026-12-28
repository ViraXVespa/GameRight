"""The retirement verifier's shared surfaces (issue #1047).

The two evidence slices a run gathers once and every
candidate is judged against: the process table (read from
``/proc`` where it stands, contamination-controlled — this
process and its ancestors are skipped, so a verifier run
never counts itself — from the operating system's own
process calls on macOS and Windows, or from a table the caller supplies,
which is the route on platforms with no readable table),
and consumer references by grep over the surfaces the
caller names.

The consumer stated forms are the house instance's,
proven in the Cutter desk's library cleanup: config files
must name the directory path-shaped (a bare word in code
prose is not a consumer), records (.md) match by word
boundary, a generated catalogue (INDEX.md / INDEX.json)
names every entry by construction and is never a consumer,
a candidate's own files are never its own consumer, and
third-party trees (site-packages, venvs) are never house
consumers.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path


CONFIG_EXTS = (".py", ".sh", ".ps1", ".yaml", ".yml", ".toml",
               ".cfg", ".ini", ".md")


def _abs(path: Path) -> Path:
    return Path(os.path.abspath(path))


# --- the process table

def read_process_table(
    supplied: Path | None = None,
) -> list[tuple[int, str, str]] | None:
    """(pid, cwd, command line) rows, or None when no table
    can be read on this platform and no table is supplied. A supplied table is TSV, one
    ``pid<TAB>cwd<TAB>command line`` row per process;
    malformed rows are skipped."""
    if supplied is not None:
        rows = []
        for line in supplied.read_text(
                encoding="utf-8", errors="replace").splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3 and parts[0].isdigit():
                rows.append((int(parts[0]), parts[1], parts[2]))
        return rows
    if not os.path.isdir("/proc"):
        return _native_rows()
    skip = _self_and_ancestors()
    rows = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit() or int(entry) in skip:
            continue
        cwd = ""
        try:
            cwd = os.readlink(f"/proc/{entry}/cwd")
        except OSError:
            pass
        cmdline = ""
        try:
            raw = Path(f"/proc/{entry}/cmdline").read_bytes()
            cmdline = raw.decode("utf-8", "replace").replace(
                "\x00", " ").strip()
        except OSError:
            pass
        rows.append((int(entry), cwd, cmdline))
    return rows


def table_source() -> str:
    """The name of the table ``read_process_table`` reads here."""
    if os.path.isdir("/proc"):
        return "/proc"
    return {"darwin": "libproc", "win32": "the Windows process list"}.get(sys.platform, "none")


def _native_rows() -> list[tuple[int, str, str]] | None:
    from . import retireprocs

    reader = {"darwin": retireprocs.macos_rows, "win32": retireprocs.windows_rows}.get(sys.platform)
    if reader is None:
        return None
    try:
        rows = reader()
    except (OSError, AttributeError, ValueError):
        return None
    if not rows:
        return None
    parents = {pid: parent for pid, parent, _, _ in rows}
    skip: set[int] = set()
    pid = os.getpid()
    while pid > 1 and pid not in skip:
        skip.add(pid)
        pid = parents.get(pid, 0)
    return [(pid, cwd, cmd) for pid, _, cwd, cmd in rows if pid not in skip]


def _self_and_ancestors() -> set[int]:
    skip: set[int] = set()
    pid = os.getpid()
    while pid and pid > 1 and pid not in skip:
        skip.add(pid)
        try:
            stat = Path(f"/proc/{pid}/stat").read_text()
            pid = int(stat.rsplit(") ", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            break
    return skip


def process_refs(
    rows: list[tuple[int, str, str]], path: str,
) -> list[int]:
    """Pids whose working directory is the candidate or
    inside it, or whose command line names a path at or
    under it."""
    if os.name == "nt":
        return _windows_refs(rows, path)
    forms = {path, os.path.realpath(path)}
    pids: set[int] = set()
    for pid, cwd, cmdline in rows:
        tokens = [cwd] + [t.strip("\"'") for t in cmdline.split()]
        if any(t == f or t.startswith(f + os.sep) for t in tokens if t for f in forms):
            pids.add(pid)
    return sorted(pids)


def _windows_refs(rows: list[tuple[int, str, str]], path: str) -> list[int]:
    """Windows paths ignore case and may hold spaces, so the
    candidate is looked for whole in the command line."""
    base = os.path.normcase(path)
    prefix = base.rstrip("\\") + "\\"
    named = re.compile(r"(?:^|[\s\"'=])" + re.escape(base) + r"(?=$|[\\\s\"'])")
    pids: set[int] = set()
    for pid, cwd, cmdline in rows:
        here = os.path.normcase(cwd) if cwd else ""
        if here == base or here.startswith(prefix) or named.search(cmdline.lower().replace("/", "\\")):
            pids.add(pid)
    return sorted(pids)


# --- consumer references ------------------------------------------------

_WORD = r"(?<![A-Za-z0-9_.\-]){name}(?![A-Za-z0-9_\-])"
_PATH = (r"(?:/|\\|[\"'](?:~|\$HOME)?/[^\"'\n]*?/){name}"
         r"(?![A-Za-z0-9_\-])|[\"']{name}(?:[\"'](?!\s*:)|/|\\)")


def consumer_refs(
    names: list[str], roots: list[Path],
    candidates: list[Path],
) -> dict[str, tuple[list[str], list[str]]]:
    """name -> (config refs, record refs) over the named
    surfaces. Files under a candidate are never that
    candidate's consumer; third-party trees (site-packages,
    venvs) are never house consumers; generated catalogues
    are skipped by name."""
    cand = [str(_abs(c)) + os.sep for c in candidates]
    files: list[Path] = []
    for root in roots:
        for dirpath, dirs, fnames in os.walk(root):
            # Pruned at the directory, not the file: the
            # trees the file rule below already excludes
            # wholesale (third-party and venv content is
            # never a house consumer) are not descended into
            # either — the same stated form, paid once.
            dirs[:] = [d for d in dirs
                       if d not in ("site-packages", "venv",
                                    ".venv", "__pycache__")]
            for fn in fnames:
                if not fn.endswith(CONFIG_EXTS):
                    continue
                if fn in ("INDEX.md", "INDEX.json"):
                    continue
                p = Path(dirpath) / fn
                if any(str(p).startswith(c) for c in cand):
                    continue
                files.append(p)
    word = {n: re.compile(_WORD.format(name=re.escape(n)))
            for n in names}
    pathp = {n: re.compile(_PATH.format(name=re.escape(n)))
             for n in names}
    out: dict[str, tuple[list[str], list[str]]] = {
        n: ([], []) for n in names}
    for p in files:
        try:
            if p.stat().st_size > 2_000_000:
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        is_record = p.suffix == ".md"
        for n in names:
            if n not in text:
                continue  # no substring, no boundary hit — proven cheap
            hit = (word[n].search(text) if is_record
                   else pathp[n].search(text))
            if hit:
                out[n][1 if is_record else 0].append(str(p))
    return out
