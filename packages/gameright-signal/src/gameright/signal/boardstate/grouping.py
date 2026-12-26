from __future__ import annotations
import hashlib
from .vocabulary import BoardIssue, BoardPlan, FLAG_GROUPING_NO_DOOR, FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_UNDECLARED_DOOR, Flag


def _grouping_fingerprint(issue: BoardIssue, form: str) -> str:
    """A grouping flag's fingerprint: the state it was
    computed from on the grouping axis — the issue's
    milestone, its parent as read, and its door read as
    read (issue #1230: labels are no longer grouping
    evidence, so they no longer enter the basis). A changed
    grouping state yields a new fingerprint and a new flag,
    in the standing fingerprint discipline."""
    parent = ",".join(str(n) for n in (issue.parent or ())) \
        if issue.parent is not None else "unread"
    reading = issue.door_read
    if reading is None:
        door_basis = "door:unread"
    else:
        record = ":".join(reading.record) if reading.record else "none"
        miss = ":".join(reading.miss) if reading.miss else ""
        door_basis = "|".join([
            f"record:{record}",
            f"door:{reading.door}",
            f"exception:{reading.exception}",
            f"miss:{miss}",
            "undecided" if reading.undecided else "",
        ])
    basis = "|".join([
        form,
        f"milestone:{issue.milestone}",
        f"parent:{parent}",
        door_basis,
    ])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]


def _grouping_flag(issue: BoardIssue, form: str, detail: str) -> Flag:
    return Flag(issue=issue, form=form, detail=detail,
                fingerprint=_grouping_fingerprint(issue, form))


def _grouping_pass(issues: list[BoardIssue], plan: BoardPlan, now: float,
                   grace_seconds: float) -> None:
    """The grouping axis (issue #1181, narrowed by #1230;
    this module's docstring states the naming whole).
    Judges every open issue the reconcile set does not act
    on this run, on the family facts and the door facts the
    one read carries; a flagged issue leaves the standing
    set, an issue already flagged on the label/link axis
    keeps that flag and may carry a grouping flag beside
    it."""
    acted = {id(act.issue) for act in plan.reconcile}
    open_by_repo: dict[str, list[BoardIssue]] = {}
    for issue in issues:
        if issue.state == "open":
            open_by_repo.setdefault(issue.repo, []).append(issue)
    for repo_issues in open_by_repo.values():
        open_numbers = {i.number for i in repo_issues}
        umbrellas = {
            i.parent[0] for i in repo_issues if i.parent and i.parent[0] in open_numbers
        }
        # The bodies of work that carry the map's grouping:
        # a milestone or an umbrella under which some open
        # member's record resolves to a door.
        door_milestones = {
            i.milestone for i in repo_issues
            if i.milestone and i.door_read is not None and i.door_read.door
        }
        door_parents = {
            i.parent[0] for i in repo_issues
            if i.parent and i.parent[0] in open_numbers
            and i.door_read is not None and i.door_read.door
        }
        for issue in repo_issues:
            if id(issue) in acted:
                continue
            if now - issue.created_at <= grace_seconds:
                continue  # an in-flight filing, not decay (the shared grace)
            is_umbrella = issue.number in umbrellas
            parent = issue.parent[0] if issue.parent else None
            sub_of_open = parent is not None and parent in open_numbers
            in_family = is_umbrella or sub_of_open
            reading = issue.door_read
            flag: Flag | None = None
            if reading is not None and reading.miss is not None:
                kind, name = reading.miss
                flag = _grouping_flag(
                    issue, FLAG_GROUPING_UNDECLARED_DOOR,
                    f"its derivation record names the {kind} `{name}`, which "
                    "its board's carried map does not declare: the record "
                    "claims a grouping the map does not carry, and the "
                    "issue's address resolves nowhere until the record or "
                    "the map is cured")
            elif in_family and not issue.milestone:
                kin = []
                if is_umbrella:
                    kin.append("it heads a family (an open sub-issue names it as parent)")
                if sub_of_open:
                    kin.append(f"it stands under the open umbrella #{parent}")
                flag = _grouping_flag(
                    issue, FLAG_GROUPING_NO_MILESTONE,
                    "the issue stands in a family — " + "; ".join(kin) +
                    " — but carries no milestone: the family stands bare on the "
                    "milestone axis, and which milestone it belongs to stands "
                    "nowhere on the board")
            elif (not is_umbrella and reading is not None
                  and not reading.door and not reading.exception
                  and not reading.undecided
                  and (issue.milestone or sub_of_open)):
                kin = []
                if issue.milestone and issue.milestone in door_milestones:
                    kin.append(f"its milestone-mates under `{issue.milestone}` "
                               "carry records resolving to doors of the "
                               "board's carried map")
                if parent is not None and parent in door_parents:
                    kin.append(f"its siblings under the open umbrella #{parent} "
                               "carry records resolving to doors of the "
                               "board's carried map")
                if kin:
                    if reading.record is None:
                        own = ("no derivation record stands on its face, so "
                               "no door of the map resolves for it")
                    else:
                        own = (f"its record names the row `{reading.record[1]}`, "
                               "which the board's map — carrying no code-map — "
                               "cannot resolve to a door")
                    flag = _grouping_flag(
                        issue, FLAG_GROUPING_NO_DOOR,
                        "the issue stands in a body of work — " + "; ".join(kin) +
                        " — but " + own + ": its grouping stands nowhere in "
                        "the map's terms")
            if flag is not None:
                plan.flags.append(flag)
                if issue in plan.standing:
                    plan.standing.remove(issue)
