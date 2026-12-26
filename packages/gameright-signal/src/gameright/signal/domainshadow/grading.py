from __future__ import annotations
from .vocabulary import ActualOutcome, GRADE_ACTUAL_OVER_LEG, GRADE_AGREEMENT, GRADE_CHOSE_DIFFERENTLY, GRADE_SHADOW_UNFILLED, GRADE_STALE_FACE, PICK_FORM_LOOSE_CARD


def _pick_members(pick: dict | None) -> tuple:
    if not pick:
        return ()
    return tuple(
        int(member["issue_id"]) for member in pick.get("members", ()))


def _grade_loose_card(row, member: int, actual: ActualOutcome,
                      taken_elsewhere: bool) -> tuple[str, str]:
    """The class a loose-card pick grades under (GR
    #1927), and its words: the comparison in the
    pick's own terms — the seating that followed took
    the declared card or it did not. Agreement where
    the card stands among the seating's members;
    stale-face where the interval took the card to a
    seating other than the one graded against;
    chose-differently where the seating took other
    work whole; the refill failure's class where it
    filled nothing."""
    card = f"the declared successor, issue {member}"
    actual_members = ", ".join(
        str(m) for m in actual.member_issue_ids)
    under = (
        f"grouping issue {actual.grouping_issue_id}"
        if actual.grouping_issue_id is not None
        else "a loose seating")
    if not actual.seated:
        return (
            GRADE_SHADOW_UNFILLED,
            f"the shadow drew {card} as a loose card; "
            f"the actual filled nothing — {actual.words}")
    if member in actual.member_issue_ids:
        return (
            GRADE_AGREEMENT,
            f"the seating that followed took {card}: "
            f"it stands among the members of {under} "
            f"(members {actual_members})")
    if taken_elsewhere:
        return (
            GRADE_STALE_FACE,
            f"the shadow's pick ({card}, drawn as a "
            f"loose card) went stale in the interval: "
            f"the card stands claimed by a seating "
            f"other than the one graded against, which "
            f"seated {under} (members {actual_members})")
    return (
        GRADE_CHOSE_DIFFERENTLY,
        f"the shadow drew {card} as a loose card; the "
        f"actual seated {under} (members "
        f"{actual_members})")


def _grade_for(row, actual: ActualOutcome,
               taken_elsewhere: bool) -> tuple[str, str]:
    """The class one standing row grades under, and its
    words: the comparison itself, over the row's pick
    or leg and the actual outcome's account."""
    pick = row["pick"]
    leg = row["leg"]
    if pick is not None:
        members = _pick_members(pick)
        if (isinstance(pick, dict)
                and pick.get("form") == PICK_FORM_LOOSE_CARD):
            return _grade_loose_card(
                row, members[0], actual, taken_elsewhere)
        if not actual.seated:
            return (
                GRADE_SHADOW_UNFILLED,
                f"the shadow seated grouping issue "
                f"{row['grouping_issue_id']} (members "
                f"{', '.join(str(m) for m in members)}); the "
                f"actual filled nothing — {actual.words}")
        if (actual.grouping_issue_id == row["grouping_issue_id"]
                and tuple(actual.member_issue_ids) == members):
            return (
                GRADE_AGREEMENT,
                f"the seating that followed took the shadow's "
                f"pick whole — grouping issue "
                f"{row['grouping_issue_id']}, members "
                f"{', '.join(str(m) for m in members)}")
        if taken_elsewhere:
            return (
                GRADE_STALE_FACE,
                f"the shadow's pick (grouping issue "
                f"{row['grouping_issue_id']}, members "
                f"{', '.join(str(m) for m in members)}) went "
                f"stale in the interval: a member stands "
                f"claimed by a seating other than the one "
                f"graded against, which seated grouping issue "
                f"{actual.grouping_issue_id} (members "
                f"{', '.join(str(m) for m in actual.member_issue_ids)})")
        return (
            GRADE_CHOSE_DIFFERENTLY,
            f"the shadow seated grouping issue "
            f"{row['grouping_issue_id']} (members "
            f"{', '.join(str(m) for m in members)}); the "
            f"actual seated grouping issue "
            f"{actual.grouping_issue_id} (members "
            f"{', '.join(str(m) for m in actual.member_issue_ids)})")
    if actual.seated:
        return (
            GRADE_ACTUAL_OVER_LEG,
            f"the shadow stood on the leg {leg}; the seating "
            f"that followed seated grouping issue "
            f"{actual.grouping_issue_id} (members "
            f"{', '.join(str(m) for m in actual.member_issue_ids)})")
    return (
        GRADE_AGREEMENT,
        f"both stood: the shadow on the leg {leg}, the "
        f"actual unfilled — {actual.words}")


