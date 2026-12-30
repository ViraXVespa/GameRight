from __future__ import annotations
import re
from typing import Protocol


#: The pull's two endpoints, in pull order: the
#: repository's issues in all states (pull requests
#: among them), then its issue comments whole. These
#: two, paginated, are the pull's whole request shape.
ISSUES_ENDPOINT = "repos/{repo}/issues?state=all&per_page=100"


COMMENTS_ENDPOINT = "repos/{repo}/issues/comments?per_page=100"


#: The board's open set (GR #2478): the same endpoint
#: asked for the open state alone — the divergence
#: leg's board side, read whole. The set is the
#: comparison's ground: a number the board holds open
#: stands in it, and a number the board has closed
#: (or merged) stands absent from it, so the leg
#: reads divergence off the two standings rather than
#: asking the board for its closes under a bound the
#: losses' own stamps fall behind.
OPEN_SET_ENDPOINT = "repos/{repo}/issues?state=open&per_page=100"


#: The sub-issue list endpoint (GR #2870): the
#: relations leg's read — a parent's children as the
#: board stands them, paged like every corpus read.
#: The board is the only carrier of the relation; a
#: delivery of it can be refused and never
#: redelivered, so the standing parentage is read
#: here, never inferred from the layer's own rows.
SUB_ISSUES_ENDPOINT = (
    "repos/{repo}/issues/{number}/sub_issues?per_page=100")


#: The single-pull-request endpoint (GR #2869): the
#: landing leg's record read — the pull request's own
#: record form, carrying its body, its merged_at, and
#: its merge commit's sha. The issues endpoint's form
#: of the same number states none of the sha (read
#: firsthand: null at the top level and under its
#: nested pull_request alike), so a landing re-read
#: from there writes its entries with the sha blank.
PULL_ENDPOINT = "repos/{repo}/pulls/{number}"


#: The pull-request commit list endpoint (GR #2869):
#: the landing leg's read — a merged pull request's
#: commits as the board stands them, paged like
#: every corpus read. The batch form names its cards
#: in its commits; the merge delivery reads only the
#: body's naming lines, so the standing link for a
#: batch is read here, from the commits themselves.
PULL_COMMITS_ENDPOINT = (
    "repos/{repo}/pulls/{number}/commits?per_page=100")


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

    def fetch_issue(self, repo: str, number: int) -> dict | None:
        """One corpus record by its number — the
        undated heal's read (GR #1917): the record as
        the platform stands it, or None where the
        platform positively states the number carries
        no record (a hard deletion — the heal counts
        it and lands nothing, as the gap form counts
        a comment whose issue stands outside it)."""
        ...

    def fetch_sub_issues(self, repo: str,
                         number: int) -> list[list[dict]] | None:
        """One parent's children as the board stands
        them (GR #2870): the relations leg's read —
        the endpoint's pages of child records, or
        None where the platform positively states the
        number carries no record at all. The relation
        stands nowhere else: a refused delivery of it
        is never redelivered, so this read is the only
        ground the standing parentage can be
        reconciled against."""
        ...

    def fetch_pull(self, repo: str, number: int) -> dict | None:
        """One pull request's own record (GR #2869):
        the landing leg's record read — the record as
        the pulls endpoint stands it, its body and its
        merge commit's sha among its facts, or None
        where the platform positively states the
        number carries no pull request."""
        ...

    def fetch_pull_commits(self, repo: str,
                           number: int) -> list[list[dict]] | None:
        """One pull request's commits as the board
        stands them (GR #2869): the landing leg's
        read — the endpoint's pages of commit records,
        each commit's message among its facts, or None
        where the platform positively states the
        number carries no record at all. The batch
        form names its cards in these commits; the
        merge delivery read only the body's naming
        lines, so this read is the ground the standing
        card-to-PR link is reconciled against."""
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
