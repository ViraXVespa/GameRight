from __future__ import annotations
import subprocess
from pathlib import Path
from .. import baselinerecords
from .base import _entry_base_problems, _parse_size_records_text
from .baseline import _standing_payload


def baseline_base_problems(root: Path, rel: str, ref: str) -> list[str]:
    """The base check (issue #472): the standing size baseline
    at rel judged against its version at the git ref — the
    problem lines, empty for a pass. Size entries only, as
    the pawl judged. A base that cannot be read is a failure
    in plain words, never a silent pass; a baseline that does
    not stand at the ref is not judged (its introduction is
    the record — see the section header)."""
    try:
        probe = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "--quiet",
             f"{ref}^{{commit}}"],
            capture_output=True,
            text=True,
        )
    except OSError:
        return [
            f"{rel}: the baseline base {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the standing baseline cannot be judged against it."
        ]
    if probe.returncode != 0:
        return [
            f"{rel}: the baseline base {ref!r} could not be read "
            "— no commit by that name in this tree's git "
            "history, so the standing baseline cannot be judged "
            "against it. Pass a ref that resolves (a merge "
            "base, a branch, a commit)."
        ]
    # The base's expected values come from the base's own
    # records when records stand there (issue #1747): the
    # fold at the ref, never this tree's copy of the file —
    # a change carrying a raised baseline in its own tree
    # is judged against what the base recorded, and its
    # hand-written file is not read at all.
    base_fold, base_fold_problem = baselinerecords.fold_baseline_at_ref(
        root, rel, ref
    )
    if base_fold_problem:
        return [f"at the baseline base {ref}: {base_fold_problem}"]
    if base_fold is not None:
        base_text = baselinerecords.payload_text(base_fold)
    else:
        try:
            show = subprocess.run(
                ["git", "-C", str(root), "show", f"{ref}:{rel}"],
                capture_output=True,
                text=True,
            )
        except OSError:
            return [
                f"{rel}: the baseline base {ref!r} could not be read "
                "— git itself could not be run on this machine, so "
                "the standing baseline cannot be judged against it."
            ]
        if show.returncode != 0:
            return []
        base_text = show.stdout
    base_entries, base_records, problem = _parse_size_records_text(
        base_text, rel
    )
    if problem:
        return [f"at the baseline base {ref}: {problem}"]
    cur_fold, cur_fold_problem = _standing_payload(root, rel)
    if cur_fold_problem:
        return [cur_fold_problem]
    if cur_fold is not None:
        cur_text = baselinerecords.payload_text(cur_fold)
    else:
        target = root / rel
        if not target.is_file():
            return [
                f"{rel} stood at {ref} and is gone in this change — "
                "deleting a baseline disarms its cap; re-save "
                "instead"
            ]
        try:
            cur_text = target.read_text(encoding="utf-8-sig")
        except OSError as exc:
            return [f"the size baseline at {rel} could not be read: {exc}"]
    cur_entries, cur_records, problem = _parse_size_records_text(cur_text, rel)
    if problem:
        return [problem]
    problems: list[str] = []
    for path in sorted(cur_entries):
        problems += _entry_base_problems(
            rel,
            ref,
            path,
            (base_entries or {}).get(path),
            cur_entries[path],
            (base_records or {}).get(path) or {},
            (cur_records or {}).get(path) or {},
        )
    return problems
