from __future__ import annotations
from ..domainwrite import (
    DESIGN_DOCUMENTS, DomainWriter, upsert_repo_document,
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