def _row_by_id(db, row_id: int):
    found = db.execute(
        "SELECT id, desk, grouping_issue_id, member_issue_id,"
        " pick, leg, computed_at, grade"
        " FROM assignment_shadow WHERE id = %s",
        (row_id,),
    ).fetchone()
    if found is None:
        return None
    return {
        "id": found[0], "desk": found[1],
        "grouping_issue_id": found[2], "member_issue_id": found[3],
        "pick": found[4], "leg": found[5], "computed_at": found[6],
        "grade": found[7],
    }


def _taken_elsewhere(db, row, actual: ActualOutcome) -> bool:
    """A member of the shadow's pick stands claimed by
    a seating other than the one graded against: a Job
    over the member, opened after the computation,
    that is not one of the actual seating's Jobs."""
    members = _pick_members(row["pick"])
    if not members:
        return False
    found = db.execute(
        "SELECT 1 FROM work_records"
        " WHERE desk = %s AND issue_id = ANY(%s)"
        " AND started_at > %s"
        " AND NOT (id = ANY(%s)) LIMIT 1",
        (row["desk"], list(members), row["computed_at"],
         list(actual.job_ids)),
    ).fetchone()
    return found is not None


def grade_row(db, row_id: int, actual: ActualOutcome) -> bool:
    """Grade one standing row against an outcome, in
    the caller's transaction: the row's second half
    lands — its class, its words, its moment. A row
    already graded stands: the first resolution is the
    record's. Returns whether this call graded it."""
    row = _row_by_id(db, row_id)
    if row is None or row["grade"] is not None:
        return False
    taken = (
        _taken_elsewhere(db, row, actual)
        if row["pick"] is not None and actual.seated else False
    )
    grade, detail = _grade_for(row, actual, taken)
    db.execute(
        "UPDATE assignment_shadow"
        " SET grade = %s, grade_detail = %s,"
        " graded_at = clock_timestamp()"
        " WHERE id = %s AND grade IS NULL",
        (grade, detail, row_id),
    )
    return True


def _ungraded_ids(db, desk: str) -> list:
    return [
        int(found[0])
        for found in db.execute(
            "SELECT id FROM assignment_shadow"
            " WHERE desk = %s AND grade IS NULL"
            " ORDER BY computed_at, id",
            (desk,),
        ).fetchall()
    ]


def _seating_facts(db, job_ids: tuple) -> tuple[tuple, int | None]:
    """A seating's members and its grouping, read off
    its Jobs: the members in the Jobs' order, and the
    grouping the board states for them — the umbrella
    the first member stands under, where one stands."""
    if not job_ids:
        return (), None
    rows = db.execute(
        "SELECT j.id, j.issue_id, i.parent_id FROM work_records j"
        " JOIN issues i ON i.id = j.issue_id"
        " WHERE j.id = ANY(%s)",
        (list(job_ids),),
    ).fetchall()
    by_job = {
        int(r[0]): (int(r[1]), r[2]) for r in rows}
    members = tuple(
        by_job[job][0] for job in job_ids if job in by_job)
    grouping = next(
        (by_job[job][1] for job in job_ids
         if job in by_job and by_job[job][1] is not None),
        None)
    return members, grouping
