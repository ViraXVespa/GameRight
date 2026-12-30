from __future__ import annotations
import base64
import json
import re
import subprocess
from .corpus import (
    DomainInitError, PULL_COMMITS_ENDPOINT, PULL_ENDPOINT,
    SUB_ISSUES_ENDPOINT, _NEXT_LINK,
)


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

    def fetch_issue(self, repo: str, number: int) -> dict | None:
        """One corpus record by its number, through
        the same standing access and the same UTF-8
        decoding as the corpus reads (GR #1917): the
        record the platform stands for the number, or
        None where the platform positively states its
        absence (HTTP 404 — a hard deletion, which
        the heal counts and lands nothing for). Any
        other refusal or failure raises, named — an
        unread record is never silently an absent
        one."""
        endpoint = f"repos/{repo}/issues/{number}"
        result = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True, text=True,
            encoding="utf-8")
        if result.returncode != 0:
            if "404" in result.stderr:
                return None
            raise DomainInitError(
                f"the read of {repo}'s record {number} was "
                f"refused or failed: "
                f"{result.stderr.strip()[:300]}")
        try:
            record = json.loads(result.stdout)
        except ValueError:
            raise DomainInitError(
                f"the read of {repo}'s record {number} "
                "answered in a form the read cannot use")
        if not isinstance(record, dict):
            raise DomainInitError(
                f"the read of {repo}'s record {number} "
                "answered in a form the read cannot use")
        return record

    def fetch_pull(self, repo: str, number: int) -> dict | None:
        """One pull request's own record, through the
        same standing access and the same UTF-8
        decoding as the corpus reads (GR #2869): the
        record the pulls endpoint stands for the
        number, or None where the platform positively
        states its absence (HTTP 404). Any other
        refusal or failure raises, named — an unread
        record is never silently an absent one."""
        endpoint = PULL_ENDPOINT.format(repo=repo, number=number)
        result = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True, text=True,
            encoding="utf-8")
        if result.returncode != 0:
            if "404" in result.stderr:
                return None
            raise DomainInitError(
                f"the read of {repo}'s pull request {number} was "
                f"refused or failed: "
                f"{result.stderr.strip()[:300]}")
        try:
            record = json.loads(result.stdout)
        except ValueError:
            raise DomainInitError(
                f"the read of {repo}'s pull request {number} "
                "answered in a form the read cannot use")
        if not isinstance(record, dict):
            raise DomainInitError(
                f"the read of {repo}'s pull request {number} "
                "answered in a form the read cannot use")
        return record

    def _fetch_list(self, endpoint: str) -> list[list[dict]] | None:
        """A paged list read in the corpus walk's own
        form: the endpoint's pages in order, so the
        pull records each page as a request issued,
        as it records every page. A refusal the
        platform states as a missing record (HTTP
        404) is the positive absence the read modes
        state as None; any other refusal raises,
        named — an unread list is never silently an
        empty one."""
        try:
            return self.fetch_pages(endpoint)
        except DomainInitError as exc:
            if "404" in str(exc):
                return None
            raise

    def fetch_sub_issues(self, repo: str,
                         number: int) -> list[list[dict]] | None:
        """One parent's children through the same
        standing access as the corpus reads (GR
        #2870): the sub-issue list endpoint's pages,
        or None where the platform positively states
        the parent number carries no record."""
        return self._fetch_list(
            SUB_ISSUES_ENDPOINT.format(repo=repo, number=number))

    def fetch_pull_commits(self, repo: str,
                           number: int) -> list[list[dict]] | None:
        """One pull request's commits through the same
        standing access as the corpus reads (GR
        #2869): the commit list endpoint's pages, or
        None where the platform positively states the
        pull request number carries no record."""
        return self._fetch_list(
            PULL_COMMITS_ENDPOINT.format(repo=repo, number=number))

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
