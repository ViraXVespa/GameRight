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

    def rate_remaining(self) -> int | None:
        ...


#: The next page's place in an answer's Link header:
#: the header names each relation's URL in angle
#: brackets, and the walk reads the ``next`` relation's
#: URL out of it — the server's own statement of where
#: the next page stands, followed as stated, never
#: constructed here.
_NEXT_LINK = re.compile(r'<([^>]+)>\s*;\s*rel="next"')
