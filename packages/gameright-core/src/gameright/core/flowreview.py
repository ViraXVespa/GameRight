"""The opposite-route review (issue #746): the review seat
for a flow run, chosen by route distance.

ADE's review stage picks the reviewer as the roster's other
engine than the builder's — a hardwired claude<->codex pair,
with a printed fallback when no opposite exists, degrading
to a same-engine review quietly. GameRight already owns the
general form ADE lacks: routes (agentroutes.py, issue #557)
— an agent seat is a declared profile riding a capability
vector. This module is the selection in that form, over the
roster a tree declares under ``boot.profiles`` in
design/routes.yaml:

- the reviewer must differ from the builder in engine or
  route — a different profile, or a different vector;
- among the seats that qualify, the seat is chosen by route
  distance: the profile whose vector differs from the
  builder's on the most axes, declaration order breaking a
  tie — the farthest seat is the opposite seat;
- the choice and its reason are denominated on the flow
  record, in the record's ``reviews`` list — the run's one
  review act, standing beside its steps and its correction;
- when the roster names no profile but the builder, no
  opposite seat stands: the builder reviews its own work
  under the **same-engine** disposition, named on the record
  and in the output — a disposition, never a silent fallback.

The review runs under the same assignment-and-deposit
contract the agent steps run under (flowsteps.py): a first
invocation seats the reviewer and records the assignment —
the builder, the seat and its reason, the run's sealed diff
as the input, the verdict's contracted path — with the
review *awaiting*; the completing invocation
(``--verdict FILE``, or an injected executor in the tests)
deposits the reviewer's answer, which is read under ADE's
verdict grammar and sealed into the record:

- **APPROVE on the first line** — the diff stands approved
  as it stands; whatever follows the first line is the
  reviewer's prose and changes nothing;
- **a patch** — the deposit is a unified diff: the review
  answers the diff with a change, and the record names the
  paths the patch carries, read out of it by the same
  change-set reader the prove step's selection uses;
- **neither** — the deposit speaks no verdict: the review
  records *failed*, naming the grammar it was owed. No
  verdict is fabricated over a deposit that did not speak
  one, and a session that deposits nothing records a failed
  review the same way.

The review judges the run's standing implement attempt's
sealed diff — the attempt and the digest stand in the
review act, so a review over a since-corrected diff reads
as what it is. A run gets one review: a review in a
terminal state is not re-seated under the same run.

MCP classification: ``flow review`` is **write** — it
writes the run record and executes the review act; MCP
refuses it.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from .agentroutes import AXIS_NAMES, RouteError, classify, vector_text
from .flowrun import (
    _RUN_ID_RE,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _standing_entry,
    _write_record,
    read_record,
    run_dir,
)
from .found import _clip, _rel, _routes_data
from .routedecl import Profile, declared_routes
from .statuspacket import _iso

VERDICT_NAME = "review.md"

DISPOSITION_ROUTE = "opposite-route"
DISPOSITION_ENGINE = "opposite-engine"
DISPOSITION_SAME = "same-engine"


# ---------------------------------------------------------------------------
# the seat — chosen by route distance over the declared roster.
# ---------------------------------------------------------------------------


def route_distance(
    one: dict[str, str], two: dict[str, str]
) -> tuple[str, ...]:
    """The axes two capability vectors differ on, in model
    order — the route distance between two seats, axis by
    axis (agentroutes.classify's difference, between any
    two vectors)."""
    return tuple(axis for axis in AXIS_NAMES if one[axis] != two[axis])


def _route_word(profile: Profile) -> str:
    """A profile's route in plain words: the named route it
    rides, else the preset its own vector is exactly, else
    its own vector unnamed."""
    if profile.route:
        return f"the {profile.route} route"
    exact, _near = classify(profile.vector)
    if exact:
        return f"the {exact} route, by its own declaration"
    return "its own declared route"


def _seat_record(profile: Profile) -> dict:
    """A seat's denominated form for the record: the
    profile, the route it rides (None when the profile
    declares its own vector), and the vector itself."""
    return {
        "profile": profile.name,
        "route": profile.route,
        "vector": dict(profile.vector),
    }


def pick_seat(builder: Profile, roster: list[Profile]) -> dict:
    """The review seat for a builder, chosen from the
    declared roster by route distance.

    Returns the seat as the record carries it: the reviewer
    (a Profile), the disposition, the distance (the axes the
    reviewer's vector differs from the builder's on), and
    the reason in plain words. Every profile but the builder
    qualifies — it differs in engine by standing at all —
    and the farthest route wins; a roster naming no profile
    but the builder seats the builder itself under the
    same-engine disposition."""
    others = [p for p in roster if p.name != builder.name]
    if not others:
        return {
            "reviewer": builder,
            "disposition": DISPOSITION_SAME,
            "distance": (),
            "reason": (
                "the declared roster names no profile but the "
                "builder, so no opposite seat stands: the "
                "builder reviews its own work — the same-engine "
                "disposition, named here rather than fallen "
                "back to silently"
            ),
        }
    ranked = sorted(
        range(len(others)),
        key=lambda i: (
            -len(route_distance(builder.vector, others[i].vector)),
            i,
        ),
    )
    best = others[ranked[0]]
    distance = route_distance(builder.vector, best.vector)
    tied = [
        others[i]
        for i in ranked[1:]
        if len(route_distance(builder.vector, others[i].vector))
        == len(distance)
    ]
    if distance:
        reason = (
            f"{best.name} rides {_route_word(best)}, which "
            f"differs from the builder's route on "
            f"{', '.join(distance)} — the greatest route "
            f"distance standing among the {len(others)} other "
            "declared profile(s), so the seat differs from "
            "the builder in route and in engine"
        )
        disposition = DISPOSITION_ROUTE
    else:
        reason = (
            f"no declared profile rides a route differing "
            f"from the builder's; {best.name} rides the same "
            f"route ({_route_word(best)}) and differs in "
            "engine alone — the rule seats a reviewer that "
            "differs in engine or route, and this seat "
            "differs in engine"
        )
        disposition = DISPOSITION_ENGINE
    if tied:
        reason += (
            "; it stood tied at that distance with "
            + ", ".join(p.name for p in tied)
            + ", and declaration order breaks the tie"
        )
    return {
        "reviewer": best,
        "disposition": disposition,
        "distance": distance,
        "reason": reason,
    }


# ---------------------------------------------------------------------------
# the verdict grammar — ADE's: APPROVE on the first line, or a patch.
# ---------------------------------------------------------------------------


def read_verdict(text: str) -> tuple[str, list[str], str]:
    """(form, paths, problem) for a deposited review.

    ``approved`` when the first standing line's first word
    is APPROVE; ``patch`` when the deposit is a unified
    diff — its paths read out by the change-set reader;
    otherwise no form, and the problem names the grammar
    the deposit was owed."""
    first = next(
        (line.strip() for line in text.splitlines() if line.strip()),
        "",
    )
    if first and first.split(None, 1)[0] == "APPROVE":
        return "approved", [], ""
    paths, _statuses = _diff_change_set(text)
    has_header = any(
        line.startswith("diff --git ") for line in text.splitlines()
    )
    if paths or has_header:
        return "patch", paths, ""
    return "", [], (
        "the deposited review speaks neither verdict form: "
        "its first line does not open with APPROVE, and it "
        "is not a unified diff — the review's grammar is "
        "APPROVE on the first line, or a patch"
    )


# ---------------------------------------------------------------------------
# the run — seat the reviewer, then the deposit completes it.
# ---------------------------------------------------------------------------


def _refusal(lines: list[str], fields: dict) -> tuple[str, list[str], dict, None]:
    return "FAIL", lines, fields, None


def _review_of(record: dict) -> dict | None:
    """The run's review act, if one stands: the record's
    reviews list holds at most one — a run gets one review,
    as it gets one corrective edit."""
    reviews = record.get("reviews") or []
    return reviews[0] if reviews else None


def _seat_lines(record: dict, entry: dict) -> list[str]:
    """The seat rendered: builder and reviewer beside their
    routes, the disposition and its reason — the same
    denomination the record carries, in words."""
    builder = entry["builder"]
    seat = entry["seat"]
    lines = [
        f"  builder: {builder['profile']} — "
        f"{vector_text(builder['vector'])}",
        f"  seat: {seat['reviewer']} — "
        f"{vector_text(seat['vector'])}",
    ]
    if seat["disposition"] == DISPOSITION_ROUTE:
        lines.append(
            "  disposition: opposite-route — the seat "
            "differs from the builder on "
            + ", ".join(seat["distance"])
            + f" (route distance {len(seat['distance'])} "
            "of 4)"
        )
    elif seat["disposition"] == DISPOSITION_ENGINE:
        lines.append(
            "  disposition: opposite-engine — the seat "
            "rides the builder's route and differs in "
            "engine alone"
        )
    else:
        lines.append(
            "  disposition: same-engine — the builder "
            "reviews its own work; the disposition is named, "
            "not a silent fallback"
        )
    lines.append(f"  reason: {seat['reason']}")
    return lines


def _assignment_lines(
    root: Path, record: dict, entry: dict, artefact_rel: str
) -> list[str]:
    """The awaiting review rendered: the assignment the
    reviewer acts on — the seat, the task, the diff under
    review, the verdict grammar, the completing form."""
    judged = entry["reviews"]
    diff = judged["diff"]
    lines = [
        f"flow review: the review seat is taken — run "
        f"{record['run']} stands awaiting its review "
        f"(tree {root})",
        *_seat_lines(record, entry),
        f"  task: {_clip(record['task'], 240)}",
        f"  the diff under review: {diff['path']} "
        f"({diff['bytes']} bytes, sha256 {diff['sha256']}) "
        f"— implement attempt {judged['attempt']}'s sealed "
        "diff",
        "  verdict: deposit the review at "
        f"{artefact_rel} — APPROVE on the first line to "
        "approve the diff as it stands, or the review "
        "itself as a patch (a unified diff) to answer it "
        "with the change",
        "  complete it with: gameright flow review "
        f"--run {record['run']} --verdict <the review file>",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the seat and its reason stand in the record.",
    ]
    return lines


def _verdict_lines(
    root: Path, record: dict, entry: dict
) -> list[str]:
    """A completed review rendered: its seat, and the
    verdict in the form the grammar read."""
    verdict = entry["verdict"]
    artefact = verdict["artefact"]
    if verdict["form"] == "approved":
        headline = (
            f"flow review: PASS — run {record['run']}'s "
            "review stands: APPROVE (tree "
            f"{root})"
        )
        verdict_line = (
            "  verdict: APPROVE — the diff stands approved "
            f"as it stands ({artefact['path']}, "
            f"{artefact['bytes']} bytes, sha256 "
            f"{artefact['sha256']})"
        )
    else:
        paths = verdict.get("paths") or []
        headline = (
            f"flow review: PASS — run {record['run']}'s "
            "review stands: a patch (tree "
            f"{root})"
        )
        verdict_line = (
            "  verdict: a patch — the review answers the "
            "diff with a change over "
            + (", ".join(paths) if paths else "no named paths")
            + f" ({artefact['path']}, {artefact['bytes']} "
            f"bytes, sha256 {artefact['sha256']})"
        )
    return [
        headline,
        *_seat_lines(record, entry),
        verdict_line,
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the verdict stands in the record beside the "
        "seat that delivered it.",
    ]


def _fail_review(
    root: Path,
    record: dict,
    entry: dict,
    moment: datetime,
    problem: str,
) -> tuple[str, list[str], dict, dict]:
    """Record a failed review and render it: a review that
    cannot complete stands failed in the record — never a
    fabricated verdict, never a silent pass."""
    entry["state"] = "failed"
    entry["detail"] = problem
    entry["at"] = _iso(moment)
    record["reviews"] = [entry]
    write_problem = _write_record(root, record)
    lines = [
        f"flow review: FAIL — the review could not "
        f"complete (run {record['run']}, tree {root})",
        f"  review — FAILED: {problem}",
        f"record: {_rel(root, _record_path(root, record['run']))} "
        "— the failure stands in the record as a failed "
        "review; no verdict was fabricated.",
    ]
    if write_problem:
        lines.append(f"  and the record itself: {write_problem}")
    return "FAIL", lines, {
        "state": "failed", "run": record["run"],
        "error": "review-incomplete",
    }, record


def execute_review(
    root: Path,
    *,
    task: str | None,
    run_id: str | None,
    builder_name: str | None,
    moment: datetime | None = None,
    agent_executor=None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): seat the review of
    a run's built diff, and complete it when an executor
    deposits the verdict. ``agent_executor`` is the session
    seam: a callable taking the assignment (a dict naming
    the task, the seat, the diff with its text, and the
    verdict path) and doing the session's half — depositing
    the review at the contracted path. The CLI's executor
    is the --verdict deposit; the tests inject stubs."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    if run_id is None or not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                "flow review refused — a review seats over "
                "a run's recorded diff, so the run must be "
                f"named with --run (the id given, "
                f"{run_id!r}, is not a plain run id: "
                "letters, digits, dashes, dots, underscores, "
                "opening with a letter or digit)"
            ],
            {"state": "unverified", "error": "bad-run-id"},
        )
    record, problem = read_record(root, run_id)
    if problem:
        return _refusal(
            [f"flow review refused — {problem}"],
            {"state": "unverified", "error": "record-unreadable",
             "run": run_id},
        )
    if record is None:
        return _refusal(
            [
                f"flow review refused — no run stands "
                f"under the id {run_id!r} in this tree: "
                "there is no recorded diff to review. Run "
                "the pipeline first (gameright flow gather, "
                "understand, implement), then seat its "
                "review."
            ],
            {"state": "unverified", "error": "no-run",
             "run": run_id},
        )
    if task is not None and record.get("task") != task:
        return _refusal(
            [
                f"flow review refused — run {run_id} stands "
                "for a different task than the one named: a "
                "run is one task's run. Name the run's task, "
                "or review another run."
            ],
            {"state": "unverified", "error": "task-mismatch",
             "run": run_id},
        )
    existing = _review_of(record)
    if existing is not None:
        return _standing_review(
            root, record, existing, builder_name, agent_executor,
            moment,
        )
    return _seat_review(
        root, record, builder_name, agent_executor, moment
    )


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
    and denominated on the record."""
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
                "builder's route cannot be denominated. "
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


