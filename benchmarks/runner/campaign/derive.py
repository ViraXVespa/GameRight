from __future__ import annotations
from datetime import date as date_cls
from pathlib import Path
import runner as _runner
from .cellderive import _derive_cells
from .isolation import _golden_hashes, _unique_hashes
from .canaries import _load_canaries, _preflight_summary
from .cells import expand_cells


def _undeclared_trees(staged_root: Path, runs_root: Path,
                      declared_paths: set) -> list[str]:
    """Anything under the subject's runs root the declaration
    does not name, listed by path and never classed."""
# Undeclared trees: anything under the subject's runs root the
    # declaration does not name — parked attempts, extra
    # replicates, undeclared arms — listed by path, never classed.
    undeclared = []
    listed_dirs = []
    if runs_root.is_dir():
        for path in sorted(runs_root.rglob("*")):
            rel = path.relative_to(staged_root).as_posix()
            # A declared tree, anything inside it, and the
            # directories above it are the campaign's own shape.
            if any(rel == p or rel.startswith(p + "/")
                   or p.startswith(rel + "/")
                   for p in declared_paths):
                continue
            # The contents of an undeclared tree ride under its
            # own listing — the tree is named, not its every file.
            if any(rel.startswith(d + "/") for d in listed_dirs):
                continue
            # A deposit beside a declared or already-listed tree
            # is part of that tree's record, not a separate entry.
            if path.is_file() and path.name.endswith(
                    (".usage.json", ".check-env.json")):
                owner = (path.parent / path.name.split(".")[0])
                owner_rel = owner.relative_to(staged_root).as_posix()
                if owner_rel in declared_paths \
                        or owner_rel in undeclared:
                    continue
            undeclared.append(rel)
            if path.is_dir():
                listed_dirs.append(rel)
    return undeclared


def derive(staged_root: Path, declaration: dict, notes: dict,
           verdicts: dict, record: bool, rows_path: Path,
           work_root: Path | None = None) -> dict:
    """The derivation itself: read the staged root against the
    declaration and compose the campaign-state record. Rows are
    appended (through recordadd) only when `record` is set."""
    subject = declaration["subject"]
    cells = expand_cells(declaration)
    runs_root = staged_root / "runs" / subject
    if work_root is None:
        work_root = _runner.default_work_root()
    # The contamination verdict's evidence, read once for the
    # whole derivation: the subject's goldens (the starting
    # snapshots the finished trees are checked against) and the
    # planted canary set.
    goldens = _golden_hashes(work_root, subject)
    unique = _unique_hashes(goldens)
    canaries, canary_error = _load_canaries(staged_root)
    out_cells, gaps, counts, declared_paths = _derive_cells(
        cells, staged_root, runs_root, declaration, notes, verdicts,
        record, rows_path, goldens, unique, canaries, canary_error)
    undeclared = _undeclared_trees(staged_root, runs_root, declared_paths)
    other_subjects = []
    runs_dir = staged_root / "runs"
    if runs_dir.is_dir():
        other_subjects = sorted(
            p.name for p in runs_dir.iterdir()
            if p.is_dir() and p.name != subject)
    return {
        "kind": "campaign-state",
        "version": 1,
        "subject": subject,
        "gameright_version": declaration["gameright_version"],
        "staged_root": str(staged_root),
        "work_root": str(work_root),
        "preflight": _preflight_summary(staged_root),
        "date": declaration.get("date") or date_cls.today().isoformat(),
        "cells": out_cells,
        "gaps": gaps,
        "undeclared": undeclared,
        "other_subjects": other_subjects,
        "counts": {"declared": len(cells), **counts,
                   "gaps": len(gaps)},
    }
