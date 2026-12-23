"""Corpus population at initialization (GR #1772): the
GitHub ingress's initialization act.

The Author's direction, verbatim (2026-12-22): "Should
probably be incorporated into GameRight for signal
server initialization." The thing she means is the
one-pass corpus pull the house ran that night on her
approval — a repository's full issue corpus in a single
pass over two paginated endpoints, held locally with a
manifest — and this module is that pull as a shipped
capability: at a signal server's initialization, the
corpus populates the domain tables once, and from that
act on the signals keep them current.

**The charter is the boundary law's two cases.** The
GitHub boundary (GR #1722, the write side's statement of
it) holds outbound querying to exactly two cases —
populating a new server, and catching up after an
outage — and this module is those two cases given a
standing form, and nothing else: no writer here answers
a question, no schedule repeats the pull, and after
initialization currency is the signals' alone. The
per-question query is the anti-pattern the ruling
names; the pull's whole shape is its opposite — two
endpoints, paginated whole, one pass.

**The pull.** Two endpoints, as the specimen pulled
them: the repository's issues in all states (pull
requests among them, as that endpoint carries them) and
the repository's issue comments whole — and, since GR
#1883, the repository's design documents beside them,
one contents request each: the status packet's db read
draws the roadmap and the door counts from those rows,
and a population that landed no documents would stand
the new server's read unable to answer. The fetcher is a
seam (:class:`CorpusFetcher`): the shipped form
(:class:`GhCorpusFetcher`) reads through the house's
standing ``gh`` access, page by page; a test's fetcher
serves a recorded corpus and records the requests it
was handed, so the pull's request shape — the two
endpoints' pages and nothing else — is a provable fact,
not a reading of the code. One change from the specimen
stands deliberate: the specimen pulled with
``gh api --paginate``, whose output merges the pages
into a single array per endpoint, so the page count —
the pull's cost in requests — is unobservable in its
own output (the specimen's ~53 pages were arithmetic
from the totals, and its ~10-call counter delta was
never checked against them). The shipped fetcher
requests each page itself, so every request it issues
is a counted fact of the act itself — and the pages are
walked by the answers' Link headers, not by page
numbers the fetcher constructs: the page-parameter
form this build first shipped (GR #1772) is refused by
GitHub once a dataset passes its threshold (HTTP 422 at
GameRight's eleventh issues page, the refusal naming
cursor-based pagination as the form; GR #1801), so the
walk follows each answer's Link header — the server's
own statement of where the next page stands — and
issues that request explicitly, counted like every
other. The header's stated form differs by endpoint
(the issues endpoint names an ``after`` cursor; the
comments endpoint names the next page's URL whole),
and the walk takes each as stated.

**The landing is the write side's own forms.** Nothing
here writes a domain row by a path of its own: each
corpus record lands as the delivery the ingress would
have received for it, judged by
``domainwrite.DomainWriter`` — a plain issue as an
``issues`` delivery, a pull request as a
``pull_request`` delivery, and every comment, in the
order it was made, as an ``issue_comment`` delivery
against its issue's corpus record. So the population
stands in the tables exactly as the signals would have
stood it: issues and pull_requests on their natural
keys, labels as the records state them, and the
relations the payloads carry — the claim movements the
comments carry, taken and released in their own order
under the one derivation that judges both layers. A
comment whose issue stands outside the pulled corpus
lands nothing and is counted, never guessed at. The
notices the writer fires at each commit are the
design's own: at a fresh server's initialization no
listener stands yet, and a catch-up's notices wake the
standing consumers to re-read, which is what a notice
is for.

**The manifest states the measured cost.** The
specimen's manifest recorded a rate-counter delta of
~10 calls against ~53 pages actually fetched, and that
figure stood unverified — a shared pool's counter moves
for every consumer drawing on it, and its delta over a
window is not any one pull's cost. The shipped manifest
therefore counts what the pull itself does: every
request it issues, by endpoint and page, is recorded as
it is made, and that count is the pull's cost, stated
as ``requests_issued``. The rate counter is still read
before and after — two measurement calls, named as the
measurement's own in the manifest — and its readings
stand in the manifest as the observation they are,
beside the count they do not replace. The specimen's
figure is named in the manifest as superseded by this
measurement, so no number ships unmeasured.

**The catch-up takes a watermark form (GR #1802).**
The outage case is not a second full pull: a catch-up
is bounded by the outage's length, and a whole-corpus
re-pull spends the whole corpus's cost to close a gap
that may hold a handful of records. The bound is the
**watermark** — the newest ``updated_at`` the repo's
landed corpus already stands at, read from the domain
tables themselves at the catch-up's start (the issues
table's standing maximum; the comments' landing is
judged against the same instant). No new store: the
tables are the record of what has landed, and the
watermark is a fact read off them — a fact the corpus
rows carry from this build, the write side's upserts
landing each record's own ``updated_at`` monotonically
beside its state. A gap pull asks the two endpoints
with ``since=<watermark>`` — the platform's own delta
parameter — walked by the same Link-header form and
counted the same way, and lands through the standing
landing unchanged: a gap pull is the pull with a
bound, not a second landing path. The bound is
inclusive and the landing idempotent by natural key,
so the boundary records re-land harmlessly — the
overlap is the form's correctness margin, deliberately
paid (a page or two) in place of the full walk. The
landing walks the corpus in ``updated_at`` order, so
the tables' standing maximum is always a landed
prefix's maximum: an act interrupted mid-landing
leaves the watermark at a record that stands, and
everything unlanded stands after the bound. What the
form does not close, named: a hard deletion leaves no
record to update and no pull short of the full walk
sees it, and a gap comment whose issue stands outside
the gap is counted and lands nothing, under the
standing rule — the full re-pull reconciles both.

**Initialization, and the catch-up.** :func:`initialize`
is the setup act's per-repo step: it stands the schema
(``domainschema.apply_schema``, the schema's own
one-act form) and populates the repo where it stands
unpopulated — the new-server case, decided from the
tables' own state. A repo already populated is named
and left alone: re-pulling a standing server would
make the pull a schedule, which the charter forbids.
The whole act — schema, population, read layer — is
the setup act's: a deployment's stand-up names it
(``setup.run_setup``, where the deployment declares
the domain layer by its ``domain_init`` declaration),
and the operator's ``signal populate`` command
performs it, at stand-up and after. The outage case
is the operator's explicit act — :func:`populate`
itself, or the command's ``--catch-up`` — because
only the operator knows a gap stands; it takes the
watermark form above. Where no watermark stands — a
corpus landed before the tables carried ``updated_at``
— the catch-up refuses in plain words rather than
guessing a bound, and names its cure: the full
re-pull, the command's ``--full``, the reconciliation
of last resort, which lands the corpus whole (its
``updated_at`` with it) and is not the catch-up's
shape. The pull is idempotent by the write side's
natural keys, so a catch-up re-lands current state
whole and double-records nothing.

**The serve's startup takes no part (GR #1834).** The
Author's sentence defines the serve's startup whole:
"You poll the state and then your steps are done.
Page ready." An earlier form ran the initialization
as the serve's first act, before the endpoint served;
that made population a step of serving, and it is
struck: starting the serve stands no schema, fills no
repo, and enumerates none — the state the serve polls
is the setup act's product, and a database the setup
act has not initialized is met by the setup act's own
refusal or readiness, never by the serve quietly
populating it. Standing the capability up on the live
deployment is the cutover's act (GR #1769), not this
build's.

The draft's four open questions stand open: the corpus
is processed into domain rows and not retained as a raw
intake (the first question), and none of the other
three is touched.
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from typing import Protocol

from . import domainschema
from .domainwrite import (
    DESIGN_DOCUMENTS, DomainWriter, upsert_repo_document,
)
from .githubadapter import AdapterConfig, parse_ts

#: The pull's two endpoints, in pull order: the
#: repository's issues in all states (pull requests
#: among them), then its issue comments whole. These
#: two, paginated, are the pull's whole request shape.
ISSUES_ENDPOINT = "repos/{repo}/issues?state=all&per_page=100"
COMMENTS_ENDPOINT = "repos/{repo}/issues/comments?per_page=100"
ENDPOINTS = (ISSUES_ENDPOINT, COMMENTS_ENDPOINT)

#: What the specimen's manifest recorded and this
#: measurement supersedes, named so the supersession
#: stands in every manifest the shipped form writes.
SPECIMEN_FIGURE = (
    "the specimen manifest's core_calls_approx (~10 calls "
    "against ~53 pages), unverified — superseded by direct "
    "request counting: the counter is the shared pool's and "
    "its delta is not the pull's cost"
)


class DomainInitError(ValueError):
    """An initialization refusal in plain words: the act
    names what it cannot do rather than half-doing it."""


class CorpusFetcher(Protocol):
    """The pull's read seam: pages in, and the rate
    counter's reading. A fetcher hands back each
    endpoint's pages in order, one list per page; the
    pull records every page it is handed as one request
    issued, so a fetcher that invents a request shape
    the pull did not ask for has nowhere to hide it."""

    def fetch_pages(self, endpoint: str) -> list[list[dict]]:
        ...

    def fetch_document(self, repo: str, path: str) -> dict | None:
        """One design document's standing form — its
        body and its blob sha — or None where the
        platform positively states the repository
        carries no such document (GR #1883)."""
        ...

    def rate_remaining(self) -> int | None:
        ...


#: The next page's place in an answer's Link header:
#: the header names each relation's URL in angle
#: brackets, and the walk reads the ``next`` relation's
#: URL out of it — the server's own statement of where
#: the next page stands, followed as stated, never
#: constructed here.
_NEXT_LINK = re.compile(r'<([^>]+)>\s*;\s*rel="next"')
_AFTER_CURSOR = re.compile(r"[?&]after=([^&]+)")


def _split_response(stdout: str) -> tuple[str, str]:
    """An ``--include`` answer in its two parts: the
    response's headers and its body, divided where the
    header block ends. The status line and headers end
    with carriage returns the body does not carry raw,
    so the first blank line of either spelling is the
    boundary; an answer with no boundary stands as all
    body, which the caller's read judges."""
    crlf = stdout.find("\r\n\r\n")
    lf = stdout.find("\n\n")
    if crlf != -1 and (lf == -1 or crlf < lf):
        return stdout[:crlf], stdout[crlf + 4:]
    if lf != -1:
        return stdout[:lf], stdout[lf + 2:]
    return "", stdout


def _next_url(headers: str, endpoint: str) -> str | None:
    """The next page's request, read from the answer's
    Link header — or None where the header names no
    next page, which is the walk's end: the server's
    own statement that the dataset stands whole in the
    pages already read. The header's stated form
    differs by endpoint, and the walk takes each as
    stated: the issues endpoint's next URL carries its
    ``after`` cursor — the cursor is the server's own
    opaque value, carried back exactly as stated on the
    endpoint the pull named — while the comments
    endpoint's next URL carries no cursor, and stands
    as the request whole, the form the specimen's
    ``--paginate`` pull followed to the corpus's end."""
    for line in headers.splitlines():
        if not line.lower().startswith("link:"):
            continue
        match = _NEXT_LINK.search(line)
        if not match:
            continue
        stated = match.group(1)
        after = _AFTER_CURSOR.search(stated)
        if after:
            return f"{endpoint}&after={after.group(1)}"
        return stated
    return None


class GhCorpusFetcher:
    """The shipped fetcher: the specimen's own route —
    ``gh api`` over the house's standing access — with
    each page requested by the fetcher itself, so a
    page is one request and the count is the act's own
    record, not a counter's inference or arithmetic from
    the totals. (The specimen's ``--paginate`` merges
    the pages into one array per endpoint; nothing in
    its output states how many requests it made, which
    is how its cost figure stood unverified.) The walk
    follows the answers' Link headers (GR #1801): the
    first request is the endpoint as stated, and each
    answer names the next page's request, which the
    fetcher issues itself — on the issues endpoint that
    name is the page's ``after`` cursor, the form the
    platform's refusal names, so no request the fetcher
    constructs carries a page number (the page-parameter
    form is refused by GitHub past a dataset threshold,
    HTTP 422); on the comments endpoint the header
    states the next page's URL whole, and the fetcher
    requests it as stated. The walk ends where the
    server stops naming a next page. A server naming a
    page the walk already read is refused in plain words
    rather than walked in a circle. A refused or failed
    read raises :class:`DomainInitError` naming the
    endpoint and the page; the pull does not work
    around a refusal.

    The read's decoding is the corpus's own — UTF-8,
    named at the call, never the host's: a text-mode
    read left unnamed decodes by the host's default
    code page, and on the Windows deployment host that
    page is cp1252, which cannot decode bytes the
    corpus's UTF-8 carries (0x90 and its kin stand
    undefined in it) — the read dies mid-page there,
    which is the wall GR #1769's gate run met from the
    laptop (GR #1805). The pin follows the repo's
    standing form for host-independent text: the
    encoding stated explicitly at the read, as the
    core's file reads state theirs."""

    def fetch_pages(self, endpoint: str) -> list[list[dict]]:
        pages: list[list[dict]] = []
        url = endpoint
        seen = {url}
        number = 1
        while True:
            result = subprocess.run(
                ["gh", "api", "--include", url],
                capture_output=True, text=True,
                encoding="utf-8")
            if result.returncode != 0:
                raise DomainInitError(
                    f"the pull's read of {endpoint} page {number} "
                    f"was refused or failed: "
                    f"{result.stderr.strip()[:300]}")
            headers, body = _split_response(result.stdout)
            try:
                page = json.loads(body)
            except ValueError:
                raise DomainInitError(
                    f"the pull's read of {endpoint} page {number} "
                    "answered in a form the pull cannot read")
            if not isinstance(page, list):
                page = [page]
            pages.append(page)
            following = _next_url(headers, endpoint)
            if following is None:
                return pages
            if following in seen:
                raise DomainInitError(
                    f"the pull's read of {endpoint} page {number} "
                    "named a next page the walk has already "
                    "read — the walk would circle, so it stops "
                    "here rather than re-reading pages")
            seen.add(following)
            url = following
            number += 1

    def fetch_document(self, repo: str, path: str) -> dict | None:
        """One design document through the contents
        read (GR #1883): the file's text and its blob
        sha in one request, decoded as UTF-8 as the
        corpus reads are. A refusal the platform states
        as a missing file (HTTP 404) is the positive
        absence the read modes state as omission, and
        answers None; any other refusal or failure
        raises, named — an unread document is never
        silently a missing one. This read is also the
        push trigger's (GR #1883): the serve occasions
        it by a delivery that moved a document, and
        lands what it answers through the documents
        writer — the delivery is the trigger, this is
        its read, and no cadence calls it."""
        endpoint = f"repos/{repo}/contents/{path}"
        result = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True, text=True,
            encoding="utf-8")
        if result.returncode != 0:
            if "404" in result.stderr:
                return None
            raise DomainInitError(
                f"the read of {repo}'s document {path} was "
                f"refused or failed: "
                f"{result.stderr.strip()[:300]}")
        try:
            blob = json.loads(result.stdout)
            body = base64.b64decode(
                str(blob["content"])).decode("utf-8-sig")
        except (ValueError, KeyError, TypeError) as exc:
            raise DomainInitError(
                f"the read of {repo}'s document {path} "
                "answered in a form the read cannot use"
            ) from exc
        return {"body": body, "sha": str(blob.get("sha") or "")}

    def rate_remaining(self) -> int | None:
        result = subprocess.run(
            ["gh", "api", "rate_limit", "--jq",
             ".resources.core.remaining"],
            capture_output=True, text=True,
            encoding="utf-8")
        if result.returncode != 0:
            return None
        try:
            return int(result.stdout.strip())
        except ValueError:
            return None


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


