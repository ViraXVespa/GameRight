from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import copy
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import FIXTURE, FixtureFetcher, GapFetcher, REPO


class DivergenceFetcher(GapFetcher):
    """The gap fetcher with the platform's ``since``
    honoured on the comments endpoint as the platform
    honours it (the gap fetcher leaves comments
    unbound; the divergence specimens need the bound
    there so a comment landed before the outage does
    not ride the catch-up's pull a second time)."""

    def fetch_pages(self, endpoint):
        if "/issues/comments" in endpoint and "&since=" in endpoint:
            since = endpoint.rsplit("&since=", 1)[1]
            saved, self.corpus = self.corpus, copy.deepcopy(self.corpus)
            self.corpus["comments"] = [
                comment for comment in self.corpus["comments"]
                if str(comment.get("updated_at") or "") >= since]
            try:
                return super().fetch_pages(endpoint)
            finally:
                self.corpus = saved
        return super().fetch_pages(endpoint)


def _record(number, **fields):
    base = copy.deepcopy(FIXTURE["issues"][2])  # #1765's shape
    base.update({
        "number": number, "id": 999000 + number,
        "labels": [], "milestone": None,
        "url": ("https://api.github.com/repos/"
                f"ViraXVespa/GameRight/issues/{number}"),
        "html_url": ("https://github.com/ViraXVespa/"
                     f"GameRight/issues/{number}"),
    })
    base.pop("pull_request", None)
    base.update(fields)
    return base


def standing_corpus() -> dict:
    """The corpus as the layer stands it before the
    outage's losses are read: the fixture, plus pull
    request #1904 standing open in both its rows (a
    plain comment stood its issues row, as the live
    path stands it), and issue #1905 standing open —
    the number the absent specimen deletes from the
    platform."""
    corpus = copy.deepcopy(FIXTURE)
    pr = copy.deepcopy(FIXTURE["issues"][1])  # #1718's shape
    pr.update({
        "number": 1904, "id": 999004,
        "title": "the standing open pull request",
        "state": "open",
        "created_at": "2026-12-22T08:30:00Z",
        "updated_at": "2026-12-22T08:30:00Z",
        "closed_at": None,
        "url": ("https://api.github.com/repos/"
                "ViraXVespa/GameRight/issues/1904"),
        "html_url": ("https://github.com/ViraXVespa/"
                     "GameRight/pull/1904"),
    })
    pr["pull_request"] = dict(pr["pull_request"])
    pr["pull_request"]["merged_at"] = None
    corpus["issues"].append(pr)
    corpus["issues"].append(_record(
        1905, title="the standing open issue",
        state="open",
        created_at="2026-12-22T08:31:00Z",
        updated_at="2026-12-22T08:31:00Z", closed_at=None))
    comment = copy.deepcopy(FIXTURE["comments"][0])
    comment.update({
        "id": 999000190,
        "body": "a plain comment on the pull request",
        "created_at": "2026-12-22T08:31:00Z",
        "updated_at": "2026-12-22T08:31:00Z",
        "issue_url": ("https://api.github.com/repos/"
                      "ViraXVespa/GameRight/issues/1904"),
    })
    corpus["comments"].append(comment)
    return corpus


