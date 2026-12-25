from __future__ import annotations
import os
import re
import time
from pathlib import Path
from gameright.core.session import INDEX_NAME, LEGACY_NAME, _index_rows


# Default total-size budget for a tree's _logs/: generous headroom for
# run summaries (the sanctioned reads are ≤8 KB) while stopping the
# slow creep the audit measured in the demo (264 MB across 351 files).
DEFAULT_MAX_MB = 100


MAX_LISTED_FILES = 12


_RUN_KEY_RE = re.compile(r"^(\d{8}-\d{6}(?:\+\d+)?)-")


def _human(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def _age(path: Path) -> str:
    seconds = max(0, int(time.time() - path.stat().st_mtime))
    if seconds >= 86400:
        return f"{seconds // 86400}d{seconds % 86400 // 3600}h"
    if seconds >= 3600:
        return f"{seconds // 3600}h{seconds % 3600 // 60}m"
    return f"{seconds // 60}m"


def _run_key(name: str) -> str:
    match = _RUN_KEY_RE.match(name)
    return match.group(1) if match else ""


class _Run:
    """One run in a job folder: its stamped files, oldest-key orderable."""

    def __init__(self, job_dir: Path, key: str) -> None:
        self.job_dir = job_dir
        self.key = key
        self.files: list[Path] = []

    @property
    def size(self) -> int:
        return sum(path.stat().st_size for path in self.files)


def _job_runs(job_dir: Path) -> list[_Run]:
    """A job folder's runs, newest first (index order when indexed).

    A run is every stamped file sharing one stamp key — the summary
    plus any same-stamp companions. index.txt and the legacy
    summary.txt are not runs and are never returned here.
    """
    groups: dict[str, _Run] = {}
    for entry in sorted(job_dir.iterdir(), key=lambda p: p.name):
        if not entry.is_file() or entry.is_symlink():
            continue
        if entry.name in (INDEX_NAME, LEGACY_NAME):
            continue
        key = _run_key(entry.name)
        if not key:
            continue
        groups.setdefault(key, _Run(job_dir, key)).files.append(entry)
    if not groups:
        return []
    rows = _index_rows(job_dir)
    indexed: list[str] = []
    for _stamp, _status, filename, _note in rows:
        key = _run_key(filename)
        if key and key in groups and key not in indexed:
            indexed.append(key)
    rest = sorted((k for k in groups if k not in indexed), reverse=True)
    order = indexed + rest
    return [groups[key] for key in order]


def _logs_total(logs: Path) -> int:
    """Total bytes of every real file under _logs/ (links not followed)."""
    total = 0
    for dirpath, dirnames, filenames in os.walk(logs, followlinks=False):
        dirnames[:] = [
            d for d in dirnames if not (Path(dirpath) / d).is_symlink()
        ]
        for name in filenames:
            try:
                total += (Path(dirpath) / name).lstat().st_size
            except OSError:
                continue
    return total


def _rewrite_index(job_dir: Path) -> None:
    """Drop index rows whose summary file is gone; keep the rest as-is."""
    index = job_dir / INDEX_NAME
    if not index.is_file():
        return
    try:
        lines = index.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return
    kept: list[str] = []
    changed = False
    for line in lines:
        if line.startswith("#") or not line.strip():
            kept.append(line)
            continue
        cells = line.split("\t")
        filename = cells[2] if len(cells) > 2 else ""
        if filename and (job_dir / filename).is_file():
            kept.append(line)
        else:
            changed = True
    if changed:
        index.write_text("\n".join(kept) + "\n", encoding="utf-8")
