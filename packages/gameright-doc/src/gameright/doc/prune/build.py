from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _rel, _root
from .runs import DEFAULT_MAX_MB, MAX_LISTED_FILES, _Run, _age, _human, _job_runs, _logs_total, _rewrite_index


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
