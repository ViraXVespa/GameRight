from __future__ import annotations
import time
from datetime import datetime, timezone
from ..domainwrite import (
    DESIGN_DOCUMENTS, DomainWriter, upsert_repo_document,
)
from .corpus import (
    COMMENTS_ENDPOINT, CorpusFetcher, ENDPOINTS, ISSUES_ENDPOINT,
    OPEN_SET_ENDPOINT, PULL_COMMITS_ENDPOINT, SUB_ISSUES_ENDPOINT,
)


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


def read_open_numbers(db, repo: str) -> list[int]:
    """The standing open numbers (GR #2478): the
    numbers whose rows stand open in either corpus
    table — the divergence leg's table side. A row
    standing open is a row whose terminal transition,
    if the board has made it, the layer cannot prove
    it heard: the close is the one transition that
    draws no further delivery to carry it, so an open
    row's standing is exactly the set a lost delivery
    can leave divergent. Eligibility is read off the
    tables, as the undated heal's is — a number is
    eligible because its row stands open, never
    because its true record is guessed at."""
    owner, _, name = repo.partition("/")
    numbers: set[int] = set()
    for table in ("issues", "pull_requests"):
        rows = db.execute(
            f"SELECT t.number FROM {table} t"
            " JOIN repositories r ON r.id = t.repository_id"
            " WHERE r.owner = %s AND r.name = %s"
            " AND t.state = 'open'",
            (owner, name)).fetchall()
        numbers.update(int(row[0]) for row in rows)
    return sorted(numbers)


def pull_open_set(repo: str, fetcher: CorpusFetcher) -> dict:
    """The board's open set, read whole (GR #2478):
    the issues endpoint asked for the open state
    alone, walked and counted like every pull — each
    page a request in the act's own record. The set
    is the divergence read's ground, not a landing:
    its records land only where the read finds them
    divergent, so a catch-up over a house in agreement
    lands nothing from this leg and states so."""
    endpoint = OPEN_SET_ENDPOINT.format(repo=repo)
    pages = fetcher.fetch_pages(endpoint)
    requests = [{"endpoint": endpoint, "page": number,
                 "items": len(page)}
                for number, page in enumerate(pages, start=1)]
    records = [item for page in pages for item in page]
    return {"issues": records, "requests": requests}


def read_divergent_numbers(db, repo: str,
                           board_open: list[dict]) -> list[int]:
    """The divergence read (GR #2478): the numbers
    whose standing state the board's open set
    contradicts, read off the tables against the set.
    A number is divergent where —

    - the board holds it open and the tables hold no
      row for it (its opening delivery was the lost
      one), or a row whose ``updated_at`` the board's
      record has moved past (a later transition's
      delivery was lost, the close among them where
      the record has since moved again); or
    - the tables hold it open — in either corpus
      table — and the board's open set does not carry
      it: its terminal transition stands made on the
      board and unheard in the layer, or the platform
      has deleted it, which the by-number re-read
      states.

    The read is the leg's verdict as well as its
    eligibility: run again after the landing, it
    names what still stands divergent, in the heal
    reconciliation's form."""
    owner, _, name = repo.partition("/")
    board = {int(item["number"]): item for item in board_open}
    standing: dict[int, dict] = {}
    for table in ("issues", "pull_requests"):
        rows = db.execute(
            f"SELECT t.number, t.state, t.updated_at FROM {table} t"
            " JOIN repositories r ON r.id = t.repository_id"
            " WHERE r.owner = %s AND r.name = %s",
            (owner, name)).fetchall()
        for number, state, updated in rows:
            entry = standing.setdefault(
                int(number), {"states": set(), "updated_at": None})
            entry["states"].add(str(state))
            if updated is not None and (
                    entry["updated_at"] is None
                    or updated > entry["updated_at"]):
                entry["updated_at"] = updated
    divergent: set[int] = set()
    for number, record in board.items():
        entry = standing.get(number)
        if entry is None:
            divergent.add(number)
            continue
        stamp = str(record.get("updated_at") or "")
        if entry["updated_at"] is None or _iso(entry["updated_at"]) != stamp:
            divergent.add(number)
    for number, entry in standing.items():
        if "open" in entry["states"] and number not in board:
            divergent.add(number)
    return sorted(divergent)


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


