"""``gameright doc prune``: automatic log pruning — the demo's `clean`, reborn.

Vira's decision (2026-12-07): clean is ported as automatic pruning by
TOTAL SIZE — measure ``_logs/`` as a whole, and when it exceeds the
budget delete the oldest runs first until it fits. The demo's weekly
``--new-week`` ritual (wipe every summary at week start) is gone, as
are its age-based raw-log rules.

Placement (Vira's ruling, 2026-12-07, revising this command's first
landing): prune lives in the DOC group, not look. Look is the
read-only group; doc is the repo's writing group — the home of
``gameright doc patch`` — and a command that deletes belongs with the
writers. It still works on the session/log surface: the run-log
layout parsing (index rows, stamps, the legacy fallback) is shared
with ``gameright look summary`` from ``gameright.core.session``, not duplicated,
and summary remains the read side of the same logs.

Safety is the design centre, because this command deletes:
- The default mode is a dry-run report; deletion needs --apply.
- Nothing outside <root>/_logs/ is ever touched: _logs itself must
  not be a symlink and must resolve inside the root, symlinked files
  are never candidates, and every file is re-checked against its job
  folder before it is unlinked.
- Each job's newest run is always kept, so `gameright look summary` always
  has something to read; legacy summary.txt files are kept too.
- index.txt is never deleted; after a prune it is rewritten keeping
  only the rows whose summary file still exists (comments and blank
  lines preserved), which is exactly the contract the summary
  command's index parsing already tolerates.

The builder is pure (tree in, lines out) like the other builders;
the handler is a thin registry adapter. A missing root or a tree
with no _logs/ degrades to plain-words INFO with exit 0.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

from gameright.core.found import Found, _missing_root, _rel, _root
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


def build_prune(root: Path, *, max_bytes: int, apply: bool) -> Found:
    """Prune (or, dry-run, plan the pruning of) ``root``'s _logs/."""
    if not root.is_dir():
        return _missing_root(root, "log pruning")
    logs = root / "_logs"
    if not logs.is_dir():
        return Found(
            lines=[
                f"No _logs folder under {root}.",
                "Run logs live in a tree's _logs/<job>/ folders; this tree "
                "has none, so there is nothing to prune.",
                "Pass --root with a tree that carries run logs (a game repo does).",
            ],
            fields={"mode": "applied" if apply else "dry-run", "deleted": 0},
        )
    if logs.is_symlink() or not logs.resolve().is_relative_to(root.resolve()):
        return Found(
            lines=[
                f"Refused: {_rel(root, logs)} is a symbolic link or resolves "
                "outside the root.",
                "Pruning only ever deletes inside a real _logs/ folder under "
                "the given root; a linked one is left exactly as it is.",
            ],
            fields={"mode": "applied" if apply else "dry-run", "deleted": 0},
        )

    job_dirs = sorted(
        (entry for entry in logs.iterdir() if entry.is_dir() and not entry.is_symlink()),
        key=lambda p: p.name,
    )
    total = _logs_total(logs)
    header = [
        "# prune: run logs",
        f"root: {root}",
        f"budget: {_human(max_bytes)} ({max_bytes} bytes); "
        f"current _logs total: {_human(total)} ({total} bytes) "
        f"across {len(job_dirs)} job folder(s)",
        "mode: applied — files below were deleted"
        if apply
        else "mode: dry-run — nothing is deleted (pass --apply to delete)",
    ]
    fields: dict = {
        "mode": "applied" if apply else "dry-run",
        "budget_bytes": max_bytes,
        "before_bytes": total,
        "jobs": len(job_dirs),
    }
    if total <= max_bytes:
        return Found(
            lines=header
            + ["Nothing to prune: _logs/ is already under the budget."],
            fields={**fields, "after_bytes": total, "deleted": 0, "runs": 0, "freed_bytes": 0},
        )

    # Candidates: every run except each job's newest, oldest first.
    candidates: list[_Run] = []
    kept_runs = 0
    for job_dir in job_dirs:
        runs = _job_runs(job_dir)
        if runs:
            kept_runs += 1
            candidates.extend(runs[1:])
    candidates.sort(key=lambda run: (run.key[:15], run.key, run.job_dir.name))

    planned: list[_Run] = []
    remaining = total
    for run in candidates:
        if remaining <= max_bytes:
            break
        planned.append(run)
        remaining -= run.size
    planned_files = [path for run in planned for path in run.files]
    freed = total - remaining

    if not planned:
        return Found(
            lines=header
            + [
                "Nothing to prune: _logs/ is over the budget, but every byte "
                "of it is in kept newest runs, legacy summaries, or files "
                "that are not run logs — pruning deletes none of those.",
            ],
            fields={**fields, "after_bytes": total, "deleted": 0, "runs": 0, "freed_bytes": 0},
        )

    verb = "deleted" if apply else "would delete"
    lines = header + [f"{verb} (oldest runs first; each job's newest run is always kept):"]
    for path in planned_files[:MAX_LISTED_FILES]:
        lines.append(
            f"  {_rel(root, path)} bytes={path.stat().st_size} age={_age(path)}"
        )
    if len(planned_files) > MAX_LISTED_FILES:
        lines.append(
            f"  ... and {len(planned_files) - MAX_LISTED_FILES} more file(s)"
        )
    lines.append(
        f"files: {len(planned_files)} in {len(planned)} run(s); "
        f"{'freed' if apply else 'would free'}: {_human(freed)} ({freed} bytes); "
        f"_logs after: {_human(remaining)} ({remaining} bytes)"
    )
    lines.append(
        f"kept: the newest run of every job ({kept_runs} job(s) with runs), "
        "every index.txt (rewritten to match what remains), and legacy "
        "summary.txt files."
    )
    if remaining > max_bytes:
        lines.append(
            "Still over the budget after deleting every deletable run: the "
            "remaining bulk is kept newest runs or files that are not run "
            "logs, which pruning never deletes."
        )

    if apply:
        logs_resolved = logs.resolve()
        touched_jobs: list[Path] = []
        for run in planned:
            job_resolved = run.job_dir.resolve()
            if not job_resolved.is_relative_to(logs_resolved):
                continue
            for path in run.files:
                if path.is_symlink() or path.resolve().parent != job_resolved:
                    continue
                path.unlink(missing_ok=True)
            if run.job_dir not in touched_jobs:
                touched_jobs.append(run.job_dir)
        for job_dir in touched_jobs:
            _rewrite_index(job_dir)

    return Found(
        lines=lines,
        status="PASS",
        fields={
            **fields,
            "after_bytes": remaining,
            "deleted": len(planned_files),
            "runs": len(planned),
            "freed_bytes": freed,
        },
    )


# --------------------------------------------------------------------------
# handler — thin registry adapter
# --------------------------------------------------------------------------


def prune(ctx) -> tuple[str, dict]:
    raw_mb = getattr(ctx.args, "max_mb", None)
    max_mb = DEFAULT_MAX_MB if raw_mb is None else int(raw_mb)
    if max_mb < 0:
        # A negative budget was silently clamped to 0 — the same
        # prune a deliberate --max-mb 0 gives, with no word that the
        # value was out of range. Refuse it like the other negative
        # numeric options.
        ctx.out.line(
            f"Bad --max-mb: {max_mb} is negative. The budget is a size "
            "in megabytes, 0 or more; nothing was pruned."
        )
        return "FAIL", {
            "mode": "applied" if bool(getattr(ctx.args, "apply", False)) else "dry-run",
            "deleted": 0,
            "error": "negative-max-mb",
        }
    found = build_prune(
        _root(ctx),
        max_bytes=max_mb * 1024 * 1024,
        apply=bool(getattr(ctx.args, "apply", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
