from __future__ import annotations
import copy
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


REPO = "ViraXVespa/GameRight"


FIXTURE = json.loads(
    (Path(__file__).resolve().parent / "corpus_fixture.json")
    .read_text(encoding="utf-8"))


#: The fixture's first claimant, as the corpus's own
#: claim record states it — the holder the derivation
#: lands for issue #952's standing claim.
CLAIMANT = (
    "GameRight desk worker (Muse subagent, seat held "
    "for GR #952)")


#: The fixture corpus's watermark: the newest
#: updated_at its issues carry — issue #1760's stamp,
#: the bound a catch-up over the fixture reads.
WATERMARK = "2026-12-22T08:38:09Z"


def gap_corpus_v2() -> dict:
    """The platform's corpus as it stands after an
    outage over the fixture: issue #1765 retitled and
    re-stamped inside the gap, a new issue #1901 opened
    inside it, one plain comment made on #1765 inside
    it — and everything else exactly as the fixture
    stands, the boundary record #1760 still carrying
    the watermark itself."""
    corpus = copy.deepcopy(FIXTURE)
    for item in corpus["issues"]:
        if item["number"] == 1765:
            item["title"] = "the gap retitle"
            item["updated_at"] = "2026-12-22T09:15:00Z"
    new_issue = copy.deepcopy(corpus["issues"][2])
    new_issue.update({
        "number": 1901, "id": 999001,
        "title": "the gap's new issue",
        "created_at": "2026-12-22T09:20:00Z",
        "updated_at": "2026-12-22T09:20:00Z",
        "labels": [], "milestone": None,
        "url": ("https://api.github.com/repos/"
                "ViraXVespa/GameRight/issues/1901"),
        "html_url": ("https://github.com/ViraXVespa/"
                     "GameRight/issues/1901"),
    })
    corpus["issues"].append(new_issue)
    comment = copy.deepcopy(corpus["comments"][0])
    comment.update({
        "id": 999000001,
        "body": "a plain gap comment; no record stands in it",
        "created_at": "2026-12-22T09:16:00Z",
        "updated_at": "2026-12-22T09:16:00Z",
        "issue_url": ("https://api.github.com/repos/"
                      "ViraXVespa/GameRight/issues/1765"),
    })
    corpus["comments"].append(comment)
    return corpus


#: The design documents the fixture repository stands
#: carrying (GR #1883): the set the status read names,
#: each in a small standing form. A fetcher serves them
#: by path; a path outside the mapping is the platform's
#: positive absence.
DOCUMENTS = {
    "design/roadmap.yaml": {
        "body": "milestones: []\n", "sha": "roadmapsha"},
    "design/routes.yaml": {
        "body": "doors: {}\n", "sha": "routessha"},
    "design/code-map.md": {
        "body": "# Code map\n", "sha": "codemapsha"},
}


class FixtureFetcher:
    """A fetcher serving the recorded corpus fixture in
    pages of a standing size, recording every request it
    is handed. Its rate readings are canned and their
    delta deliberately disagrees with the request count:
    the counter is the shared pool's, and the manifest
    must not mistake its movement for the pull's cost."""

    def __init__(self, page_size=2, corpus=None, documents=None):
        self.page_size = page_size
        self.corpus = corpus or FIXTURE
        self.documents = DOCUMENTS if documents is None else documents
        self.requests: list[tuple[str, int]] = []
        self._rates = iter([4900, 4850])

    def fetch_pages(self, endpoint):
        if "/issues?" in endpoint:
            items = self.corpus["issues"]
            if "state=open" in endpoint:
                # The platform honours the state the
                # endpoint states (the divergence leg's
                # open set, GR #2478): only the open
                # records answer it.
                items = [item for item in items
                         if item.get("state") == "open"]
        elif endpoint.endswith("/issues/comments?per_page=100"):
            items = self.corpus["comments"]
        else:  # a request shape the pull never makes
            raise AssertionError(f"unexpected endpoint: {endpoint}")
        pages = [items[i:i + self.page_size]
                 for i in range(0, len(items), self.page_size)]
        for number in range(1, len(pages) + 1):
            self.requests.append((endpoint, number))
        return pages

    def fetch_document(self, repo, path):
        self.requests.append((f"repos/{repo}/contents/{path}", 1))
        return self.documents.get(path)

    def fetch_issue(self, repo, number):
        self.requests.append((f"repos/{repo}/issues/{number}", 1))
        for item in self.corpus["issues"]:
            if int(item["number"]) == int(number):
                return copy.deepcopy(item)
        return None

    def fetch_sub_issues(self, repo, number):
        """The board's children for one parent (GR
        #2870): the corpus's ``relations`` mapping
        states them by parent number, answered as one
        page of the children's own records; a parent
        the corpus carries no record for is the
        platform's positive absence."""
        endpoint = f"repos/{repo}/issues/{number}/sub_issues?per_page=100"
        self.requests.append((endpoint, 1))
        by_number = {int(item["number"]): item
                     for item in self.corpus["issues"]}
        if int(number) not in by_number:
            return None
        children = (self.corpus.get("relations") or {}).get(
            int(number), [])
        return [[copy.deepcopy(by_number[child])
                 for child in children if child in by_number]]

    def fetch_pull_commits(self, repo, number):
        """One pull request's commits (GR #2869): the
        corpus's ``pull_commits`` mapping states them
        by pull request number, answered as one page;
        a number the corpus carries no record for is
        the platform's positive absence."""
        endpoint = f"repos/{repo}/pulls/{number}/commits?per_page=100"
        self.requests.append((endpoint, 1))
        numbers = {int(item["number"])
                   for item in self.corpus["issues"]}
        if int(number) not in numbers:
            return None
        commits = (self.corpus.get("pull_commits") or {}).get(
            int(number), [])
        return [copy.deepcopy(commits)]

    def fetch_pull(self, repo, number):
        """One pull request's own record (GR #2869):
        the corpus record for the number where it
        stands as a pull request; a plain issue's
        number, or a number the corpus carries no
        record for, is the platform's positive
        absence, as the pulls endpoint states it."""
        self.requests.append((f"repos/{repo}/pulls/{number}", 1))
        for item in self.corpus["issues"]:
            if int(item["number"]) == int(number) \
                    and "pull_request" in item:
                return copy.deepcopy(item)
        return None

    def rate_remaining(self):
        return next(self._rates)