def board_corpus() -> dict:
    """The platform's corpus as it stands after an
    outage in which deliveries died (GR #2478's
    specimen): #1765's retitle landed through the
    live path after the serve returned — its stamp
    stands in the layer and carries the watermark to
    09:15 — while three transitions' deliveries met
    the dead serve and were never redelivered:
    #1760 closed at 08:50, pull request #1904 merged
    at 08:52, and #1903 opened at 08:55, each stamp
    behind the watermark the catch-up reads, so the
    gap pull cannot ask for any of them. #1905 the
    platform states absent (a hard deletion). #1901
    opened inside the gap at 09:20, above the
    watermark — the gap's own record, not the leg's.
    """
    corpus = copy.deepcopy(FIXTURE)
    for item in corpus["issues"]:
        if item["number"] == 1760:
            item.update({
                "state": "closed",
                "updated_at": "2026-12-22T08:50:00Z",
                "closed_at": "2026-12-22T08:50:00Z"})
        if item["number"] == 1765:
            item.update({
                "title": "the gap retitle",
                "updated_at": "2026-12-22T09:15:00Z"})
    pr = copy.deepcopy(FIXTURE["issues"][1])
    pr.update({
        "number": 1904, "id": 999004,
        "title": "the standing open pull request",
        "state": "closed",
        "created_at": "2026-12-22T08:30:00Z",
        "updated_at": "2026-12-22T08:52:00Z",
        "closed_at": "2026-12-22T08:52:00Z",
        "url": ("https://api.github.com/repos/"
                "ViraXVespa/GameRight/issues/1904"),
        "html_url": ("https://github.com/ViraXVespa/"
                     "GameRight/pull/1904"),
    })
    pr["pull_request"] = dict(pr["pull_request"])
    pr["pull_request"]["merged_at"] = "2026-12-22T08:52:00Z"
    corpus["issues"].append(pr)
    corpus["issues"].append(_record(
        1901, title="the gap's new issue", state="open",
        created_at="2026-12-22T09:20:00Z",
        updated_at="2026-12-22T09:20:00Z", closed_at=None))
    corpus["issues"].append(_record(
        1903, title="the lost opening", state="open",
        created_at="2026-12-22T08:55:00Z",
        updated_at="2026-12-22T08:55:00Z", closed_at=None))
    comment = copy.deepcopy(FIXTURE["comments"][0])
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


