from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_artefact_name,
    _attempt_of,
    _diff_change_set,
    _language_text,
    _record_path,
    _set_entry,
    _standing_entry,
    _step_entry,
    _task,
    _write_record,
    new_run_id,
    read_record,
    run_dir,
)
from ..statuspacket import _iso


def _input_lines(inputs: dict) -> list[str]:
    """The resolved inputs rendered for the assignment and
    the verdict: each artefact beside its state."""
    lines: list[str] = []
    for artefact, (state, info) in inputs.items():
        if state == "stands":
            lines.append(f"  input {artefact}: stands at {info['path']}")
        elif state == "none":
            lines.append(
                f"  input {artefact}: {info.get('note', 'none')}"
                " — the recorded absence"
            )
        elif state == "seed":
            lines.append(
                f"  input {artefact}: seeded by the declaration "
                "(no artefact stands in the record for a seed)"
            )
        else:
            lines.append(
                f"  input {artefact}: not owed — the step's "
                "declaration does not name it among its needs"
            )
    return lines


def _correction_of(record: dict) -> dict | None:
    """The run's correction entry, if one stands: the
    record's corrections list holds at most one — the
    bound is structural."""
    corrections = record.get("corrections") or []
    return corrections[0] if corrections else None


def _open_correction(record: dict, prove_entry: dict, moment: datetime) -> dict:
    """Open the run's corrective edit: its own act in the
    record, written when the re-entry opens — what it
    answers named from the sealed prove attempt-1 entry
    (the verdict, its classes, its verdicts artefact)."""
    verdicts = (prove_entry.get("artefacts") or {}).get("verdicts") or {}
    entry = {
        "act": "corrective-edit",
        "at": _iso(moment),
        "implement_attempt": 2,
        "state": "open",
        "answers": {
            "step": "prove",
            "prove_attempt": _attempt_of(prove_entry),
            "outcome": prove_entry.get("outcome"),
            "failed_classes": list(
                prove_entry.get("failed_classes") or []
            ),
            "verdicts": {
                "path": verdicts.get("path"),
                "sha256": verdicts.get("sha256"),
                "bytes": verdicts.get("bytes"),
            },
        },
    }
    record.setdefault("corrections", []).append(entry)
    return entry


def _seal_correction(root: Path, record: dict, new_diff_text: str) -> None:
    """Complete the open correction when the re-entered
    implement seals: what was edited, read out of the two
    diffs by the change-set reader — the paths the
    corrected diff adds, drops, and keeps against the
    failed attempt's diff."""
    entry = _correction_of(record)
    if entry is None or entry.get("state") != "open":
        return
    first = next(
        (
            item for item in record["steps"]
            if item.get("step") == "implement" and _attempt_of(item) == 1
        ),
        None,
    )
    old_text: str | None = None
    if first is not None:
        sealed = (first.get("artefacts") or {}).get("diff") or {}
        path = sealed.get("path")
        if path and (root / path).is_file():
            old_text = (root / path).read_text(
                encoding="utf-8", errors="replace"
            )
    new_paths, _statuses = _diff_change_set(new_diff_text)
    if old_text is None:
        entry["edited"] = {
            "added": new_paths, "dropped": [], "kept": [],
        }
        entry["edited_note"] = (
            "the first attempt's diff could not be read "
            "back, so the footprint names the corrected "
            "diff's paths as added"
        )
    else:
        old_paths, _statuses = _diff_change_set(old_text)
        entry["edited"] = {
            "added": [p for p in new_paths if p not in old_paths],
            "dropped": [p for p in old_paths if p not in new_paths],
            "kept": [p for p in new_paths if p in old_paths],
        }
    entry["state"] = "sealed"


def _unseal_correction(record: dict, problem: str) -> None:
    """Complete the open correction as unsealed: the
    re-entered implement recorded failed, so no edit
    stands — the record says so, and the bound is spent
    either way."""
    entry = _correction_of(record)
    if entry is not None and entry.get("state") == "open":
        entry["state"] = "unsealed"
        entry["detail"] = problem