def read_standing_relations(db, repo: str) -> dict[int, int]:
    """The standing parentage (GR #2870): each child
    number the layer parents, against its parent's
    number — read off the issues table's own
    ``parent_id``, resolved to numbers in the same
    repo. This is the relations leg's table side: the
    standings the board's read is reconciled against.
    A child whose parent row stands in another repo
    (the handler's cross-repo form) resolves through
    that row's own number; parentage is a relation
    between numbers here, as the board states it."""
    owner, _, name = repo.partition("/")
    rows = db.execute(
        "SELECT i.number, p.number FROM issues i"
        " JOIN repositories r ON r.id = i.repository_id"
        " JOIN issues p ON p.id = i.parent_id"
        " WHERE r.owner = %s AND r.name = %s",
        (owner, name)).fetchall()
    return {int(child): int(parent) for child, parent in rows}


def pull_board_relations(db, repo: str, fetcher: CorpusFetcher,
                         board_open: list[dict]) -> dict:
    """The board's parentage, read at its source (GR
    #2870): for each candidate parent, the sub-issue
    list read whole — each page a request in the act's
    own record, as every pull records its pages. The
    candidates are read off the two standings, never
    guessed: the board-open records whose own summary
    states children stand on the board, and the
    parents the layer already stands — the second set
    is what lets the leg see a removal, whose parent
    may stand closed or childless on the board by the
    time the leg reads. A standing parent the board's
    open set does not carry is re-read by number in
    the undated heal's read form, so a parent the
    platform states absent is named, not silently
    dropped from the read. Returns the board's
    relations as child number against parent number,
    the requests issued, and the absent parents."""
    standing = read_standing_relations(db, repo)
    candidates: set[int] = set(standing.values())
    for item in board_open:
        summary = item.get("sub_issues_summary") or {}
        if int(summary.get("total") or 0) > 0:
            candidates.add(int(item["number"]))
    open_numbers = {int(item["number"]) for item in board_open}
    open_records = {int(item["number"]): item for item in board_open}
    requests: list[dict] = []
    relations: dict[int, int] = {}
    records: dict[int, dict] = {}
    absent: list[int] = []
    for parent in sorted(candidates):
        if parent in open_records:
            records[parent] = open_records[parent]
        elif parent in standing.values():
            record = fetcher.fetch_issue(repo, parent)
            requests.append({
                "endpoint": f"repos/{repo}/issues/{parent}",
                "page": 1,
                "items": 1 if record is not None else 0})
            if record is None:
                absent.append(parent)
                continue
            records[parent] = record
        endpoint = SUB_ISSUES_ENDPOINT.format(repo=repo, number=parent)
        pages = fetcher.fetch_sub_issues(repo, parent)
        if pages is None:
            absent.append(parent)
            continue
        for number, page in enumerate(pages, start=1):
            requests.append({"endpoint": endpoint, "page": number,
                             "items": len(page)})
            for child in page:
                relations[int(child["number"])] = parent
                records[int(child["number"])] = child
    # The removal direction's records: a standing child
    # of a read parent that the board's read does not
    # carry is a removal candidate, and its clearing
    # delivery — like every delivery — carries the
    # child's own record, so the leg re-reads it by
    # number here, in the heal's read form. A child the
    # board still carries needs no second read: its
    # record stands in the parent's list above.
    for child, parent in sorted(standing.items()):
        if parent not in candidates or child in records:
            continue
        if relations.get(child) == parent:
            continue
        record = fetcher.fetch_issue(repo, child)
        requests.append({
            "endpoint": f"repos/{repo}/issues/{child}",
            "page": 1, "items": 1 if record is not None else 0})
        if record is not None:
            records[child] = record
    return {"relations": relations, "requests": requests,
            "absent": sorted(set(absent)),
            "parents_read": sorted(candidates),
            "records": records}


def read_divergent_relations(db, repo: str,
                             board_relations: dict[int, int],
                             parents_read: list[int]) -> list[int]:
    """The relations read (GR #2870): the child numbers
    whose standing parentage the board's read
    contradicts, in either direction — a child the
    board parents whose row stands parentless or
    parented elsewhere (its relation's delivery was
    the refused one), and a child the layer parents
    under a parent the leg read whose board children
    do not carry it (the relation stands removed on
    the board, its clearing delivery the refused
    one). Only parents the leg read ground the second
    direction: a standing parent outside the read
    states nothing either way. The read is the leg's
    verdict as well as its eligibility: run again
    after the landing, against the same board read,
    it names what still stands divergent."""
    standing = read_standing_relations(db, repo)
    divergent: set[int] = set()
    for child, parent in board_relations.items():
        if standing.get(child) != parent:
            divergent.add(child)
    read_set = set(parents_read)
    for child, parent in standing.items():
        if parent in read_set and board_relations.get(child) != parent:
            divergent.add(child)
    return sorted(divergent)


