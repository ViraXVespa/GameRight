from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part2:
    def test_the_wake_listener_thread_survives_a_dead_ear(self):
        # GR #1891, in Step 6e's form (GR #2993): the
        # serve's wake ear survives its cycles. The
        # ear's own connection killed under it, the
        # loop re-stands, and its re-stand publishes
        # the standing generation — a write whose
        # notice no ear heard still wakes the hub, and
        # the state reads every write at the asking:
        # no composition stands between the write and
        # the read for a dropped panel to defer. The
        # frozen census stood on this thread's
        # predecessor dying silently at its first
        # error while the serve answered on.
        import threading
        import time

        import psycopg

        from gameright.signal import domainread

        # The watching connection stands in autocommit:
        # each read reads the layer as it stands now,
        # never a snapshot the first read froze.
        watch = psycopg.connect(self.dsn, autocommit=True)
        self.addCleanup(watch.close)

        def await_state(names, deadline=20.0):
            end = time.monotonic() + deadline
            while time.monotonic() < end:
                drawn = domainread.read_page_state(watch)
                standing = [w["name"]
                            for w in drawn["state"]["workers"]]
                if all(name in standing for name in names):
                    return drawn
                time.sleep(0.25)
            self.fail(f"the state never carried {names}")

        desk = self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id").fetchone()[0]
        self.db.commit()
        stop = threading.Event()
        self.domain.start_wake_listener(stop)
        try:
            wakes = self.domain.wake_hub.subscribe()
            self.addCleanup(
                self.domain.wake_hub.unsubscribe, wakes)
            # The stand publishes the standing
            # generation: the desk write above is the
            # layer's movement, carried as its moment's
            # ISO text.
            first = wakes.get(timeout=20)
            self.assertIsInstance(first, str)
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-ear-seat', 'seat', %s)", (desk,))
            self.db.commit()
            await_state(["gr-ear-seat"])
            # The write's notice wakes the hub with the
            # generation the write landed.
            woken = wakes.get(timeout=20)
            self.assertEqual(
                woken, domainread.read_generation(watch))
            # The ear's connection dies under the loop:
            # every backend on this database but the
            # test's own two — the ear's among them, and
            # the serve's write connection beside it;
            # no serve write stands past this point, and
            # the ear is the death under proof.
            own = [
                self.db.execute(
                    "SELECT pg_backend_pid()").fetchone()[0],
                watch.execute(
                    "SELECT pg_backend_pid()").fetchone()[0],
            ]
            victims = watch.execute(
                "SELECT pid FROM pg_stat_activity"
                " WHERE datname = current_database()"
                " AND pid <> ALL(%s)", (own,)).fetchall()
            self.assertTrue(victims)
            for (victim,) in victims:
                watch.execute("SELECT pg_terminate_backend(%s)",
                              (victim,))
            # A write lands while no ear stands.
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-ear-seat-2', 'seat', %s)", (desk,))
            self.db.commit()
            # The loop re-stands its ear, the thread
            # stands alive, and the re-stand publishes
            # the standing generation — the write no
            # ear heard still wakes the hub, and the
            # state carries it at the asking.
            woken = wakes.get(timeout=30)
            self.assertEqual(
                woken, domainread.read_generation(watch))
            self.assertTrue(
                self.domain._refresher_thread.is_alive())
            await_state(["gr-ear-seat-2"])
        finally:
            stop.set()

    def test_the_domain_answers_carry_no_journal_head_field(self):
        # GR #1837 (census D3): "latest" is the journal
        # envelope's head-seq field; the domain answers
        # carry no seq for it to hold, and the field does
        # not stand in them as a standing null. The
        # public leg answers from the read layer's
        # bindings at the read (GR #2776) — no
        # composition stands before it. A write stands
        # first: a layer carrying no movement answers
        # the state read not-ready by name (Step 6e),
        # and this specimen's subject is the answer's
        # shape, not its readiness.
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk')")
        self.db.commit()
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        self.assertNotIn("latest", answer)
        status, answer = self._request(
            "GET", "/claims", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertNotIn("latest", answer)

    def test_pr_verdict_refuses_the_journal_forms_issue_parameter(self):
        # GR #1837 (census D5): issue= names the journal
        # form's issue walk, which does not stand in this
        # composition; the route refuses it in plain words
        # rather than accepting it unused.
        status, answer = self._request(
            "GET", "/pr-verdict?repo=ViraXVespa/GameRight&pr=1&issue=2")
        self.assertEqual(status, 400)
        self.assertIn("does not stand here", answer["error"])

    def test_the_state_answer_carries_the_samples_series(self):
        # The monitors' serving (GR #1818, the truth
        # pass): a state read notes its sample in the
        # standing figures — the workers standing open
        # and their desks (the standing set, GR #2008),
        # not the workers table's whole
        # extents — and the answer carries the series
        # read from the samples table beside the
        # document, so the next read's series holds the
        # first read's point. The fold writes the desk
        # and its seat in two notice batches; the
        # publication lands both before the read, and
        # the read binds the views at the asking
        # (Step 6e — no refresh stands between the
        # fold and the read), so the sample carries
        # the standing set — desks 1, workers 2 — not
        # a mid-fold snapshot (desks 1, workers 1).
        status, answer = self._request("POST", "/events", {
            "type": "worker.started", "source_key": "t:series",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_000.0,
            "refs": {"parent": "GameRight", "issue_ref": "GameRight#1769"},
            "door": "signal.system", "label": "GameRight#1769",
        }, self._auth())
        self.assertEqual(status, 202)
        status, answer = self._request(
            "GET", "/state", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertIn("series", answer)
        rows = self.db.execute(
            "SELECT desks, workers FROM samples").fetchall()
        self.assertEqual(rows, [(1, 2)])
        status, answer = self._request(
            "GET", "/state", headers=self._auth())
        self.assertEqual(status, 200)
        pts = answer["series"]["pts"]
        self.assertEqual(len(pts), 1)
        self.assertEqual(pts[0]["desks"], 1)
        self.assertEqual(pts[0]["workers"], 2)