def _complete_review(
    root: Path,
    record: dict,
    entry: dict,
    agent_executor,
    moment: datetime,
) -> tuple[str, list[str], dict, dict]:
    """Deposit the reviewer's answer and seal the verdict
    the grammar reads from it: APPROVE on the first line,
    or a patch — anything else is a failed review, its
    detail naming the grammar it was owed."""
    run_id = record["run"]
    artefact_path = run_dir(root, run_id) / VERDICT_NAME
    artefact_rel = _rel(root, artefact_path)
    diff = entry["reviews"]["diff"]
    diff_path = root / str(diff.get("path"))
    diff_text = ""
    if diff_path.is_file():
        diff_text = diff_path.read_text(
            encoding="utf-8", errors="replace"
        )
    assignment = {
        "task": record.get("task"),
        "run": run_id,
        "builder": entry["builder"],
        "seat": entry["seat"],
        "diff": {**diff, "text": diff_text},
        "artefact": artefact_rel,
        "artefact_path": artefact_path,
        "root": root,
    }
    failure = ""
    try:
        artefact_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        failure = (
            f"the run's home ({_rel(root, artefact_path.parent)}) "
            f"cannot be created: {exc.strerror or exc}"
        )
    if not failure:
        try:
            agent_executor(assignment)
        except Exception as exc:  # the session is another agent's work
            failure = _clip(str(exc), 200) or type(exc).__name__
    data = b""
    if not failure:
        if not artefact_path.is_file():
            failure = (
                "the reviewer session produced no review "
                f"at {artefact_rel} — the review's contract "
                "is a verdict standing at that path; a "
                "review that deposits nothing has not "
                "reviewed"
            )
        else:
            data = artefact_path.read_bytes()
            if not data.strip():
                failure = (
                    f"the review at {artefact_rel} is "
                    "empty — an empty review satisfies the "
                    "review's contract for nothing"
                )
    if failure:
        return _fail_review(root, record, entry, moment, failure)
    text = data.decode("utf-8", errors="replace")
    form, paths, problem = read_verdict(text)
    if problem:
        return _fail_review(root, record, entry, moment, problem)
    digest = hashlib.sha256(data).hexdigest()
    entry["state"] = "done"
    entry["at"] = _iso(moment)
    entry["verdict"] = {
        "form": form,
        "artefact": {
            "path": artefact_rel,
            "sha256": digest,
            "bytes": len(data),
        },
    }
    if form == "patch":
        entry["verdict"]["paths"] = paths
    entry["detail"] = (
        "the reviewer's deposit stands at the contracted "
        "path and speaks the verdict grammar: "
        + (
            "APPROVE on the first line"
            if form == "approved"
            else "a patch"
        )
    )
    record["reviews"] = [entry]
    write_problem = _write_record(root, record)
    if write_problem:
        return _refusal(
            [f"flow review: FAIL — {write_problem}"],
            {"state": "failed", "error": "record-unwritable",
             "run": run_id},
        )
    return "PASS", _verdict_lines(root, record, entry), {
        "state": "done", "run": run_id,
        "builder": entry["builder"]["profile"],
        "reviewer": entry["seat"]["reviewer"],
        "disposition": entry["seat"]["disposition"],
        "verdict": form, "sha256": digest, "bytes": len(data),
    }, record


