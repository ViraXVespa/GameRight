from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import DOCUMENTS, FIXTURE, FixtureFetcher, GapFetcher, REPO, WATERMARK


class PullShapeTests(unittest.TestCase):
    """The pull's shape and its measurement, no server:
    the request record is the two endpoints' pages in
    order, then the design documents' contents reads
    (GR #1883), and nothing else — and the cost the
    manifest states is the counted requests."""

    def test_requests_are_the_pages_and_the_documents(self):
        fetcher = FixtureFetcher(page_size=2)
        pull = domaininit.pull_corpus(REPO, fetcher)
        expected = (
            [(domaininit.ISSUES_ENDPOINT.format(repo=REPO), n)
             for n in (1, 2)]
            + [(domaininit.COMMENTS_ENDPOINT.format(repo=REPO), n)
               for n in (1, 2, 3, 4, 5)]
            + [(f"repos/{REPO}/contents/{path}", 1)
               for path in domaininit.DESIGN_DOCUMENTS])
        self.assertEqual(
            [(r["endpoint"], r["page"]) for r in pull["requests"]],
            expected)
        self.assertEqual(fetcher.requests, expected)
        self.assertEqual(len(pull["issues"]), 4)
        self.assertEqual(len(pull["comments"]), 9)
        self.assertEqual(sorted(pull["documents"]), sorted(DOCUMENTS))
        self.assertEqual(pull["documents_absent"], [])

    def test_cost_is_the_counted_requests_not_the_counter(self):
        pull = domaininit.pull_corpus(REPO, FixtureFetcher())
        counts = {"issues_rows": 4, "pull_requests_rows": 1,
                  "label_rows": 6, "claims_standing": 1,
                  "comments_without_issue": 0, "writes": {}}
        manifest = domaininit.manifest_for(
            REPO, pull, counts, act="initialized")
        self.assertEqual(manifest["cost"]["requests_issued"], 10)
        self.assertEqual(manifest["cost"]["pages"], 10)
        # The canned counter moved by 50 over the same
        # window — the shared pool's movement, standing
        # as its own field beside the counted 7 it does
        # not replace — and the specimen's figure stands
        # named as superseded by the count.
        self.assertEqual(manifest["cost"]["rate_counter_delta"], 50)
        self.assertEqual(manifest["cost"]["measurement_calls"], 2)
        self.assertIn("superseded",
                      manifest["cost"]["supersedes"])
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        self.assertEqual(
            manifest["reconciliation"]["issues_rows_expected"], 4)
        self.assertEqual(manifest["issues_total"], 4)
        self.assertEqual(manifest["pull_requests_among_them"], 1)
        self.assertEqual(manifest["comments_total"], 9)

    def test_a_gap_pull_asks_only_under_the_bound(self):
        """The catch-up's shape, proved by its request
        record (GR #1802): asked under the fixture's
        watermark, the pull's corpus requests are the two
        endpoints carrying the bound — and the records it
        is handed are exactly the bound's: the one issue
        standing at the watermark itself (the bound is
        inclusive) and no comments, every fixture comment
        standing older. The design documents ride whole
        beside the bound (GR #1883): they carry no
        watermark and the platform states no delta for
        them, so the gap form re-reads the set, counted
        like every request."""
        fetcher = GapFetcher(FIXTURE, page_size=2)
        pull = domaininit.pull_corpus(REPO, fetcher, since=WATERMARK)
        self.assertEqual(pull["since"], WATERMARK)
        corpus_requests = [
            endpoint for endpoint, _ in fetcher.requests
            if "/contents/" not in endpoint]
        self.assertTrue(all(
            endpoint.endswith(f"&since={WATERMARK}")
            for endpoint in corpus_requests))
        self.assertEqual(
            [item["number"] for item in pull["issues"]], [1760])
        self.assertEqual(pull["comments"], [])
        self.assertEqual(sorted(pull["documents"]), sorted(DOCUMENTS))
        # One page per endpoint — the issues page
        # carrying the boundary record, the comments
        # page the platform's empty answer — the three
        # documents' contents reads, and nothing else.
        self.assertEqual(len(pull["requests"]), 5)
        self.assertEqual(
            [(r["endpoint"], r["page"]) for r in pull["requests"]],
            fetcher.requests)