class GapFetcher:
    """A fetcher standing in the platform's place for a
    gap pull: it holds a corpus as the platform stands
    after an outage, and answers an endpoint by the
    bound the endpoint states — the records whose
    updated_at stands at or after the stated ``since``,
    paged — so the requests the pull makes and the
    records it is handed are the bound's own
    consequence, not the test's selection. An unbound
    endpoint is answered whole, as the platform answers
    it. Every request is recorded, as the fixture
    fetcher records them."""

    def __init__(self, corpus, page_size=2):
        self.corpus = corpus
        self.page_size = page_size
        self.requests: list[tuple[str, int]] = []
        self._rates = iter([4900, 4850])

    def fetch_pages(self, endpoint):
        if "/issues/comments" in endpoint:
            items = self.corpus["comments"]
        elif "/issues?" in endpoint:
            items = self.corpus["issues"]
            if "state=open" in endpoint:
                # The platform honours the state the
                # endpoint states (the divergence leg's
                # open set, GR #2478): only the open
                # records answer it.
                items = [item for item in items
                         if item.get("state") == "open"]
        else:  # a request shape the pull never makes
            raise AssertionError(f"unexpected endpoint: {endpoint}")
        if "&since=" in endpoint:
            since = endpoint.rsplit("&since=", 1)[1]
            items = [item for item in items
                     if str(item.get("updated_at") or "") >= since]
        pages = [items[i:i + self.page_size]
                 for i in range(0, len(items), self.page_size)]
        if not pages:
            # The platform answers the first request even
            # for an empty bound: one page, no records,
            # and the walk ends there.
            pages = [[]]
        for number in range(1, len(pages) + 1):
            self.requests.append((endpoint, number))
        return pages

    def fetch_document(self, repo, path):
        self.requests.append((f"repos/{repo}/contents/{path}", 1))
        return DOCUMENTS.get(path)

    def fetch_issue(self, repo, number):
        """The platform's record for one number,
        bound or no bound: the heal's read answers
        from the corpus whole, as the platform's
        single-record read does — a number the
        corpus carries no record for is the
        platform's positive absence."""
        self.requests.append((f"repos/{repo}/issues/{number}", 1))
        for item in self.corpus["issues"]:
            if int(item["number"]) == int(number):
                return copy.deepcopy(item)
        return None

    def fetch_sub_issues(self, repo, number):
        """The board's children for one parent (GR
        #2870), in the fixture fetcher's form: the
        corpus's ``relations`` mapping, one page."""
        endpoint = f"repos/{repo}/issues/{number}/sub_issues?per_page=100"
        self.requests.append((endpoint, 1))
        by_number = {int(item["number"]): item
                     for item in self.corpus["issues"]}
        if int(number) not in by_number:
            return None
        children = (self.corpus.get("relations") or {}).get(
            int(number), [])
        return [[copy.deepcopy(by_number[child])
                 for child in children if child in by_number]]

    def fetch_pull_commits(self, repo, number):
        """One pull request's commits (GR #2869), in
        the fixture fetcher's form: the corpus's
        ``pull_commits`` mapping, one page."""
        endpoint = f"repos/{repo}/pulls/{number}/commits?per_page=100"
        self.requests.append((endpoint, 1))
        numbers = {int(item["number"])
                   for item in self.corpus["issues"]}
        if int(number) not in numbers:
            return None
        commits = (self.corpus.get("pull_commits") or {}).get(
            int(number), [])
        return [copy.deepcopy(commits)]

    def fetch_pull(self, repo, number):
        """One pull request's own record (GR #2869),
        in the fixture fetcher's form: the corpus
        record where the number stands as a pull
        request, else the platform's positive
        absence."""
        self.requests.append((f"repos/{repo}/pulls/{number}", 1))
        for item in self.corpus["issues"]:
            if int(item["number"]) == int(number) \
                    and "pull_request" in item:
                return copy.deepcopy(item)
        return None

    def rate_remaining(self):
        return next(self._rates)
