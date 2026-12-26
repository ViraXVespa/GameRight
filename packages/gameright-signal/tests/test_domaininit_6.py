from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import io
from contextlib import redirect_stdout
from unittest import mock
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import FIXTURE, FixtureFetcher, GapFetcher, REPO, WATERMARK, gap_corpus_v2


class DomainInitPostgres_part3:
    def test_populate_catch_up_dispatches_through_the_cli(self):
        from gameright.core import cli

        domaininit.initialize(self.db, REPO, FixtureFetcher())
        # The command is its own process on its own
        # connection: close this connection's read
        # transaction, or the schema act on the other
        # connection waits on its locks forever.
        self.db.commit()
        fetcher = GapFetcher(gap_corpus_v2(), page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn, "--catch-up"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("caught-up", text)
        self.assertIn(f"bound: since {WATERMARK}", text)
        self.assertIn("RESULT PASS", text)

    def test_populate_full_dispatches_through_the_cli(self):
        from gameright.core import cli

        domaininit.initialize(self.db, REPO, FixtureFetcher())
        self.db.commit()  # the command's own connection, as above
        fetcher = FixtureFetcher(page_size=2)
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn, "--full"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("full-repull", text)
        self.assertIn("RESULT PASS", text)
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)

    def test_populate_names_one_act_not_both(self):
        from gameright.core import cli

        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["signal", "populate", "--repo", REPO,
                             "--dsn", self.dsn,
                             "--catch-up", "--full"])
        self.assertNotEqual(code, 0)
        self.assertIn("not both", out.getvalue())

    def test_populate_stands_the_read_layer(self):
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
        self.assertIn("read layer", out.getvalue())
        # The prepared presentation state stands: the
        # serve's state poll answers from the read
        # layer's views, and the act that populates
        # stands them — a populate without them leaves
        # the server half-initialized.
        self.assertEqual(
            self._one("SELECT count(*) FROM standing_issues")[0], 4)

    def test_a_comment_outside_the_corpus_lands_nothing(self):
        from gameright.signal import domainschema

        domainschema.apply_schema(self.db)
        pull = {
            "issues": [FIXTURE["issues"][3]],  # #1765 alone
            "comments": [{
                "id": 1, "body": "/claim by a stranger",
                "created_at": "2026-12-22T00:00:00Z",
                "user": {"login": "someone"},
                "issue_url": ("https://api.github.com/repos/"
                              "ViraXVespa/GameRight/issues/9999"),
            }],
            "requests": [], "rate_before": None, "rate_after": None,
            "seconds": 0.0,
        }
        counts = domaininit.populate(self.db, REPO, pull)
        self.assertEqual(counts["comments_without_issue"], 1)
        self.assertEqual(counts["issues_rows"], 1)
        self.assertEqual(counts["claims_standing"], 0)
