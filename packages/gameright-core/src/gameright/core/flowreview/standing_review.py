from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .assignment_lines import _assignment_lines, _verdict_lines
from .complete_review import _complete_review
from .verdict_name import _refusal


def _standing_review(
    root: Path,
    record: dict,
    entry: dict,
    builder_name: str | None,
    agent_executor,
    moment: datetime,
) -> tuple[str, list[str], dict, dict | None]:
    """A run whose review already stands: report it, or
    complete the awaiting one — a review in a terminal
    state is not re-seated under the same run."""
    run_id = record["run"]
    state = entry.get("state")
    if state == "done":
        return "PASS", _verdict_lines(root, record, entry), {
            "state": "done", "run": run_id,
            "builder": entry["builder"]["profile"],
            "reviewer": entry["seat"]["reviewer"],
            "disposition": entry["seat"]["disposition"],
            "verdict": entry["verdict"]["form"],
        }, record
    if state == "failed":
        return _refusal(
            [
                f"flow review refused — run {run_id} "
                f"already records its review as failed "
                f"({entry.get('detail', 'no detail stands')}): "
                "a run gets one review, and a failed review "
                "is terminal under its run. Start a new run "
                "to build and review again."
            ],
            {"state": "unverified", "error": "already-recorded",
             "run": run_id},
        )
    # awaiting: the seat stands; a completing invocation
    # finishes it, a bare one re-renders the assignment.
    if (
        builder_name is not None
        and builder_name != entry["builder"]["profile"]
    ):
        return _refusal(
            [
                f"flow review refused — run {run_id}'s "
                f"review stands seated for builder "
                f"{entry['builder']['profile']!r}, and the "
                f"builder named is {builder_name!r}: a "
                "run's review is seated once, for the "
                "builder the record names. Complete that "
                "review, or start a new run."
            ],
            {"state": "unverified", "error": "builder-mismatch",
             "run": run_id},
        )
    artefact_rel = entry["assignment"]["artefact"]
    if agent_executor is None:
        return "INFO", _assignment_lines(
            root, record, entry, artefact_rel
        ), {
            "state": "awaiting", "run": run_id,
            "builder": entry["builder"]["profile"],
            "reviewer": entry["seat"]["reviewer"],
            "disposition": entry["seat"]["disposition"],
        }, record
    return _complete_review(root, record, entry, agent_executor, moment)
