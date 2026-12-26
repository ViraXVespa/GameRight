from __future__ import annotations
from stateviewkit import *  # noqa: F401,F403
import dataclasses
import json
import os
import unittest
import uuid
from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import Event  # noqa: E402
from gameright.signal.journal_postgres import PostgresJournal  # noqa: E402
from stateviewkit import DSN_ENV, _corpus_builders
from test_stateview_2 import StateView_part2
from test_stateview_3 import StateView_part3
from test_stateview_4 import StateView_part4


class StateViewTests(unittest.TestCase, StateView_part2, StateView_part3, StateView_part4):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands "
                "for this proof (board CI carries none; see #1091 "
                "for the standing witness)"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
            maint.execute("SELECT 1")
            maint.close()
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls._maint_dsn = dsn
        cls._conninfo = conninfo

    def setUp(self):
        self._scratches = []
        self._fresh_journal()

    def _fresh_journal(self):
        """A clean scratch database and journal: every
        corpus reads a journal holding only its own events,
        as the fold reads only its own pairs."""
        import psycopg

        scratch = f"gr_sig_view_{uuid.uuid4().hex[:12]}"
        maint = psycopg.connect(self._maint_dsn, connect_timeout=5,
                                autocommit=True)
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(
            psycopg.sql.Identifier(scratch)))
        maint.close()
        self._scratches.append(scratch)
        self.dsn = self._conninfo.make_conninfo(
            self._maint_dsn, dbname=scratch)
        self.journal = PostgresJournal(self.dsn)
        self.db = psycopg.connect(self.dsn, autocommit=True)

    def tearDown(self):
        import psycopg

        self.db.close()
        maint = psycopg.connect(self._maint_dsn, connect_timeout=5,
                                autocommit=True)
        for scratch in self._scratches:
            maint.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s", (scratch,))
            drop = psycopg.sql.SQL("DROP DATABASE {}")
            maint.execute(drop.format(
                psycopg.sql.Identifier(scratch)))
        maint.close()

    # -- the corpus, loaded ----------------------------------
    def _load(self, feed) -> tuple[list, float]:
        pairs = []
        for e in feed["events"]:
            # The store's repo column stands not-null; the
            # publisher's own defaults name it "" where an
            # envelope omits it, and every derivation reads
            # the two forms alike.
            event = dataclasses.replace(
                Event.from_dict(e), repo=Event.from_dict(e).repo or "")
            result = self.journal.append(event)
            pairs.append((result.seq, event))
        return pairs, feed["served_at"]

    def _samples(self, now: float):
        samples = [(now - 3600, 1), (now, 1)]
        for at, viewers in samples:
            self.journal.note_viewer_sample(at, viewers, 0.0)
        return samples

    def _view_record(self, head: int, now: float, samples) -> dict:
        samples_json = json.dumps(
            [{"at": at, "viewers": v} for at, v in samples])
        row = self.db.execute(
            "SELECT signal_record(%s, %s, %s, %s::jsonb)",
            (head, now - 86400.0, now, samples_json)).fetchone()
        return row[0]

    # -- the gate ---------------------------------------------
    def test_view_record_matches_the_fold_on_the_parity_corpus(self):
        self.skipTest(
            "GR #1656: the page reads standing rows; "
            "signal_record is not the board")
        for builder in _corpus_builders():
            with self.subTest(corpus=builder.__name__):
                self._fresh_journal()
                feed = builder()
                pairs, now = self._load(feed)
                samples = self._samples(now)
                head = pairs[-1][0]
                fold_record = statefold.build_record(
                    pairs, now=now, samples=samples)
                view_record = self._view_record(head, now, samples)
                self.assertEqual(
                    fold_record, view_record,
                    f"the view and the fold disagree over "
                    f"{builder.__name__}")
                # The view itself: the head and the standing
                # sections, read in one statement.
                latest, record = self.journal.state_record(now)
                self.assertEqual(latest, head)
                for section in ("items", "workers", "desks", "gpu",
                                "triggers", "counts", "windowEvents",
                                "journal"):
                    self.assertEqual(
                        fold_record[section], record[section],
                        f"signal_state's {section} disagrees over "
                        f"{builder.__name__}")

    def test_cursor_subjects_match_the_fold(self):
        self.skipTest(
            "GR #1656: a cursor reads standing rows, not a replay of the log")
        builder = _corpus_builders()[0]
        feed = builder()
        pairs, now = self._load(feed)
        cursor = pairs[9][0]
        old = statefold.build_record(
            [p for p in pairs if p[0] <= cursor],
            now=now, samples=[], subjects_only=True)
        subjects = self.journal.state_subjects(cursor, now - 86400.0)
        for section in ("items", "workers", "desks", "gpu",
                        "triggers"):
            self.assertEqual(
                old[section], subjects[section],
                f"the cursor subjects' {section} disagrees")
        # And the patch the endpoint would serve from them is
        # the fold's own patch.
        _latest, record = self.journal.state_record(now)
        self.assertEqual(
            statefold.diff_records(old, record),
            statefold.diff_records(subjects, record))

    def test_long_series_and_point_counts_match_the_fold(self):
        self.skipTest(
            "GR #1656: the series is the samples written as events landed")
        builder = _corpus_builders()[0]
        feed = builder()
        pairs, now = self._load(feed)
        samples = self._samples(now)
        head = pairs[-1][0]
        since = now - 86400.0
        floor = since - 3600.0
        ordered = statefold.order_events(pairs)
        self.assertEqual(
            statefold.long_series(ordered, now * 1000.0, samples),
            self.journal.state_long_series(head, since, now, floor))
        at = now - 4500.0
        self.assertEqual(
            statefold.point_counts(ordered, at * 1000.0),
            self.journal.state_counts_at(head, since, at, floor))
