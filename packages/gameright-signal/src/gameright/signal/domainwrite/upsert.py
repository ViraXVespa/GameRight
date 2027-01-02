from __future__ import annotations

"""**The GitHub ingress** is the boundary (GR #1722): state
arrives inbound as webhook deliveries, and no writer in
this module reads GitHub — outbound querying stands only
in the boundary law's two cases (populating a new
server; catching up after an outage), and neither is a
write path here. The intake writes what each delivery
carries:

- ``issues`` — the issue row (title, state, milestone,
"""
import json
from datetime import datetime, timezone
from .checks_fold import turn_over
from .payload import _stamp


def ensure_repository(db, full_name: str) -> int:
    """The repository row for "owner/name", standing or
    created: the (owner, name) natural key is the
    schema's own unique, and the upsert's no-op update
    returns the standing row's id on either path. The
    stated name is a full "owner/name" or the act does
    not stand: a bare name is a shorthand for a
    standing row, never a creation — it resolves
    through :func:`resolve_repository` or refuses
    there, and an upsert on it would partition the
    shorthand as an owner with an empty name, minting
    the malformed row GR #3180's fold retired."""
    if "/" not in str(full_name):
        raise ValueError(
            f"a repository is created under its stated "
            f"full name only: {full_name!r} states no "
            f"owner — resolve the bare name through "
            f"resolve_repository, which names a standing "
            f"row or nothing")
    owner, _, name = str(full_name).partition("/")
    row = db.execute(
        "INSERT INTO repositories (owner, name) VALUES (%s, %s)"
        " ON CONFLICT (owner, name) DO UPDATE SET name = EXCLUDED.name"
        " RETURNING id",
        (owner, name),
    ).fetchone()
    return int(row[0])


def resolve_repository(db, name: str) -> tuple[int, str, str] | None:
    """The record's own resolution (GR #3180): the
    standing repository row a stated name names, as
    (id, owner, name), or None where none stands. A
    full "owner/name" matches the (owner, name)
    natural key exactly. A bare name matches the one
    standing row of that name — the short form is a
    shorthand for a standing row, never a second
    spelling of the identity — and where it matches
    several it refuses in plain words, naming them:
    a shorthand that names two repositories names
    neither, and no read may pick one in silence.
    This is the one resolution every consumer of the
    record reads; no consumer derives its own key
    from a stated name's spelling."""
    stated = str(name)
    if "/" in stated:
        owner, _, short = stated.partition("/")
        row = db.execute(
            "SELECT id, owner, name FROM repositories"
            " WHERE owner = %s AND name = %s",
            (owner, short),
        ).fetchone()
        return (int(row[0]), str(row[1]), str(row[2])) \
            if row is not None else None
    rows = db.execute(
        "SELECT id, owner, name FROM repositories"
        " WHERE name = %s ORDER BY id",
        (stated,),
    ).fetchall()
    if len(rows) > 1:
        named = ", ".join(f"{r[1]}/{r[2]}" for r in rows)
        raise ValueError(
            f"the bare name {stated!r} matches several "
            f"standing repositories ({named}): state "
            f"the full owner/name the act means")
    if not rows:
        return None
    row = rows[0]
    return int(row[0]), str(row[1]), str(row[2])


def repository_for_ref(db, name: str) -> int | None:
    """The repository row a reference's head names,
    or None (GR #3180, carrying GR #2143's lesson):
    a full "owner/name" stands or is created under
    its stated full name, through the ingress's own
    upsert. A bare name — the short ref form the
    emissions carry ("GameRight#2143") — resolves
    through the record's own resolution to the
    standing row of that name, and to nothing where
    none stands: an upsert on the bare name
    partitions it as an owner with an empty name and
    mints a row no issue stands under, so the Job
    silently never opened for every short-form start
    (GR #2143), and the malformed row it minted
    stood as a second partition of the record until
    GR #3180's fold. A bare name never creates a
    row."""
    if "/" in str(name):
        return ensure_repository(db, name)
    resolved = resolve_repository(db, name)
    return resolved[0] if resolved is not None else None


def ensure_worker(db, name: str, *, kind: str = "") -> int:
    """The worker row for a name, standing or created.
    Workers carry no unique on the name — identity here
    is the name the signal states, and the first row
    standing under it is the worker it names."""
    row = db.execute(
        "SELECT id FROM workers WHERE name = %s ORDER BY id LIMIT 1",
        (str(name),),
    ).fetchone()
    if row is not None:
        return int(row[0])
    row = db.execute(
        "INSERT INTO workers (name, kind) VALUES (%s, %s) RETURNING id",
        (str(name), kind),
    ).fetchone()
    return int(row[0])


