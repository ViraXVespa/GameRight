from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..agentroutes import AXIS_NAMES, RouteError, classify, vector_text
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _standing_entry,
    _write_record,
    read_record,
    run_dir,
)
from ..found import _clip, _rel, _routes_data
from ..routedecl import Profile, declared_routes
from ..statuspacket import _iso
from .verdict_name import VERDICT_NAME, _refusal, _seat_record, pick_seat
from .assignment_lines import _assignment_lines, _fail_review
from .complete_review import _complete_review


def _seat_review(
    root: Path,
    record: dict,
    builder_name: str | None,
    agent_executor,
    moment: datetime,
) -> tuple[str, list[str], dict, dict | None]:
    """Seat a run's review: the implement step's sealed
    diff must stand, the roster and the builder must be
    declared — then the seat is chosen by route distance
    and stated on the record."""
    run_id = record["run"]
    implement = _standing_entry(record, "implement")
    if implement is None:
        return _refusal(
            [
                f"flow review refused — run {run_id} "
                "records no implement step: there is no "
                "built diff to review. Run the pipeline's "
                "implement step first (gameright flow "
                f"implement --run {run_id}), then seat "
                "its review."
            ],
            {"state": "unverified", "error": "no-implement",
             "run": run_id},
        )
    if implement.get("state") != "done":
        return _refusal(
            [
                f"flow review refused — run {run_id}'s "
                f"implement step stands "
                f"{implement.get('state')} in the record: "
                "a review seats over a built diff, and no "
                "diff stands sealed. Complete the implement "
                "step first, then seat its review."
            ],
            {"state": "unverified", "error": "implement-not-done",
             "run": run_id},
        )
    sealed = (implement.get("artefacts") or {}).get("diff")
    if not sealed:
        return _refusal(
            [
                f"flow review refused — run {run_id}'s "
                "implement step stands done but seals no "
                "diff artefact: the record does not carry "
                "the build this review would judge."
            ],
            {"state": "unverified", "error": "no-diff",
             "run": run_id},
        )
    data, problem = _routes_data(root)
    if problem:
        return _refusal(
            [f"flow review refused — {problem}"],
            {"state": "unverified", "error": "routes-unreadable",
             "run": run_id},
        )
    if data is None:
        return _refusal(
            [
                "flow review refused — this tree has no "
                "design/routes.yaml, so it declares no "
                "agent roster: a review seat is chosen "
                "from the profiles the tree declares under "
                "boot.profiles. Declare the roster first "
                "(doc routes renders the declaration), then "
                "seat the review."
            ],
            {"state": "unverified", "error": "no-roster",
             "run": run_id},
        )
    try:
        _routes, profiles = declared_routes(data)
    except RouteError as exc:
        return _refusal(
            [f"flow review refused — {exc}"],
            {"state": "unverified", "error": "routes-declaration",
             "run": run_id},
        )
    if not profiles:
        return _refusal(
            [
                "flow review refused — design/routes.yaml "
                "declares no agent profiles under "
                "boot.profiles, so the roster seats nobody: "
                "a review seat is chosen from the declared "
                "profiles. Declare the roster first (doc "
                "routes renders the declaration), then seat "
                "the review."
            ],
            {"state": "unverified", "error": "no-roster",
             "run": run_id},
        )
    if builder_name is None:
        return _refusal(
            [
                "flow review refused — no builder was "
                "named: the seat is chosen against the "
                "profile that built the run's diff. Name "
                "it with --builder (one of the declared "
                "profiles: "
                + ", ".join(p.name for p in profiles)
                + ")."
            ],
            {"state": "unverified", "error": "no-builder",
             "run": run_id},
        )
    builder = next(
        (p for p in profiles if p.name == builder_name), None
    )
    if builder is None:
        return _refusal(
            [
                f"flow review refused — the builder "
                f"{builder_name!r} is not among the "
                "profiles this tree declares ("
                + ", ".join(p.name for p in profiles)
                + "): the seat is chosen by the builder's "
                "declared route, and an undeclared "
                "builder's route cannot be stated. "
                "Name a declared profile, or declare the "
                "builder under boot.profiles."
            ],
            {"state": "unverified", "error": "builder-undeclared",
             "run": run_id},
        )
    seat = pick_seat(builder, profiles)
    reviewer: Profile = seat["reviewer"]
    artefact_rel = _rel(root, run_dir(root, run_id) / VERDICT_NAME)
    entry = {
        "act": "review",
        "at": _iso(moment),
        "state": "awaiting",
        "builder": _seat_record(builder),
        "seat": {
            **_seat_record(reviewer),
            "reviewer": reviewer.name,
            "disposition": seat["disposition"],
            "distance": list(seat["distance"]),
            "reason": seat["reason"],
        },
        "reviews": {
            "step": "implement",
            "attempt": _attempt_of(implement),
            "diff": {
                "path": sealed.get("path"),
                "sha256": sealed.get("sha256"),
                "bytes": sealed.get("bytes"),
            },
        },
        "assignment": {"artefact": artefact_rel},
    }
    # The seat's record field names the reviewer by its own
    # key; the shared seat form carries it as the profile.
    entry["seat"].pop("profile")
    diff_path = root / str(sealed.get("path"))
    if not diff_path.is_file():
        return _fail_review(
            root, record, entry, moment,
            f"the diff artefact the record seals for the "
            f"implement step ({sealed.get('path')}) does "
            "not stand in the tree any more — the record "
            "and the tree disagree, and the review does "
            "not seat over a vanished diff",
        )
    record["reviews"] = [entry]
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow review: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": run_id},
        )
    if agent_executor is None:
        return "INFO", _assignment_lines(
            root, record, entry, artefact_rel
        ), {
            "state": "awaiting", "run": run_id,
            "builder": builder.name, "reviewer": reviewer.name,
            "disposition": seat["disposition"],
        }, record
    return _complete_review(root, record, entry, agent_executor, moment)