#: The landing leg's per-run bound (GR #2869): the
#: landings one catch-up attempts, newest first. The
#: leg's first live cycle measured the era's backlog
#: at 216 entry-less landings — two platform reads
#: each — and the runner's 480-second bound killed
#: the cycle before anything landed: a leg that
#: cannot finish inside the cadence's budget lands
#: nothing at all. The bound is that budget made
#: explicit in the leg's own form. The slice's order
#: is the leg's purpose stated as an order: a
#: landing's link is written when it lands, so the
#: newest landings are attempted first — the first
#: bounded cycle priced the oldest-first form, whose
#: slice stood 37-for-40 unnamed (the era's early
#: population names no card in any read form, and
#: staying entry-less it would have held the slice's
#: front forever, the batch landings behind it never
#: reached). The deferred stand by number in every
#: reconciliation; the steady-state inflow — a few
#: merges an interval — stands far under the bound.
LANDINGS_PER_RUN = 40


def read_entryless_landings(db, repo: str, *,
                            limit: int | None = None) -> dict:
    """The landing leg's eligibility (GR #2869): the
    merged pull requests standing with no verification
    entry at all — the landings whose card-to-PR link
    no delivery wrote. The set is bounded by the
    layer's own era: a pull request merged before the
    repo's first standing entry entered predates the
    link's machinery, and its entry-less standing is
    the record's true state, not a loss the leg may
    rewrite — so eligibility opens at the earliest
    standing entry's ``entered_at`` and names every
    merged, entry-less pull request at or after it.
    Where no entry stands in the repo at all the era
    has not opened and the leg asks nothing. Read off
    the tables, as every leg's eligibility is.

    The run's slice is the newest ``limit`` of the
    set, in merge order (``LANDINGS_PER_RUN`` where
    no limit is named): the era's whole backlog is
    stated in ``eligible_total``, and the numbers
    beyond the slice are the leg's deferred — the
    reconciliation names them by number, every run,
    so a deferred landing's standing is never a
    silent one."""
    if limit is None:
        limit = LANDINGS_PER_RUN
    owner, _, name = repo.partition("/")
    repo_row = db.execute(
        "SELECT id FROM repositories WHERE owner = %s AND name = %s",
        (owner, name)).fetchone()
    if repo_row is None:
        return {"era_open": False, "numbers": [], "eligible_total": 0}
    repo_id = int(repo_row[0])
    era = db.execute(
        "SELECT min(v.entered_at) FROM issue_verifications v"
        " JOIN pull_requests p ON p.id = v.pull_request_id"
        " WHERE p.repository_id = %s", (repo_id,)).fetchone()
    if era is None or era[0] is None:
        return {"era_open": False, "numbers": [], "eligible_total": 0}
    rows = db.execute(
        "SELECT p.number FROM pull_requests p"
        " WHERE p.repository_id = %s AND p.merged_at IS NOT NULL"
        " AND p.merged_at >= %s"
        " AND NOT EXISTS (SELECT 1 FROM issue_verifications v"
        " WHERE v.pull_request_id = p.id)"
        " ORDER BY p.merged_at DESC, p.number DESC",
        (repo_id, era[0])).fetchall()
    numbers = [int(row[0]) for row in rows]
    return {"era_open": True,
            "numbers": numbers[:limit],
            "eligible_total": len(numbers)}


def pull_entryless_landings(repo: str, fetcher: CorpusFetcher,
                            numbers: list[int]) -> dict:
    """The landing leg's pull (GR #2869): each eligible
    pull request re-read from the platform — its own
    record by number, from the pulls endpoint (the
    pull request's own record form, carrying the body
    the merge delivery read and the merge commit's
    sha; the issues endpoint's form of the number
    states no sha, and entries written from it stood
    with the sha blank until this read took the
    record's own form), and its commits whole, paged
    and counted like every pull — the two reads the
    standing link is derived from: the body's naming
    lines, and the batch form's naming in its
    commits. A number the platform positively states
    absent is named in ``absent`` and lands nothing,
    under the standing rule."""
    requests: list[dict] = []
    landings: list[dict] = []
    absent: list[int] = []
    for number in numbers:
        record = fetcher.fetch_pull(repo, number)
        requests.append({
            "endpoint": f"repos/{repo}/pulls/{number}",
            "page": 1, "items": 1 if record is not None else 0})
        if record is None:
            absent.append(number)
            continue
        endpoint = PULL_COMMITS_ENDPOINT.format(
            repo=repo, number=number)
        pages = fetcher.fetch_pull_commits(repo, number)
        commits: list[dict] = []
        if pages is None:
            absent.append(number)
            continue
        for page_number, page in enumerate(pages, start=1):
            requests.append({"endpoint": endpoint,
                             "page": page_number,
                             "items": len(page)})
            commits.extend(page)
        landings.append({"number": number, "record": record,
                         "commits": commits})
    return {"landings": landings, "requests": requests,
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