def _timestamptz(value: object) -> str | None:
    """A delivery's moment as text PostgreSQL accepts, or
    None when the delivery carries none. A zero epoch and
    an empty string are absent — the column stays null,
    and a later read that needs the moment fails named
    rather than inventing one."""
    if value is None or value is False:
        return None
    if isinstance(value, (int, float)):
        if value <= 0:
            return None
        return datetime.fromtimestamp(
            float(value), timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
    text = str(value).strip()
    if not text or text in {"0", "0.0"}:
        return None
    return text


def upsert_issue(db, repository_id: int, issue: dict, *,
                 with_labels: bool = True) -> int:
    """The issue row for one issue record, on its
    (repository, number) natural key: title, state, and
    milestone updated in place. The relation columns
    (``blocked_by``, ``parent_id``) and the claim columns
    are their own writes' acts and are never clobbered
    by a state write. Labels, where carried, replace the
    row's set whole — a delivery states the issue's
    labels as they stand, not a delta.

    The window moments (GR #1845) land with the state.
    ``opened_at`` is kept once it stands — a later
    delivery that omits ``created_at`` does not wipe it.
    ``closed_at`` follows the delivery: an open issue
    clears it. ``body`` is written when the delivery
    carries the key, and left standing when it does not,
    so a bare ensure does not erase a body already read.

    The record's own ``updated_at`` lands with it
    (GR #1802), held monotonically — the greatest the
    write side has seen for the record — so a delivery
    carrying none, or an older one arriving after a
    newer, never moves the row's stamp backwards: the
    catch-up's watermark is read off these stamps, and
    a stamp that could retreat would unbound the gap
    it measures."""
    milestone = (issue.get("milestone") or {}).get("title", "")
    state = str(issue.get("state", "open"))
    opened_at = _timestamptz(issue.get("created_at"))
    closed_at = (
        None if state == "open" else _timestamptz(issue.get("closed_at"))
    )
    body = str(issue.get("body") or "")
    keep_body = "body" not in issue
    row = db.execute(
        "INSERT INTO issues (repository_id, number, title, state,"
        " milestone, opened_at, closed_at, body, updated_at)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (repository_id, number) DO UPDATE SET"
        " title = EXCLUDED.title, state = EXCLUDED.state,"
        " milestone = EXCLUDED.milestone,"
        " opened_at = COALESCE(issues.opened_at, EXCLUDED.opened_at),"
        " closed_at = EXCLUDED.closed_at,"
        " body = CASE WHEN %s THEN issues.body ELSE EXCLUDED.body END,"
        " updated_at = GREATEST(issues.updated_at, EXCLUDED.updated_at)"
        " RETURNING id",
        (repository_id, int(issue["number"]),
         str(issue.get("title", "")), state,
         str(milestone), opened_at, closed_at, body,
         _stamp(issue.get("updated_at")), keep_body),
    ).fetchone()
    issue_id = int(row[0])
    if with_labels and isinstance(issue.get("labels"), list):
        db.execute("DELETE FROM issue_labels WHERE issue_id = %s", (issue_id,))
        for label in issue["labels"]:
            name = label.get("name") if isinstance(label, dict) else label
            if name:
                db.execute(
                    "INSERT INTO issue_labels (issue_id, label)"
                    " VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    (issue_id, str(name)),
                )
    return issue_id


def _replace_pr_files(db, pull_request_id: int, files: list) -> None:
    """The pull request's file list, replaced whole. A
    delivery states the paths as they stand. Each entry
    is a path string or a mapping carrying ``path`` or
    ``filename``."""
    db.execute(
        "DELETE FROM pull_request_files WHERE pull_request_id = %s",
        (pull_request_id,),
    )
    for item in files:
        if isinstance(item, dict):
            path = item.get("path") or item.get("filename")
        else:
            path = item
        if path:
            db.execute(
                "INSERT INTO pull_request_files (pull_request_id, path)"
                " VALUES (%s, %s) ON CONFLICT DO NOTHING",
                (pull_request_id, str(path)),
            )


def upsert_pull_request(db, repository_id: int, pr: dict) -> int:
    """The pull request row for one PR record, on its
    (repository, number) natural key: title, state, and
    head updated in place; the checks jsonb is the check
    write's own act and is never clobbered here — with
    the one exception the head's own movement states
    (GR #1899): a delivery that moves the row's head
    turns the check set over, keeping only the facts
    already attributed to the new head, because the set
    is one head's runs and a verdict derived over
    another head's runs is a verdict about nothing that
    stands. A delivery naming no head states nothing
    about the head and leaves the standing one.

    The window moments (GR #1845) land with the state.
    ``opened_at`` is kept once it stands — and a record
    carrying no ``created_at`` is refused here, before
    any write (GR #2583): every pull request has an
    opening moment and the record's consumers require
    it (the packet's window read refuses a repo whose
    standing record lacks it), so a record silent on
    its opening would manufacture a malformed standing
    row, where the fold's discipline elsewhere — a
    record carrying no fact states nothing — is sound
    only for facts a delivery may legitimately not
    state. Every standing caller carries the field
    (the webhook's PR object, the corpus landing's
    item, the derived landing's live read), so the
    refusal prices no standing path; it makes the one
    silent write loud at the write itself. The check
    write's bare ensure row is the other undated form:
    it states nothing about the PR beyond its standing,
    its delivery carries no opening moment to land,
    and the read layer names its span (the pr-undated
    condition) until a PR record lands and this fold
    fills the moment in. ``merged_at``
    follows a delivery that speaks about the merge — a
    carried ``merged_at``, a nested ``pull_request``
    object, or a ``merged`` flag — and is left standing
    when the delivery says nothing about it. An open
    pull request clears the merge moment. A delivery
    that carries ``files`` replaces the path list.

    The record's own ``updated_at`` lands with it, held
    monotonically, on the issue upsert's form
    (GR #1802).

    The opening's two standings land with it too
    (GR #2534, leg 2's write leg): the draft standing
    and the armed standing, read off the record the
    upsert already consumes — the delivery's own
    ``draft``, the read's ``auto_merge`` (standing
    where the platform's object stands, absent where
    the arming does not). A record carrying a fact
    states it; a record carrying neither key states
    nothing about it and leaves the standing fact
    untouched — the fold manufactures no standing,
    on the ``merged_at`` discipline above. The armed
    fact carries its instant: ``armed_at`` lands the
    record's own stamp where the read states the
    arming standing, and stands where it stood
    through a read stating the arming gone, so a
    disarm reads as its own movement against the
    instant the arming last stood."""
    nested = pr.get("pull_request")
    nested = nested if isinstance(nested, dict) else {}
    merged_at = _timestamptz(pr.get("merged_at")) or _timestamptz(
        nested.get("merged_at")
    )
    speaks_merge = (
        "merged" in pr or "merged_at" in pr or "merged_at" in nested
    )
    draft_source = pr if "draft" in pr else nested
    speaks_draft = "draft" in draft_source
    draft = bool(draft_source.get("draft")) if speaks_draft else None
    armed_source = pr if "auto_merge" in pr else nested
    speaks_armed = "auto_merge" in armed_source
    armed = (
        armed_source.get("auto_merge") is not None
        if speaks_armed else None
    )
    armed_at = _stamp(pr.get("updated_at")) if armed else None
    merged = bool(pr.get("merged")) or merged_at is not None
    state = "merged" if merged else str(pr.get("state", "open"))
    if state == "open":
        merged_at = None
    opened_at = _timestamptz(pr.get("created_at")) or _timestamptz(
        nested.get("created_at")
    )
    if opened_at is None:
        raise ValueError(
            f"pull request #{int(pr['number'])} carries no"
            " created_at — a standing record is not written"
            " without its opened_at (GR #2583)")
    head = str((pr.get("head") or {}).get("sha", "") or pr.get("head_sha", ""))
    turnover = None
    if head:
        standing = db.execute(
            "SELECT head, checks FROM pull_requests"
            " WHERE repository_id = %s AND number = %s",
            (repository_id, int(pr["number"])),
        ).fetchone()
        if standing is not None and standing[0] and standing[0] != head:
            # The turnover judges per suite slot
            # (GR #2593): a name keeps the slots whose
            # fact names the new head, in the record's
            # own shape.
            turnover = turn_over(standing[1] or {}, head)
    row = db.execute(
        "INSERT INTO pull_requests (repository_id, number, title, state,"
        " head, opened_at, merged_at, updated_at, draft, armed, armed_at)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        " ON CONFLICT (repository_id, number) DO UPDATE SET"
        " title = EXCLUDED.title, state = EXCLUDED.state,"
        " head = CASE WHEN EXCLUDED.head <> '' THEN EXCLUDED.head"
        " ELSE pull_requests.head END,"
        " opened_at = COALESCE(pull_requests.opened_at, EXCLUDED.opened_at),"
        " merged_at = CASE WHEN %s THEN EXCLUDED.merged_at"
        " ELSE pull_requests.merged_at END,"
        " updated_at = GREATEST(pull_requests.updated_at,"
        " EXCLUDED.updated_at),"
        " draft = CASE WHEN %s THEN EXCLUDED.draft"
        " ELSE pull_requests.draft END,"
        " armed = CASE WHEN %s THEN EXCLUDED.armed"
        " ELSE pull_requests.armed END,"
        " armed_at = CASE WHEN %s AND EXCLUDED.armed"
        " THEN COALESCE(EXCLUDED.armed_at, pull_requests.armed_at)"
        " ELSE pull_requests.armed_at END"
        " RETURNING id",
        (repository_id, int(pr["number"]), str(pr.get("title", "")),
         state, head, opened_at, merged_at,
         _stamp(pr.get("updated_at")), draft, armed, armed_at,
         speaks_merge or state == "open",
         speaks_draft, speaks_armed, speaks_armed),
    ).fetchone()
    pull_request_id = int(row[0])
    if turnover is not None:
        db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb WHERE id = %s",
            (json.dumps(turnover), pull_request_id),
        )
    if isinstance(pr.get("files"), list):
        _replace_pr_files(db, pull_request_id, pr["files"])
    return pull_request_id