class DomainInitPostgres_part5:
    """The divergence leg (GR #2478): the catch-up's
    third leg — the transitions a lost delivery left
    behind the watermark, read as divergence against
    the board's open set and landed in the one
    populate."""

    def _stand_the_layer(self):
        """The standing corpus populated, and #1765's
        gap retitle landed through the standing
        landing as the live path landed it — the act
        that carries the layer's watermark to 09:15,
        past the lost transitions' stamps."""
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=standing_corpus()))
        board = board_corpus()
        retitle = [item for item in board["issues"]
                   if item["number"] == 1765]
        domaininit.populate(self.db, REPO, {
            "issues": retitle, "comments": [],
            "requests": [], "rate_before": None,
            "rate_after": None, "seconds": 0.0})
        self.assertEqual(
            domaininit.read_watermark(self.db, REPO).strftime(
                "%Y-%m-%dT%H:%M:%SZ"), "2026-12-22T09:15:00Z")

    def test_catch_up_heals_the_lost_transitions(self):
        """The three lost transitions land in the
        catch-up's own act, though every one of their
        stamps stands behind the watermark: the lost
        close stands closed with its true closed_at,
        the lost opening stands as a row, the merged
        pull request stands merged in both its rows —
        and the manifest states the leg whole: the
        divergent named, the healed named, the
        remainder empty."""
        self._stand_the_layer()
        fetcher = DivergenceFetcher(board_corpus(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        self.assertEqual(manifest["bound"]["watermark"],
                         "2026-12-22T09:15:00Z")
        div = manifest["divergence"]
        self.assertEqual(div["form"], "standing-open-divergence")
        self.assertEqual(div["standing_open"], 4)
        self.assertEqual(div["board_open"], 3)
        # #1901 is divergent-shaped (no standing row)
        # but the gap pull carries it; the leg's set
        # is the three the bound could not reach.
        self.assertEqual(div["divergent"], [1760, 1903, 1904, 1905])
        # Three by-number reads issued (1760, 1904,
        # 1905); two records returned — the third is
        # the absent one, named below.
        self.assertEqual(div["re_read"], 2)
        self.assertEqual(div["absent_on_platform"], [1905])
        self.assertEqual(div["healed"], [1760, 1903, 1904])
        self.assertEqual(div["remaining_divergent"], [1905])
        self.assertFalse(div["reconciled"])
        # The cost counts the leg's requests with
        # every request the act issued.
        self.assertEqual(manifest["cost"]["requests_issued"],
                         len(fetcher.requests))
        self.assertIn((f"repos/{REPO}/issues/1760", 1),
                      fetcher.requests)
        self.assertIn((f"repos/{REPO}/issues/1904", 1),
                      fetcher.requests)
        # The lost close stands in the layer, with
        # its true stamp — landed through the
        # standing handler, not written by hand.
        row = self._one(
            "SELECT state, closed_at FROM issues"
            " WHERE number = 1760")
        self.assertEqual(row[0], "closed")
        self.assertEqual(row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-22T08:50:00Z")
        # The lost opening stands as a row, open.
        row = self._one(
            "SELECT state FROM issues WHERE number = 1903")
        self.assertEqual(row[0], "open")
        # The merged pull request stands merged in
        # its own row, and its issues row — stood
        # open by the comment in the standing corpus
        # — stands closed behind it.
        row = self._one(
            "SELECT state, merged_at FROM pull_requests"
            " WHERE number = 1904")
        self.assertEqual(row[0], "merged")
        self.assertEqual(row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-22T08:52:00Z")
        row = self._one(
            "SELECT state FROM issues WHERE number = 1904")
        self.assertEqual(row[0], "closed")
        # The absent number's row stands as it stood:
        # named in the manifest, landed nowhere.
        row = self._one(
            "SELECT state FROM issues WHERE number = 1905")
        self.assertEqual(row[0], "open")
        # The gap's own record landed by the gap:
        # the leg neither carried it nor missed it.
        row = self._one(
            "SELECT state FROM issues WHERE number = 1901")
        self.assertEqual(row[0], "open")

    def test_catch_up_in_agreement_lands_nothing_from_the_leg(self):
        """The standing case: the board's open set
        and the standing rows agree (the gap apart),
        the leg reads its set, finds its divergent
        set carried whole by the gap, issues no
        by-number read, and the manifest states the
        zero — reconciled, nothing healed, nothing
        remaining."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        fetcher = DivergenceFetcher(gap_corpus_v2(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        div = manifest["divergence"]
        self.assertEqual(div["standing_open"], 2)
        self.assertEqual(div["board_open"], 3)
        self.assertEqual(div["divergent"], [])
        self.assertEqual(div["re_read"], 0)
        self.assertEqual(div["healed"], [])
        self.assertEqual(div["remaining_divergent"], [])
        self.assertTrue(div["reconciled"])
        self.assertFalse(any(
            endpoint.rsplit("/", 1)[-1].isdigit()
            and "/issues/" in endpoint
            for endpoint, _ in fetcher.requests))

    def test_an_absent_record_is_named_not_healed(self):
        """A hard deletion under the leg: the row
        stands open, the board's open set does not
        carry it, the by-number read states it
        absent — the leg lands nothing and hides
        nothing: the manifest names the number
        absent and still divergent, and its row
        stands open as it stood."""
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=standing_corpus()))
        corpus = board_corpus()
        # The board as it stands for this specimen:
        # in agreement with the layer apart from the
        # deletion — no lost transitions, so the
        # absent number stands alone in the leg's set.
        corpus["issues"] = [
            item for item in corpus["issues"]
            if int(item["number"]) not in (1901, 1903)]
        for item in corpus["issues"]:
            if item["number"] == 1760:
                item.update({
                    "state": "open",
                    "updated_at": "2026-12-22T08:38:09Z",
                    "closed_at": None})
            if item["number"] == 1765:
                item.update({
                    "title": "the gap retitle",
                    "updated_at": "2026-12-22T09:15:00Z"})
            if item["number"] == 1904:
                item.update({
                    "state": "open",
                    "updated_at": "2026-12-22T08:30:00Z",
                    "closed_at": None})
                item["pull_request"]["merged_at"] = None
        fetcher = DivergenceFetcher(corpus, page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        div = manifest["divergence"]
        self.assertEqual(div["divergent"], [1905])
        self.assertEqual(div["absent_on_platform"], [1905])
        self.assertEqual(div["healed"], [])
        self.assertEqual(div["remaining_divergent"], [1905])
        self.assertFalse(div["reconciled"])
        row = self._one(
            "SELECT state FROM issues WHERE number = 1905")
        self.assertEqual(row[0], "open")
