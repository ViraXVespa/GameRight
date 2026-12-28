from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import copy
import io
from contextlib import redirect_stdout
from unittest import mock
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import FIXTURE, FixtureFetcher, GapFetcher, REPO, WATERMARK, gap_corpus_v2


class DomainInitPostgres_part2:
    def test_catch_up_pulls_only_the_gap(self):
        """The watermark form's landing proof (GR #1802):
        against a standing corpus, the catch-up's
        requests are the since-bounded pages and nothing
        else, and the records it lands are exactly the
        gap's — the retitled issue standing as the write
        side judges it, the new issue standing, the
        boundary record re-landed harmlessly at the
        watermark itself, and every record outside the
        bound untouched where it stood."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        fetcher = GapFetcher(gap_corpus_v2(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        # The bound, stated in the manifest as the card
        # requires: the watermark read off the standing
        # corpus, the since asked under, the requests
        # issued — and every request the fetcher was
        # handed carried the bound.
        self.assertEqual(manifest["bound"], {
            "form": "watermark", "watermark": WATERMARK,
            "since": WATERMARK})
        self.assertTrue(all(
            endpoint.endswith(f"&since={WATERMARK}")
            for endpoint, _ in fetcher.requests
            if "/contents/" not in endpoint
            and "state=open" not in endpoint))
        # Three gap records over two issue pages; one
        # gap comment over one page; the three design
        # documents re-read whole beside the bound (GR
        # #1883 — documents carry no delta); and the
        # divergence leg's open set over two pages
        # (GR #2478 — the board's open records, asked
        # without the bound by the leg's own form).
        # Nothing else was asked.
        self.assertEqual(manifest["cost"]["requests_issued"], 8)
        self.assertEqual(len(fetcher.requests), 8)
        self.assertEqual(manifest["issues_total"], 3)
        self.assertEqual(manifest["comments_total"], 1)
        # The gap's reconciliation: every gap record
        # standing by natural key, and the watermark
        # advanced to the gap's newest stamp — the new
        # issue's, landed last in updated_at order.
        rec = manifest["reconciliation"]
        self.assertEqual(rec["form"], "gap")
        self.assertEqual(rec["gap_records"], 3)
        self.assertEqual(rec["standing_by_natural_key"], 3)
        self.assertTrue(rec["reconciled"])
        self.assertEqual(rec["watermark_after"],
                         "2026-12-22T09:20:00Z")
        # Exactly the gap landed: the retitle stands,
        # the new issue stands, the boundary record
        # stands as it stood, and the corpus outside the
        # bound is untouched — the pull request's row
        # still carries the stamp it landed with, and
        # the standing claim the fixture's sequence
        # judged still stands.
        landed = manifest["landed"]
        self.assertEqual(landed["issues_rows"], 5)
        self.assertEqual(landed["pull_requests_rows"], 1)
        self.assertEqual(landed["claims_standing"], 1)
        self.assertEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1765")[0],
            "the gap retitle")
        self.assertEqual(
            self._one("SELECT updated_at FROM issues"
                      " WHERE number = 1765")[0]
            .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "2026-12-22T09:15:00Z")
        self.assertEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1901")[0],
            "the gap's new issue")
        self.assertEqual(
            self._one("SELECT updated_at FROM issues"
                      " WHERE number = 1760")[0]
            .strftime("%Y-%m-%dT%H:%M:%SZ"), WATERMARK)
        self.assertEqual(
            self._one("SELECT updated_at FROM pull_requests"
                      " WHERE number = 1718")[0]
            .strftime("%Y-%m-%dT%H:%M:%SZ"),
            "2026-12-22T02:08:42Z")

    def test_an_interrupted_gap_pull_leaves_the_watermark_unmoved(self):
        """The interruption proof (GR #1802): the pull
        refused at its second endpoint lands nothing —
        the watermark stands where it stood, the gap's
        records stand unlanded — and the re-pull under
        the same bound covers the same gap whole, its
        landing the uninterrupted run's own."""

        class RefusingGapFetcher(GapFetcher):
            def fetch_pages(self, endpoint):
                if "/issues/comments" in endpoint:
                    raise domaininit.DomainInitError(
                        "the pull's read of the comments "
                        "endpoint was refused (the specimen's "
                        "refusal)")
                return super().fetch_pages(endpoint)

        domaininit.initialize(self.db, REPO, FixtureFetcher())
        with self.assertRaises(domaininit.DomainInitError):
            domaininit.initialize(
                self.db, REPO,
                RefusingGapFetcher(gap_corpus_v2()),
                catch_up=True)
        self.assertEqual(
            domaininit._iso(domaininit.read_watermark(self.db, REPO)),
            WATERMARK)
        self.assertNotEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1765")[0],
            "the gap retitle")
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)
        manifest = domaininit.initialize(
            self.db, REPO, GapFetcher(gap_corpus_v2()),
            catch_up=True)
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        self.assertEqual(manifest["landed"]["issues_rows"], 5)
        self.assertEqual(
            self._one("SELECT title FROM issues"
                      " WHERE number = 1765")[0],
            "the gap retitle")

    def test_no_watermark_refuses_and_the_full_repull_cures(self):
        """A corpus landed before the tables carried
        updated_at states no watermark (GR #1802): the
        catch-up refuses in plain words rather than
        guessing a bound, and the full re-pull — named
        as what it is, not the catch-up's shape — lands
        the corpus whole, its stamps with it, after
        which the watermark stands and the catch-up
        takes its form."""
        stampless = copy.deepcopy(FIXTURE)
        for item in stampless["issues"]:
            item.pop("updated_at", None)
        domaininit.initialize(
            self.db, REPO, FixtureFetcher(corpus=stampless))
        self.assertIsNone(domaininit.read_watermark(self.db, REPO))
        with self.assertRaises(domaininit.DomainInitError) as ctx:
            domaininit.initialize(
                self.db, REPO, FixtureFetcher(), catch_up=True)
        self.assertIn("no watermark stands", str(ctx.exception))
        self.assertIn("--full", str(ctx.exception))
        manifest = domaininit.initialize(
            self.db, REPO, FixtureFetcher(), full=True)
        self.assertEqual(manifest["act"], "full-repull")
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        self.assertEqual(manifest["landed"]["issues_rows"], 4)
        self.assertEqual(
            domaininit._iso(domaininit.read_watermark(self.db, REPO)),
            WATERMARK)
        manifest = domaininit.initialize(
            self.db, REPO, GapFetcher(FIXTURE), catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        self.assertEqual(
            manifest["reconciliation"]["gap_records"], 1)
        self.assertTrue(manifest["reconciliation"]["reconciled"])

    def test_populate_dispatches_through_the_cli(self):
        from gameright.core import cli

        fetcher = FixtureFetcher(page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("initialized", text)
        self.assertIn("RESULT PASS", text)
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)
