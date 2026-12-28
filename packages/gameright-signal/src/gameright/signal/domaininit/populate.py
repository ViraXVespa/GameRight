from __future__ import annotations
from ..domainwrite import (
    DESIGN_DOCUMENTS, DomainWriter, upsert_issue, upsert_repo_document,
)
from ..githubadapter import AdapterConfig, parse_ts
from .pull import _iso, read_watermark


def _issue_number(comment: dict) -> int | None:
    url = str(comment.get("issue_url") or "")
    tail = url.rsplit("/", 1)[-1]
    return int(tail) if tail.isdigit() else None


def populate(db, repo: str, pull: dict, *,
             config: AdapterConfig | None = None) -> dict:
    """Land one pulled corpus on the domain tables,
    through the write side's own forms and nothing else:
    each issue record as its delivery, each pull request
    as its, each comment — in the order it was made — as
    an ``issue_comment`` delivery against its issue's
    corpus record. Returns the landing's counts, read
    from the corpus and the tables together, so the
    manifest's reconciliation is stated, not asserted."""
    config = config or AdapterConfig()
    writer = DomainWriter(db)
    repository = {"full_name": repo}
    by_number = {int(item["number"]): item for item in pull["issues"]}
    writes: dict[str, int] = {}

    def land(writes_made: list[str]) -> None:
        for name in writes_made:
            writes[name] = writes.get(name, 0) + 1

    # The landing walks the corpus in updated_at order
    # (GR #1802): the tables' standing maximum is then
    # always a landed prefix's maximum, so a landing
    # interrupted mid-way leaves the catch-up's
    # watermark at a record that stands, and everything
    # unlanded stands after the bound the next gap pull
    # reads. The full pull's landed set is the same
    # either way; the order is the gap form's soundness.
    for item in sorted(
            pull["issues"],
            key=lambda i: (parse_ts(str(i.get("updated_at") or "")),
                           int(i["number"]))):
        if "pull_request" in item:
            land(writer.github_webhook(
                "pull_request",
                {"action": "opened" if item.get("state") == "open"
                 else "closed",
                 "repository": repository, "pull_request": item},
                config=config))
        else:
            land(writer.github_webhook(
                "issues",
                {"action": "opened" if item.get("state") == "open"
                 else "closed",
                 "repository": repository, "issue": item},
                config=config))
    without_issue = 0
    for comment in sorted(pull["comments"],
                          key=lambda c: int(c.get("id") or 0)):
        number = _issue_number(comment)
        issue = by_number.get(number) if number is not None else None
        if issue is None:
            without_issue += 1
            continue
        land(writer.github_webhook(
            "issue_comment",
            {"action": "created", "repository": repository,
             "issue": issue, "comment": comment},
            config=config,
            observed_at=parse_ts(str(comment.get("created_at") or ""))))
    # The documents land after the corpus walk (GR
    # #1883), through the documents writer on the
    # repository row the walk stands: each form the
    # pull read, on its (repository, path) key. A
    # document the platform positively stated absent
    # lands no row — the read's omission form.
    repo_row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        tuple(repo.split("/", 1))).fetchone()
    documents_landed = 0
    if repo_row is not None:
        for path, form in (pull.get("documents") or {}).items():
            upsert_repo_document(
                db, int(repo_row[0]), path, str(form["body"]),
                sha=str(form.get("sha") or ""))
            documents_landed += 1
    # The landing commits as it returns (GR #1889):
    # the writer's acts committed as they landed; the
    # documents' upserts ride the connection's open
    # transaction, and this commit closes it — the
    # corpus stands committed whole, the counts below
    # read it as it stands, and any step that follows
    # in the populate command's course (the read
    # layer's application) opens transactions of its
    # own, so no later act asks for its locks inside
    # the pull's.
    db.commit()
    counts = {"comments_without_issue": without_issue, "writes": writes,
              "documents_landed": documents_landed,
              "documents_absent": list(pull.get("documents_absent") or [])}
    if repo_row is not None:
        repo_id = int(repo_row[0])
        for table, key in (("issues", "issues_rows"),
                           ("pull_requests", "pull_requests_rows")):
            counts[key] = int(db.execute(
                f"SELECT count(*) FROM {table} WHERE repository_id = %s",
                (repo_id,)).fetchone()[0])
        counts["label_rows"] = int(db.execute(
            "SELECT count(*) FROM issue_labels WHERE issue_id IN"
            " (SELECT id FROM issues WHERE repository_id = %s)",
            (repo_id,)).fetchone()[0])
        counts["documents_rows"] = int(db.execute(
            "SELECT count(*) FROM repo_documents"
            " WHERE repository_id = %s",
            (repo_id,)).fetchone()[0])
        counts["claims_standing"] = int(db.execute(
            "SELECT count(*) FROM issues WHERE repository_id = %s"
            " AND claimed_by IS NOT NULL", (repo_id,)).fetchone()[0])
    return counts


def complete_heal(db, repo: str, records: list[dict]) -> int:
    """The undated heal's completion (GR #1917): the
    landing above heals each re-read record's own
    table through the standing dispatch — a plain
    issue's row by its issues delivery, a pull
    request's by its. A pull request that also
    stands in ``issues`` (the commented pull
    requests, which stand there by the comment
    deliveries' upserts) carries its stamps in that
    row too, and no delivery in the heal's course
    writes it. This act writes exactly those rows,
    through the write side's own issue upsert — the
    form the comment path lands them by — and only
    where the row still stands undated after the
    landing: a dated row is never rewritten here.
    Returns the rows written; the act commits as it
    returns, as the landing does."""
    owner, _, name = repo.partition("/")
    repo_row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        (owner, name)).fetchone()
    if repo_row is None:
        return 0
    repo_id = int(repo_row[0])
    written = 0
    for record in records:
        if "pull_request" not in record:
            continue
        number = int(record["number"])
        row = db.execute(
            "SELECT opened_at, updated_at FROM issues"
            " WHERE repository_id = %s AND number = %s",
            (repo_id, number)).fetchone()
        if row is None or (row[0] is not None and row[1] is not None):
            continue
        upsert_issue(db, repo_id, record)
        written += 1
    db.commit()
    return written


