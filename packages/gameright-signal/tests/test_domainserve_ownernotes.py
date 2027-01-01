"""GR #3040 leg 7's machinery proof: the owner-notes
homing cycle seated as a serve-estate cycle — the
owner notes consumer's cycle (GR #2338) standing
beside the database in the serve's composition, the
landed consumer class deleted on the Author's
ruling. The specimens are the consumer specimens'
(the homing specimens inside test_ownerauth_3),
re-pinned at the estate grain behaviour for
behaviour: the cycle homes every unhomed note
through the platform act — the card note to its own
issue, the inbox note to the repo's Design inbox —
and records where each landed on the row, through
an injected runner; a refused homing leaves its row
standing for the next cycle; the ear stands named
on its own connection, a killed ear connection is
re-stood and homes the next note, and a failing
cycle leaves its rows standing for the next
cycle's retry. Against the seat's own scratch
database, in the domain suites' form."""
from __future__ import annotations

import os
import threading
import time
import unittest
from unittest import mock

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn

_COMMENT_URL = ("https://github.com/ViraXVespa/GameRight"
                "/issues/2400#issuecomment-1")
_INBOX_ISSUE_URL = ("https://github.com/ViraXVespa/GameRight"
                    "/issues/2400")


class _Platform:
    """The platform double, in the retired consumer
    specimens' form: the Design inbox does not stand
    until it is created, and each call is answered in
    gh's own output form."""

    def __init__(self):
        self.calls = []

    def __call__(self, argv, *, timeout=600):
        self.calls.append(list(argv))
        if argv[1:3] == ["issue", "list"]:
            return 0, "[]"
        if argv[1:3] == ["issue", "create"]:
            return 0, _INBOX_ISSUE_URL
        return 0, _COMMENT_URL


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class OwnerNotesCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3040_test_ownernotes_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainschema, ownerauth
        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)
        self.ownerauth = ownerauth
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)

    def _rows(self):
        return self.db.execute(
            "SELECT id, homed_ref FROM owner_notes"
            " ORDER BY id").fetchall()

    def _note(self, body, *, kind="card", issue=7):
        note = self.ownerauth.OwnerNotes.add(
            self.db, author="ViraXVespa", body=body,
            home={"repo": "ViraXVespa/GameRight",
                  "issue": issue, "kind": kind})
        self.db.commit()
        return note["id"]

    def test_the_cycle_homes_card_and_inbox_notes(self):
        card = self._note("for the card")
        inbox = self._note("for the inbox", kind="inbox",
                           issue=None)
        platform = _Platform()
        result = self.serve.derive_ownernotes_cycle(run=platform)
        self.assertEqual(len(result.homed), 2)
        self.assertIn(f"#{card} ", result.homed[0])
        self.assertIn(_COMMENT_URL, result.homed[0])
        self.assertIn(f"#{inbox} ", result.homed[1])
        self.assertEqual(result.refused, [])
        refs = {row[0]: row[1] for row in self._rows()}
        self.assertEqual(refs[card], _COMMENT_URL)
        self.assertEqual(refs[inbox], _COMMENT_URL)
        self.assertEqual(
            self.ownerauth.OwnerNotes.unhomed(self.db), [])
        # A second cycle homes nothing: the rows stand
        # homed, outside the cycle's read.
        again = self.serve.derive_ownernotes_cycle(run=platform)
        self.assertEqual(again.homed, [])

    def test_a_refused_homing_leaves_the_row_standing(self):
        card = self._note("for the card")

        def refusing(argv, *, timeout=600):
            return 1, "gh: the platform refused"

        result = self.serve.derive_ownernotes_cycle(run=refusing)
        self.assertEqual(result.homed, [])
        self.assertEqual(len(result.refused), 1)
        self.assertIn(f"owner note #{card}:",
                      result.refused[0])
        self.assertIn("the platform refused",
                      result.refused[0])
        refs = {row[0]: row[1] for row in self._rows()}
        self.assertIsNone(refs[card])

    def _ear_named(self, application_name):
        self.db.rollback()
        return self.db.execute(
            "SELECT count(*) FROM pg_stat_activity"
            " WHERE application_name = %s",
            (application_name,)).fetchone()[0]

    def _wait_until(self, predicate, seconds=15):
        deadline = time.time() + seconds
        while time.time() < deadline:
            if predicate():
                return True
            time.sleep(0.1)
        return predicate()

    def test_the_ear_restands_a_killed_connection(self):
        # The ear is the estate's standing form: its
        # connection killed under it, the ear re-stands
        # on the channels and homes the next note —
        # GR #2443's re-standing discipline, carried at
        # the ear's grain (the estate's write connection
        # is the serve's own and is not the ear's to
        # re-stand).
        platform = _Platform()
        stop = threading.Event()
        self.addCleanup(stop.set)
        with mock.patch(
                "gameright.signal.publish.domain_serve_ownernotes"
                "._run", platform):
            self.serve.start_ownernotes_cycle(stop)
            self.assertTrue(self._wait_until(
                lambda: self._ear_named("serve-ownernotes") == 1))
            self.db.execute(
                "SELECT pg_terminate_backend(pid)"
                " FROM pg_stat_activity"
                " WHERE application_name = 'serve-ownernotes'")
            self.db.commit()
            self.assertTrue(self._wait_until(
                lambda: self._ear_named("serve-ownernotes") == 1))
            note = self._note("after the re-stand")
            self.assertTrue(self._wait_until(
                lambda: bool([
                    r for r in self._rows()
                    if r[0] == note and r[1] == _COMMENT_URL])))

    def test_a_failing_cycle_leaves_its_rows_standing(self):
        # A cycle whose platform act fails homes
        # nothing and raises nothing out of the ear:
        # the note stands unhomed, and the next cycle
        # — the platform answering again — homes it.
        calls = {"n": 0}

        def flaky(argv, *, timeout=600):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("the platform is down")
            return _Platform()(argv, timeout=timeout)

        note = self._note("the note")
        stop = threading.Event()
        self.addCleanup(stop.set)
        with mock.patch(
                "gameright.signal.publish.domain_serve_ownernotes"
                "._run", flaky):
            self.serve.start_ownernotes_cycle(stop)
            self.assertTrue(self._wait_until(
                lambda: calls["n"] >= 1))
            # The stand-up cycle failed on the act; the
            # row stands unhomed and the ear stands.
            self.assertTrue(self._wait_until(
                lambda: self._ear_named("serve-ownernotes") == 1))
            self.assertIsNone(
                {r[0]: r[1] for r in self._rows()}[note])
            # A fresh note's write fires the domain
            # notice; the ear cycles and homes both.
            second = self._note("the second note")
            self.assertTrue(self._wait_until(
                lambda: all(
                    r[1] == _COMMENT_URL for r in self._rows())))


if __name__ == "__main__":
    unittest.main()
