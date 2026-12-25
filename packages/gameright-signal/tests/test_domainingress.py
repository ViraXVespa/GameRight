"""The Author's ingress route (GR #1730): her input
through the livestream work's own route — screened,
condensed, checked — landing in ``sanitized_texts``,
and the page's read drawing from that table only, only
while the livestream stands running.

The specimens: a 🤦-carrying input lands its ``facepalm``
flags value on the stored row, the check run on the
processed output (a 🤦 the condensation trims away lands
no flag), with no watcher anywhere in the path — the
route is the one write act; a credential-shaped string
never reaches the stored body, by either screen pass;
the notice fired at commit is a key, not the record;
a redelivery of one ledger entry writes no second row;
the display read returns nothing while the livestream
stands off and the stored rows while it stands on.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainingress, domainschema  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
SECRET = "ghp_" + "A" * 32


class IngressShapeTests(unittest.TestCase):
    """The route's denomination, no server: the check's
    table stands inside the schema's closed flags set,
    the screen and the condensation behave as the module
    states, and the display read's SQL names one table."""

    def test_ambiguous_cases_stand_inside_the_closed_set(self):
        for _marker, flag in domainingress.AMBIGUOUS_CASES:
            self.assertIn(flag, domainschema.FIGURE_FLAGS)

    def test_facepalm_is_the_first_case(self):
        self.assertEqual(
            domainingress.AMBIGUOUS_CASES[0], ("🤦", "facepalm"))

    def test_screen_names_the_class_and_carries_no_value(self):
        text, hit = domainingress.screen(
            f"the deploy token is {SECRET} and it works")
        self.assertEqual(hit, ("token-shape",))
        self.assertNotIn(SECRET, text)
        self.assertIn("[screened: token-shape]", text)

    def test_screen_credential_assignment(self):
        text, hit = domainingress.screen("note: password = hunter2 ok")
        self.assertIn("credential-assignment", hit)
        self.assertNotIn("hunter2", text)

    def test_screen_clean_text_passes_whole(self):
        text, hit = domainingress.screen("the dungeon run went well")
        self.assertEqual((text, hit), ("the dungeon run went well", ()))

    def test_condense_keeps_short_text_whole(self):
        self.assertEqual(
            domainingress.condense("One short line."), "One short line.")

    def test_condense_holds_the_budget(self):
        long = " ".join(
            f"Sentence number {n} stands here." for n in range(30))
        out = domainingress.condense(long)
        self.assertLessEqual(
            len(out.split()), domainingress.CONDENSED_WORD_BUDGET)
        self.assertTrue(out.startswith("Sentence number 0"))

    def test_condense_is_deterministic(self):
        long = " ".join(f"Word{n} follows." for n in range(40))
        self.assertEqual(
            domainingress.condense(long), domainingress.condense(long))

    def test_process_lands_the_flag_from_the_output(self):
        out = domainingress.process_text("the run crashed again 🤦")
        self.assertEqual(out.flags, ("facepalm",))
        self.assertIn("🤦", out.body)

    def test_process_no_flag_when_the_marker_is_trimmed(self):
        # The check runs on the processed output: a 🤦 in a
        # sentence the condensation drops lands no flag.
        raw = " ".join(
            f"Filler sentence {n} stands here." for n in range(20))
        raw += " The crash was something else entirely 🤦"
        out = domainingress.process_text(raw)
        self.assertNotIn("🤦", out.body)
        self.assertEqual(out.flags, ())

    def test_process_screens_before_it_stores(self):
        out = domainingress.process_text(
            f"shipping with {SECRET} in the log 🤦")
        self.assertNotIn(SECRET, out.body)
        self.assertEqual(out.screened, ("token-shape",))
        self.assertEqual(out.flags, ("facepalm",))

    def test_display_read_names_one_table(self):
        source = (Path(domainingress.__file__).parent / "author.py").read_text(encoding="utf-8")
        display = source[source.index("def display_texts"):]
        self.assertIn("FROM sanitized_texts", display)
        for other in ("journal", "issues", "workers", "deliveries"):
            self.assertNotIn(other, display)


class IngressPostgresTests(unittest.TestCase):
    """The route over a real Postgres server, in the
    domain tests' standing form: the class stands only
    where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_ingress_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.route = domainingress.AuthorIngress(self.db)

    def tearDown(self):
        self.db.close()

    def _rows(self):
        return self.db.execute(
            "SELECT id, source_ref, body, flags FROM sanitized_texts"
            " ORDER BY id"
        ).fetchall()

    # -- the write --

    def test_receive_stores_the_processed_row(self):
        receipt = self.route.receive("journal:101", "the run crashed 🤦")
        self.assertEqual(receipt.writes, ("sanitized_text.insert",))
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], receipt.row_id)
        self.assertEqual(rows[0][1], "journal:101")
        self.assertEqual(rows[0][2], "the run crashed 🤦")
        self.assertEqual(rows[0][3], ["facepalm"])

    def test_receive_fires_a_key_notice_at_commit(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute(
                f"LISTEN {domainingress.DOMAIN_CHANNEL}")
            self.route.receive("journal:102", "a plain note")
            notices = list(listener.notifies(timeout=5))
            self.assertEqual(len(notices), 1)
            self.assertEqual(
                notices[0].payload,
                '{"id":1,"key":"journal:102","table":"sanitized_texts"}')
        finally:
            listener.close()

    def test_credential_never_reaches_the_stored_body(self):
        receipt = self.route.receive(
            "journal:103", f"watch the log, it printed {SECRET} again")
        self.assertEqual(receipt.screened, ("token-shape",))
        rows = self._rows()
        self.assertNotIn(SECRET, rows[0][2])
        self.assertNotIn(SECRET, str(rows))

    def test_redelivery_writes_no_second_row(self):
        first = self.route.receive("journal:104", "same entry 🤦")
        second = self.route.receive("journal:104", "same entry 🤦")
        self.assertEqual(second.writes, ())
        self.assertEqual(second.row_id, first.row_id)
        self.assertEqual(second.flags, ("facepalm",))
        self.assertEqual(len(self._rows()), 1)

    # -- the display read --

    def test_display_is_absent_while_the_livestream_stands_off(self):
        self.route.receive("journal:105", "for the viewers 🤦")
        self.assertEqual(
            domainingress.display_texts(self.db, livestream_running=False),
            [])

    def test_display_reads_the_stored_rows_while_running(self):
        self.route.receive("journal:106", "first note")
        self.route.receive("journal:107", "second note 🤦")
        shown = domainingress.display_texts(
            self.db, livestream_running=True)
        self.assertEqual(
            [row["source_ref"] for row in shown],
            ["journal:107", "journal:106"])
        self.assertEqual(shown[0]["flags"], ["facepalm"])
        self.assertEqual(shown[1]["flags"], [])

    def test_figures_accounting_counts_the_landed_flag(self):
        # The read layer's standing form over the same
        # table: the figures accounting is a count over
        # the rows carrying the value — this route's rows
        # are what it counts.
        from gameright.signal import domainread

        domainread.apply_read_layer(self.db)
        self.route.receive("journal:108", "one 🤦")
        self.route.receive("journal:109", "two 🤦 and plain")
        self.route.receive("journal:110", "no figure here")
        row = self.db.execute(
            "SELECT hits FROM standing_figures WHERE flag = 'facepalm'"
        ).fetchone()
        self.assertEqual(row[0], 2)


if __name__ == "__main__":
    unittest.main()