def manifest_for(repo: str, pull: dict, counts: dict, *,
                 act: str, bound: dict | None = None,
                 gap: dict | None = None) -> dict:
    """The manifest: what was pulled, when, over how many
    pages, at what measured cost — and what landed,
    reconciled against the corpus's own totals. The
    reconciliation's rule, stated: the issues endpoint's
    plain issues stand as issues rows; its pull requests
    stand as pull_requests rows, and a pull request also
    stands in issues where a comment delivery upserted
    it, exactly as the live path stands it — so the
    issues-row count is the plain issues plus the
    distinct commented pull requests, both counted from
    the corpus itself.

    A gap pull's manifest states its bound (GR #1802):
    the watermark it read and the ``since`` it asked
    under, beside the requests it issued — and its
    reconciliation is the gap's own (see
    :func:`gap_reconciliation`), the whole corpus's
    totals being the standing server's, not the gap's
    to assert."""
    issues = pull["issues"]
    pr_numbers = {int(i["number"]) for i in issues if "pull_request" in i}
    commented_prs = {
        n for n in (_issue_number(c) for c in pull["comments"])
        if n in pr_numbers}
    expected_issue_rows = (len(issues) - len(pr_numbers)) + len(commented_prs)
    if bound is None:
        bound = {"form": "whole-corpus", "watermark": None,
                 "since": None}
    reconciliation = (
        gap if gap is not None else {
            "issues_rows_expected": expected_issue_rows,
            "issues_rows": counts.get("issues_rows"),
            "pull_requests_rows_expected": len(pr_numbers),
            "pull_requests_rows": counts.get("pull_requests_rows"),
            "reconciled": (
                counts.get("issues_rows") == expected_issue_rows
                and counts.get("pull_requests_rows") == len(pr_numbers)),
        })
    return {
        "repo": repo,
        "act": act,
        "bound": bound,
        "pulled_at_utc": datetime.now(timezone.utc).isoformat(),
        "issues_total": len(issues),
        "pull_requests_among_them": len(pr_numbers),
        "issues_open": sum(1 for i in issues
                           if i.get("state") == "open"),
        "comments_total": len(pull["comments"]),
        "requests": pull["requests"],
        "cost": {
            "requests_issued": len(pull["requests"]),
            "pages": len(pull["requests"]),
            "seconds": round(pull["seconds"], 3),
            "rate_counter_before": pull["rate_before"],
            "rate_counter_after": pull["rate_after"],
            "rate_counter_delta": (
                None if pull["rate_before"] is None
                or pull["rate_after"] is None
                else pull["rate_before"] - pull["rate_after"]),
            "measurement_calls": 2,
            "supersedes": SPECIMEN_FIGURE,
        },
        "landed": counts,
        "reconciliation": reconciliation,
        "scope": ("issues (all states) + repo-wide issue comments "
                  "+ the design documents the status read draws "
                  "(design/roadmap.yaml, design/routes.yaml, "
                  "design/code-map.md); no reactions, no review "
                  "comments, no events"),
    }