# ---------------------------------------------------------------------------
# the handler.
# ---------------------------------------------------------------------------


class _DepositProblem(Exception):
    """The deposit could not be made; its words are the
    failed review's detail."""


def _deposit_executor(shown_path: str):
    """The CLI's agent executor: deposit the review file
    the reviewer session produced at the contracted path."""
    source = Path(shown_path).expanduser()

    def deposit(assignment: dict) -> None:
        try:
            data = source.read_bytes()
        except OSError as exc:
            raise _DepositProblem(
                f"the deposited review at {shown_path} "
                f"could not be read ({exc.strerror or exc}) "
                "— the review completes on a review file "
                "that stands"
            ) from exc
        target: Path = assignment["artefact_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    return deposit


def flow_review(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow review``."""
    from .found import _root

    root = _root(ctx)
    run_arg = str(getattr(ctx.args, "run", "") or "")
    if not run_arg:
        ctx.out.line(
            "flow review refused — no run was named: a "
            "review seats over a run's recorded diff. Name "
            "the run with --run (the run stands under "
            "flow-runs/<id>/)."
        )
        return "FAIL", {"error": "no-run", "state": "unverified"}
    task = str(getattr(ctx.args, "task", "") or "").strip()
    file_arg = str(getattr(ctx.args, "task_file", "") or "")
    if task and file_arg:
        ctx.out.line(
            "flow review refused — the task is named "
            "twice — name it once, with --task or "
            "--task-file"
        )
        return "FAIL", {"error": "no-task", "state": "unverified"}
    if file_arg:
        try:
            task = Path(file_arg).expanduser().read_text(
                encoding="utf-8-sig"
            ).strip()
        except (OSError, UnicodeDecodeError):
            ctx.out.line(
                f"flow review refused — the task file at "
                f"{file_arg} could not be read as UTF-8 "
                "text — name a readable file, or the task "
                "itself with --task"
            )
            return "FAIL", {"error": "no-task", "state": "unverified"}
    builder = str(getattr(ctx.args, "builder", "") or "").strip()
    verdict_arg = str(getattr(ctx.args, "verdict", "") or "")
    agent_executor = (
        _deposit_executor(verdict_arg) if verdict_arg else None
    )
    status, lines, fields, _record = execute_review(
        root,
        task=task or None,
        run_id=run_arg,
        builder_name=builder or None,
        agent_executor=agent_executor,
    )
    ctx.out.extend(lines)
    return status, fields