def complete_divergence(db, repo: str, records: list[dict]) -> int:
    """The divergence leg's completion (GR #2478): a
    pull request's own landing writes its
    pull_requests row through the standing dispatch,
    and its issues row — where a comment delivery
    stood one — is written by no delivery in the
    leg's course, so a merged pull request can leave
    its issues row standing open behind it. This act
    writes exactly those rows, through the write
    side's own issue upsert — the form the comment
    path lands them by — and only where the row
    still stands open against a record that stands
    closed: a row standing as the record stands is
    never rewritten here. Returns the rows written;
    the act commits as it returns, as the landing
    does."""
    owner, _, name = repo.partition("/")
    repo_row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        (owner, name)).fetchone()
    if repo_row is None:
        return 0
    repo_id = int(repo_row[0])
    written = 0
    for record in records:
        if "pull_request" not in record:
            continue
        if str(record.get("state") or "") == "open":
            continue
        number = int(record["number"])
        row = db.execute(
            "SELECT state FROM issues"
            " WHERE repository_id = %s AND number = %s",
            (repo_id, number)).fetchone()
        if row is None or str(row[0]) != "open":
            continue
        upsert_issue(db, repo_id, record)
        written += 1
    db.commit()
    return written


def divergence_reconciliation(db, repo: str, board_open: list[dict],
                              divergent: list[int], absent: list[int],
                              re_read: int, standing_open: int) -> dict:
    """The divergence leg's reconciliation (GR
    #2478): the divergence was read off the tables
    and the board's open set at the catch-up's start;
    the verdict is read off the tables again after
    the landing, by the same read — the numbers that
    still stand divergent are the leg's remainder,
    stated by number, never summarized away. A
    number the platform stated absent stands named
    as absent: its row's true state stands nowhere
    to be read, and the full re-pull reconciles it,
    as it reconciles a hard deletion under the gap
    form. ``healed`` names the divergent numbers the
    landing reconciled — the leg's own landings and
    the gap's, read together, since the one populate
    lands them in one act."""
    from .pull import read_divergent_numbers

    remaining = read_divergent_numbers(db, repo, board_open)
    remaining_divergent = [n for n in divergent if n in set(remaining)]
    healed = [n for n in divergent
              if n not in set(remaining_divergent)
              and n not in set(absent)]
    return {
        "form": "standing-open-divergence",
        "standing_open": standing_open,
        "board_open": len(board_open),
        "divergent": list(divergent),
        "re_read": re_read,
        "absent_on_platform": list(absent),
        "healed": healed,
        "remaining_divergent": remaining_divergent,
        "reconciled": not remaining_divergent,
    }


def heal_reconciliation(db, repo: str, eligible: list[int],
                        absent: list[int], re_read: int) -> dict:
    """The undated heal's reconciliation (GR #1917):
    eligibility was read off the tables at the
    catch-up's start; the verdict is read off them
    again after the landing — the numbers of the
    eligible set that still stand undated, in
    either table, are the heal's remainder, stated
    by number, never summarized away. A number the
    platform stated absent stands named as absent:
    its row's stamps stand nowhere to be read, and
    the full re-pull reconciles it, as it reconciles
    a hard deletion under the gap form."""
    from .pull import read_undated_numbers

    still = set(read_undated_numbers(db, repo))
    remaining = [n for n in eligible if n in still]
    return {
        "form": "undated-eligibility",
        "eligible": len(eligible),
        "re_read": re_read,
        "absent_on_platform": list(absent),
        "remaining_undated": remaining,
        "reconciled": not remaining,
    }


def gap_reconciliation(db, repo: str, pull: dict) -> dict:
    """A gap pull's reconciliation (GR #1802): the whole
    corpus's totals are not the gap's to assert — the
    standing corpus already stands in the tables — so
    the gap's verdict is its own: every record the gap
    pulled stands in the tables by its natural key (a
    plain issue in ``issues``, a pull request in
    ``pull_requests``), and the watermark the tables
    stand at after the landing is stated beside the one
    the pull read. The comments' leg reconciles in the
    landing's counts, as the full form's does — a
    comment is not state, and its landing is the claim
    derivation's, counted there."""
    owner, _, name = repo.partition("/")
    repo_row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        (owner, name)).fetchone()
    standing = 0
    if repo_row is not None:
        repo_id = int(repo_row[0])
        for item in pull["issues"]:
            table = ("pull_requests" if "pull_request" in item
                     else "issues")
            row = db.execute(
                f"SELECT 1 FROM {table}"
                " WHERE repository_id = %s AND number = %s",
                (repo_id, int(item["number"]))).fetchone()
            standing += 1 if row is not None else 0
    after = read_watermark(db, repo)
    return {
        "form": "gap",
        "gap_records": len(pull["issues"]),
        "standing_by_natural_key": standing,
        "watermark_after": _iso(after) if after is not None else None,
        "reconciled": standing == len(pull["issues"]),
    }