def names_domain_database(ref: str) -> bool:
    """Whether a reference names the domain layer's
    database: a PostgreSQL DSN in either of psycopg's
    forms — a ``postgres://``/``postgresql://`` URI, or
    a keyword conninfo — read by the driver's own
    parser. A file path, the form another store's
    reference takes, is refused by that parser and
    names nothing here. The eligibility is stated in
    the domain layer's own terms: the question is what
    the reference names to the driver that would open
    it, not which store some other layer would choose
    for it."""
    if not ref or not str(ref).strip():
        return False
    try:
        from psycopg import conninfo
    except ImportError:
        return False
    try:
        return bool(conninfo.conninfo_to_dict(str(ref)))
    except Exception:
        return False


def initialize(db, repo: str, fetcher: CorpusFetcher, *,
               config: AdapterConfig | None = None,
               catch_up: bool = False, full: bool = False) -> dict:
    """The initialization act for one repo: stand the
    schema, then populate — unless the repo already
    stands populated and neither operator act was
    directed, in which case name the standing state and
    pull nothing. The operator's two acts on a standing
    repo are distinct and name themselves: ``catch_up``
    is the outage case in its watermark form (GR #1802)
    — the gap pull under the standing corpus's
    watermark — and ``full`` is the full re-pull, the
    reconciliation of last resort, which lands the
    corpus whole. Returns the manifest (``act``:
    ``initialized``, ``caught-up``, ``full-repull``, or
    ``already-populated``)."""
    domainschema.apply_schema(db)
    if catch_up and full:
        raise DomainInitError(
            "the two operator acts are distinct: --catch-up is "
            "the watermark form and --full the re-pull of last "
            "resort — name one, not both")
    owner, _, name = repo.partition("/")
    row = db.execute(
        "SELECT (SELECT count(*) FROM issues i JOIN repositories r"
        " ON r.id = i.repository_id WHERE r.owner = %s AND r.name = %s)",
        (owner, name)).fetchone()
    standing = int(row[0]) if row else 0
    if standing and not catch_up and not full:
        return {
            "repo": repo, "act": "already-populated",
            "issues_rows": standing,
            "note": ("the repo already stands populated; no pull "
                     "was made — this act does not re-pull a "
                     "standing server. The catch-up form (signal "
                     "populate --catch-up) pulls on the operator's "
                     "word when an outage gap stands."),
        }
    if standing and catch_up:
        watermark = read_watermark(db, repo)
        if watermark is None:
            raise DomainInitError(
                f"no watermark stands for {repo}: the standing "
                "corpus carries no updated_at — it landed before "
                "the tables carried the fact (GR #1802) — so the "
                "catch-up has no bound to pull under and does not "
                "guess one. The cure is the full re-pull (signal "
                "populate --full), which lands the corpus whole, "
                "its updated_at with it; the watermark stands "
                "from that landing.")
        since = _iso(watermark)
        pull = pull_corpus(repo, fetcher, since=since)
        counts = populate(db, repo, pull, config=config)
        return manifest_for(
            repo, pull, counts, act="caught-up",
            bound={"form": "watermark", "watermark": since,
                   "since": since},
            gap=gap_reconciliation(db, repo, pull))
    pull = pull_corpus(repo, fetcher)
    counts = populate(db, repo, pull, config=config)
    return manifest_for(repo, pull, counts,
                        act="full-repull" if standing else "initialized")


