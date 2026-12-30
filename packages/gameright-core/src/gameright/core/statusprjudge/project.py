from __future__ import annotations
from datetime import datetime


def _parse_ts(value: object) -> datetime | None:
    """An ISO instant, or None: an unreadable stamp
    sorts as no stamp, never as a fabricated one."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def _project_runs(
    runs: list, head_sha: str | None
) -> tuple[list[dict], list[dict]]:
    """(facts, losses): the explicit projection of
    the raw check-runs payload (issue #898).

    A run becomes a fact when it can be attributed:
    a record carrying a name, and — where the PR's
    head is known — a head that is that head or no
    head at all. Every other run is a loss, named
    with its reason: a record that is not a check-run
    object, or carries no name, is misshapen; a run
    carrying a different head is a head mismatch —
    evidence about another head, never judged as
    this one's and never dropped in silence. The
    lifted ``head_sha`` is spent here, on the
    attribution it was always carried for."""
    facts: list[dict] = []
    losses: list[dict] = []
    for position, run in enumerate(runs):
        if not isinstance(run, dict):
            losses.append(
                {
                    "reason": "misshapen",
                    "position": position,
                    "name": None,
                    "run_id": None,
                    "suite": None,
                    "head_sha": None,
                }
            )
            continue
        suite = run.get("check_suite")
        suite_id = suite.get("id") if isinstance(suite, dict) else None
        name = str(run.get("name") or "")
        if not name:
            losses.append(
                {
                    "reason": "misshapen",
                    "position": position,
                    "name": None,
                    "run_id": run.get("id"),
                    "suite": suite_id,
                    "head_sha": run.get("head_sha"),
                }
            )
            continue
        run_head = run.get("head_sha")
        if (
            head_sha
            and isinstance(run_head, str)
            and run_head
            and run_head != head_sha
        ):
            losses.append(
                {
                    "reason": "head-mismatch",
                    "position": position,
                    "name": name,
                    "run_id": run.get("id"),
                    "suite": suite_id,
                    "head_sha": run_head,
                }
            )
            continue
        facts.append(
            {
                "name": name,
                "status": str(run.get("status") or ""),
                "conclusion": run.get("conclusion"),
                "started": _parse_ts(run.get("started_at")),
                "completed": _parse_ts(run.get("completed_at")),
                "head_sha": run_head,
                "run_id": run.get("id"),
                "suite": suite_id,
            }
        )
    return facts, losses
