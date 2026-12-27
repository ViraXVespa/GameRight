from __future__ import annotations
import time
from datetime import datetime, timezone
from ..domainwrite import (
    DESIGN_DOCUMENTS, DomainWriter, upsert_repo_document,
)
from .corpus import COMMENTS_ENDPOINT, CorpusFetcher, ENDPOINTS, ISSUES_ENDPOINT


def _iso(stamp: datetime) -> str:
    """A watermark as the platform's ``since`` states
    it: UTC, second precision, the Zulu form — the
    corpus's own stamps are second-precision, so the
    bound loses nothing by the form."""
    return stamp.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_watermark(db, repo: str) -> datetime | None:
    """The watermark (GR #1802): the newest ``updated_at``
    the repo's landed corpus already stands at — the
    issues table's standing maximum for the repo, read
    from the domain tables themselves. None where the
    corpus carries no stamp: a corpus landed before the
    tables carried ``updated_at`` states no bound, and
    the catch-up names that rather than guessing one."""
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT max(i.updated_at) FROM issues i"
        " JOIN repositories r ON r.id = i.repository_id"
        " WHERE r.owner = %s AND r.name = %s",
        (owner, name)).fetchone()
    return row[0] if row else None


def read_undated_numbers(db, repo: str) -> list[int]:
    """The undated heal's eligibility (GR #1917): the
    numbers whose standing rows — in either corpus
    table — carry no ``opened_at`` or no
    ``updated_at``. A row landed without its stamps
    (a migration's carry is the standing specimen)
    has no key the watermark bound can reach it by:
    the bound asks the platform for records updated
    since the standing maximum, and an undated row's
    true stamp is exactly what stands missing. The
    catch-up therefore reads eligibility off the
    tables themselves, as it reads the watermark —
    a number is eligible because its row stands
    undated, never because its true record is
    guessed at. Empty where every row stands dated,
    which is the standing case: the leg then asks
    nothing and lands nothing, and states so."""
    owner, _, name = repo.partition("/")
    numbers: set[int] = set()
    for table in ("issues", "pull_requests"):
        rows = db.execute(
            f"SELECT t.number FROM {table} t"
            " JOIN repositories r ON r.id = t.repository_id"
            " WHERE r.owner = %s AND r.name = %s"
            " AND (t.opened_at IS NULL OR t.updated_at IS NULL)",
            (owner, name)).fetchall()
        numbers.update(int(row[0]) for row in rows)
    return sorted(numbers)


def pull_undated(repo: str, fetcher: CorpusFetcher,
                 numbers: list[int]) -> dict:
    """The undated heal's pull (GR #1917): each
    eligible number re-read from the platform by
    number, regardless of any watermark — one
    request per number, recorded as it is made,
    like every request the pull issues. A number
    the platform positively states absent (a hard
    deletion) is named in ``absent`` and lands
    nothing, under the standing rule. The records
    land through the standing landing, in the one
    populate the catch-up performs."""
    requests: list[dict] = []
    records: list[dict] = []
    absent: list[int] = []
    for number in numbers:
        record = fetcher.fetch_issue(repo, number)
        requests.append({
            "endpoint": f"repos/{repo}/issues/{number}",
            "page": 1, "items": 1 if record is not None else 0})
        if record is None:
            absent.append(number)
        else:
            records.append(record)
    return {"issues": records, "requests": requests,
            "absent": absent}


def pull_corpus(repo: str, fetcher: CorpusFetcher, *,
                since: str | None = None) -> dict:
    """One pass over the two endpoints for one repo: the
    corpus whole, with the pull's own record — every
    request issued, by endpoint and page, and the rate
    counter's readings taken around it. The counter is
    read twice (before the first page, after the last);
    those two reads are the measurement's, named in the
    manifest as such, never counted among the pull's
    requests.

    Under ``since`` (GR #1802) the pass is the catch-up's
    gap pull: the same two endpoints asked with the
    platform's own delta parameter at the bound, walked
    and counted the same way — the pull with a bound,
    not a second pull. The requests the record states
    are the bound endpoints actually asked, so the
    pull's shape stands proved by its own record.

    The design documents ride the same pass (GR #1883):
    the set the status read names, one contents request
    per document, counted in the record like every
    request the pull issues. Documents carry no
    watermark and the platform states no delta for
    them, so the gap form re-reads the set whole —
    the pull with a bound on its corpus endpoints and
    the documents whole beside it, each form stated
    as its own."""
    requests: list[dict] = []
    pages_by_endpoint: dict[str, list[list[dict]]] = {}
    rate_before = fetcher.rate_remaining()
    started = time.monotonic()
    for template in ENDPOINTS:
        endpoint = template.format(repo=repo)
        if since is not None:
            endpoint = f"{endpoint}&since={since}"
        pages = fetcher.fetch_pages(endpoint)
        pages_by_endpoint[template] = pages
        for number, page in enumerate(pages, start=1):
            requests.append({"endpoint": endpoint, "page": number,
                             "items": len(page)})
    documents: dict[str, dict] = {}
    documents_absent: list[str] = []
    for path in DESIGN_DOCUMENTS:
        form = fetcher.fetch_document(repo, path)
        requests.append({
            "endpoint": f"repos/{repo}/contents/{path}",
            "page": 1, "items": 1 if form is not None else 0})
        if form is None:
            documents_absent.append(path)
        else:
            documents[path] = form
    seconds = time.monotonic() - started
    rate_after = fetcher.rate_remaining()
    issues = [item for page in pages_by_endpoint[ISSUES_ENDPOINT]
              for item in page]
    comments = [item for page in pages_by_endpoint[COMMENTS_ENDPOINT]
                for item in page]
    return {
        "repo": repo,
        "issues": issues,
        "comments": comments,
        "documents": documents,
        "documents_absent": documents_absent,
        "requests": requests,
        "rate_before": rate_before,
        "rate_after": rate_after,
        "seconds": seconds,
        "since": since,
    }