def apply_read_layer_or_refuse(db) -> None:
    """The initialization's read-layer step, with its
    one named refusal. The read layer is part of the
    initialization, not a later act (GR #1769): the
    prepared presentation state is what the serve's
    state poll answers from, so the setup act stands it
    before any serve starts; applying it is idempotent
    in domainread's own form (views replaced,
    materialized views created once and refreshed, the
    refresh recorded).

    The refusal: a database a journal has opened
    carries the journal's projection standing as tables
    under the read layer's own view names — the two
    layers claim the same names in one schema, the
    collision GR #1769's cutover found — and the read
    layer cannot stand over them. That state is met in
    plain words, never as the driver's raw error: the
    domain layer's home is a database the journal does
    not stand in, as the cutover left the live
    deployment's. The schema and any population already
    landed stand landed; the act completes on the
    domain layer's own database."""
    from . import domainread

    try:
        domainread.apply_read_layer(db)
    except Exception as exc:
        import psycopg

        if isinstance(exc, psycopg.errors.WrongObjectType):
            raise DomainInitError(
                "the read layer cannot stand on this database: "
                f"{exc} — a journal has opened this database and "
                "its projection stands under the read layer's "
                "names (the two layers claim the same names in "
                "one schema, GR #1769). The domain layer's home "
                "is a database the journal does not stand in; "
                "the schema and any population above stand "
                "landed, and this act completes on the domain "
                "layer's own database.") from exc
        raise


