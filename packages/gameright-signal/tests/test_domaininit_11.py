from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import FixtureFetcher, GapFetcher, REPO, gap_corpus_v2


class DomainInitPostgres_part4:
    """The undated heal (GR #1917): the catch-up's
    eligibility leg, proved against the migration's
    own shape — rows standing without their stamps,
    written undated by a direct write, as the
    cutover's carry landed them."""

    def _null_stamps(self, number, tables=("issues",)):
        for table in tables:
            self.db.execute(
                f"UPDATE {table} SET opened_at = NULL,"
                " updated_at = NULL WHERE number = %s",
                (number,))
        self.db.commit()

    def test_catch_up_heals_the_undated_rows(self):
        """Rows the bound cannot reach — an old
        plain issue and a pull request, both undated
        in the tables, their true records older than
        the bound — are re-read by number in the
        catch-up's own act and land dated: opened_at
        the platform's created_at, in both of the
        pull request's rows. A dated row's opened_at
        stands byte-identical across the act."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        dated_before = self._one(
            "SELECT opened_at FROM issues WHERE number = 1760")[0]
        self._null_stamps(952)
        self._null_stamps(1718, tables=("issues", "pull_requests"))
        self.assertEqual(
            domaininit.read_undated_numbers(self.db, REPO),
            [952, 1718])
        fetcher = GapFetcher(gap_corpus_v2(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        self.assertEqual(manifest["act"], "caught-up")
        # The leg, stated in the manifest.
        heal = manifest["heal"]
        self.assertEqual(heal["form"], "undated-eligibility")
        self.assertEqual(heal["eligible"], 2)
        self.assertEqual(heal["re_read"], 2)
        self.assertEqual(heal["absent_on_platform"], [])
        self.assertEqual(heal["remaining_undated"], [])
        self.assertTrue(heal["reconciled"])
        # The cost counts the leg's requests with
        # every request: the gap's six, the heal's
        # two, the divergence leg's open-set two
        # (GR #2478 — its divergent set here stands
        # empty: every divergent number the gap
        # already carries).
        self.assertEqual(manifest["cost"]["requests_issued"], 10)
        self.assertEqual(len(fetcher.requests), 10)
        self.assertIn((f"repos/{REPO}/issues/952", 1),
                      fetcher.requests)
        self.assertIn((f"repos/{REPO}/issues/1718", 1),
                      fetcher.requests)
        # The gap's own reconciliation is the gap's:
        # three records, standing, reconciled.
        rec = manifest["reconciliation"]
        self.assertEqual(rec["gap_records"], 3)
        self.assertTrue(rec["reconciled"])
        # The healed rows carry the records' own
        # stamps, the pull request in both its rows.
        row = self._one(
            "SELECT opened_at, updated_at FROM issues"
            " WHERE number = 952")
        self.assertEqual(row[0].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-17T11:47:02Z")
        self.assertEqual(row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-18T16:02:42Z")
        row = self._one(
            "SELECT opened_at, updated_at FROM pull_requests"
            " WHERE number = 1718")
        self.assertEqual(row[0].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-22T01:24:00Z")
        self.assertEqual(row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-22T02:08:42Z")
        row = self._one(
            "SELECT opened_at FROM issues WHERE number = 1718")
        self.assertEqual(row[0].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-22T01:24:00Z")
        # The dated row kept its opened_at exactly:
        # the re-reads fill nulls, move nothing standing.
        self.assertEqual(
            self._one("SELECT opened_at FROM issues"
                      " WHERE number = 1760")[0], dated_before)
        self.assertEqual(
            domaininit.read_undated_numbers(self.db, REPO), [])

    def test_catch_up_with_no_undated_rows_asks_nothing(self):
        """The standing case: every row dated, the
        leg reads an empty eligibility, issues no
        by-number read, and the manifest states the
        zero."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        fetcher = GapFetcher(gap_corpus_v2(), page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        heal = manifest["heal"]
        self.assertEqual(heal["eligible"], 0)
        self.assertEqual(heal["re_read"], 0)
        self.assertEqual(heal["remaining_undated"], [])
        self.assertTrue(heal["reconciled"])
        # The gap's six and the divergence leg's
        # open-set two (GR #2478); the leg's by-number
        # reads stand at none, as the heal's do.
        self.assertEqual(manifest["cost"]["requests_issued"], 8)
        self.assertFalse(any(
            endpoint.rsplit("/", 1)[-1].isdigit()
            and "/issues/" in endpoint
            for endpoint, _ in fetcher.requests))

    def test_an_absent_record_is_named_not_healed(self):
        """A hard deletion under the heal: the row
        stands undated, the platform states the
        number absent, and the leg lands nothing and
        hides nothing — the manifest names the number
        absent and the row still undated."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        self._null_stamps(952)
        corpus = gap_corpus_v2()
        corpus["issues"] = [
            item for item in corpus["issues"]
            if int(item["number"]) != 952]
        fetcher = GapFetcher(corpus, page_size=2)
        manifest = domaininit.initialize(
            self.db, REPO, fetcher, catch_up=True)
        heal = manifest["heal"]
        self.assertEqual(heal["eligible"], 1)
        self.assertEqual(heal["re_read"], 0)
        self.assertEqual(heal["absent_on_platform"], [952])
        self.assertEqual(heal["remaining_undated"], [952])
        self.assertFalse(heal["reconciled"])
        row = self._one(
            "SELECT opened_at FROM issues WHERE number = 952")
        self.assertIsNone(row[0])
