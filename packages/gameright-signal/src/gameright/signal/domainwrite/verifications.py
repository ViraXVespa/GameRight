from __future__ import annotations

"""**The verification state: the entry, the outcome**
(GR #1579). A landing moves its issue into
verification, not to closed: each landing of a pull
request naming the issue writes one
``issue_verifications`` row — the entry — in the
merge delivery's own transaction, and closure is a
verification outcome recorded on that row by a
deliberate act, never a merge consequence.

The entry's facts are the landing's own: the pull
request, its merge sha, and — where the landing is
partial (GR #1529's form, carried into this state) —
the remainder the PR's record declares on its
``Partial: #N — remainder`` line, in its own words.
A full landing's entry carries no remainder. The
entry is unique per (issue, pull request): a
redelivered merge writes no second entry, and the
standing row reads back as the act's evidence.

The outcome's vocabulary is two words: ``passed``
(the landed work verified — on a full entry, the
issue's closure in the layer's derivation; on a
partial entry, the landed part verified, the issue
standing on its remainder) and ``failed`` (the
issue returned to the work; its next assignment is
the assignment slice's act, not this module's). An
outcome is recorded once, by a named recorder, with
its note standing on the row; a row already
carrying an outcome refuses a second — a changed
verdict is a new landing's entry, not an edit of
the standing one.

The acts stand in the write side's form: plain
functions over the caller's connection, the caller
owning the transaction, the row read back as the
act's evidence.

**The pools and their calibration** (slice 2)
stand in the sibling module
``verification_pools``: the pools' read over the
read layer's derivation, the triage-mistake
record's home and its recording act, and the
calibration read the pools are read against.
"""

from ..landingread import partial_map

_ROW = (
    "SELECT id, issue_id, pull_request_id, merge_sha,"
    " partial, remainder, entered_at, outcome,"
    " outcome_at, outcome_by, outcome_note"
    " FROM issue_verifications"
)


def enter_verification(db, issue_id: int,
                       pull_request_id: int, *,
                       merge_sha: str = "",
                       remainder: str | None = None):
    """Stand one landing's entry into verification
    and read the row back as the act's evidence. A
    remainder names the landing partial — what did
    not land, in the declaring record's own words;
    no remainder (or an empty one) is a full
    landing's entry. A standing entry for the same
    (issue, pull request) is the entry: a
    redelivered merge returns it unchanged, its
    facts the first delivery's."""
    partial = bool(remainder and remainder.strip())
    row = db.execute(
        "INSERT INTO issue_verifications"
        " (issue_id, pull_request_id, merge_sha,"
        " partial, remainder)"
        " VALUES (%s, %s, %s, %s, %s)"
        " ON CONFLICT (issue_id, pull_request_id)"
        " DO NOTHING RETURNING id",
        (issue_id, pull_request_id, merge_sha,
         partial, remainder.strip() if partial else None),
    ).fetchone()
    if row is None:
        row = db.execute(
            "SELECT id FROM issue_verifications"
            " WHERE issue_id = %s"
            " AND pull_request_id = %s",
            (issue_id, pull_request_id),
        ).fetchone()
    return db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()


def enter_from_merge(db, repository_id: int,
                     pull_request_id: int, body, *,
                     merge_sha: str = "") -> list:
    """The merge delivery's entries: one per card
    the merged pull request's record names — on its
    standing reference lines (the Refs/Closes lines,
    the landing act's own reading), and on its
    ``Partial:`` lines, which are deliberate
    references in the same shape: a landing that
    declares a card partial names that card, whether
    or not a reference line also stands. Each is
    resolved to its issue row in the pull request's
    repository. A card carrying a ``Partial:`` line
    for its number enters partial, its remainder the
    line's own words. A named card with no issue row
    standing writes no entry and is named in the
    return, so a missed entry is a stated fact, not
    a silent one. Returns (entries, missed): the
    entry rows read back, and the named numbers no
    issue row stood for."""
    from gameright.core.watchact.landing import named_cards

    partials = partial_map(body)
    named = named_cards(body if isinstance(body, str) else "")
    for number in partials:
        if number not in named:
            named.append(number)
    entries = []
    missed = []
    for number in named:
        issue = db.execute(
            "SELECT id FROM issues"
            " WHERE repository_id = %s AND number = %s",
            (repository_id, number),
        ).fetchone()
        if issue is None:
            missed.append(number)
            continue
        entries.append(enter_verification(
            db, int(issue[0]), pull_request_id,
            merge_sha=merge_sha,
            remainder=partials.get(number)))
    return entries, missed


def record_outcome(db, repository_id: int, number: int,
                   outcome: str, *, by: str,
                   note: str | None = None):
    """Record a verification outcome on an issue's
    newest unoutcomed entry and read the row back
    as the act's evidence: the deliberate act that
    closure now is. ``by`` names the recorder (a
    sweep, a desk, a hand) and stands on the row.
    No unoutcomed entry standing — the issue never
    landed, or its newest entry already carries its
    outcome — returns None: the refusal is the
    caller's to name, and no row is written."""
    if outcome not in ("passed", "failed"):
        raise ValueError(
            f"a verification outcome is passed or"
            f" failed, and {outcome!r} is neither")
    row = db.execute(
        "UPDATE issue_verifications SET outcome = %s,"
        " outcome_at = clock_timestamp(),"
        " outcome_by = %s, outcome_note = %s"
        " WHERE id = ("
        " SELECT v.id FROM issue_verifications v"
        " JOIN issues i ON i.id = v.issue_id"
        " WHERE i.repository_id = %s"
        " AND i.number = %s AND v.outcome IS NULL"
        " ORDER BY v.entered_at DESC, v.id DESC"
        " LIMIT 1)"
        " RETURNING id",
        (outcome, by, note, repository_id, number),
    ).fetchone()
    if row is None:
        return None
    return db.execute(
        _ROW + " WHERE id = %s", (row[0],)).fetchone()


def standings(db, repository_id: int | None = None,
              number: int | None = None):
    """The verification standings as they stand, from
    the read layer's derivation (the view states each
    issue's standing from its newest entry): every
    issue carrying an entry, or one named issue.
    The read the standing act prints and the sweeps
    of the later slices derive from."""
    query = (
        "SELECT issue_id, repository_id, number,"
        " entry_id, pull_request_id, partial,"
        " remainder, entered_at, outcome, outcome_at,"
        " outcome_by, standing"
        " FROM standing_issue_verifications")
    marks = []
    params: list = []
    if repository_id is not None:
        marks.append("repository_id = %s")
        params.append(repository_id)
    if number is not None:
        marks.append("number = %s")
        params.append(number)
    if marks:
        query += " WHERE " + " AND ".join(marks)
    query += " ORDER BY repository_id, number"
    return db.execute(query, tuple(params)).fetchall()