def render_manifest(manifest: dict) -> list[str]:
    """The manifest as the command surface's lines: the
    act, the corpus's totals, the measured cost, and the
    reconciliation's verdict — the whole story in the
    few lines a startup prints."""
    repo = manifest["repo"]
    if manifest["act"] == "already-populated":
        return [f"{repo}: already populated "
                f"({manifest['issues_rows']} issue rows standing); "
                f"no pull made"]
    cost = manifest["cost"]
    landed = manifest["landed"]
    rec = manifest["reconciliation"]
    lines = [
        f"{repo}: {manifest['act']} — {manifest['issues_total']} issues "
        f"({manifest['pull_requests_among_them']} pull requests among "
        f"them), {manifest['comments_total']} comments pulled in one "
        f"pass over {cost['pages']} pages",
    ]
    bound = manifest.get("bound") or {}
    if bound.get("form") == "watermark":
        lines.append(
            f"bound: since {bound['since']} — the standing "
            f"corpus's watermark ({bound['watermark']}); the "
            "gap pull asked under it and nothing outside it")
    return lines + [
        f"cost: {cost['requests_issued']} requests issued "
        f"({cost['seconds']}s; rate counter "
        f"{cost['rate_counter_before']} -> {cost['rate_counter_after']}, "
        f"its delta the shared pool's, not the pull's)",
        f"landed: {landed.get('issues_rows')} issue rows, "
        f"{landed.get('pull_requests_rows')} pull request rows, "
        f"{landed.get('label_rows')} label rows, "
        f"{landed.get('claims_standing')} claims standing; "
        f"reconciled: {'yes' if rec['reconciled'] else 'NO'}",
    ]
