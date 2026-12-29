from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part2:
    def test_the_refresher_thread_survives_a_dropped_panel_and_a_dead_ear(self):
        # GR #1891: the serve's refresher loop survives
        # its cycles. A panel dropped under the standing
        # ear (the read layer's re-application window)
        # defers a cycle and the retry recomposes whole
        # when the panel stands again; the ear's own
        # connection killed under it, the loop re-stands
        # and its stand's refresh closes the window —
        # a write whose notice no ear heard still lands
        # in the composed state. The frozen census stood
        # on this thread dying silently at its first
        # error while the serve answered on.
        import threading
        import time

        import psycopg

        from gameright.signal import domainread

        # The watching connection stands in autocommit:
        # each poll reads the record as it stands now,
        # never a snapshot the first poll froze.
        watch = psycopg.connect(self.dsn, autocommit=True)
        self.addCleanup(watch.close)

        def await_state(names, deadline=20.0):
            end = time.monotonic() + deadline
            while time.monotonic() < end:
                drawn = domainread.read_state(watch)
                standing = [w["name"]
                            for w in drawn["state"]["workers"]]
                if all(name in standing for name in names):
                    return drawn
                time.sleep(0.25)
            self.fail(f"the composed state never carried {names}")

        def await_record(predicate, deadline=20.0):
            end = time.monotonic() + deadline
            while time.monotonic() < end:
                rows = watch.execute(
                    "SELECT keys, form FROM presentation_refreshes"
                    " ORDER BY generation DESC LIMIT 5").fetchall()
                if any(predicate(keys, form) for keys, form in rows):
                    return
                time.sleep(0.25)
            self.fail("the refresh record never stood as awaited")

        desk = self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id").fetchone()[0]
        self.db.commit()
        stop = threading.Event()
        self.domain.start_refresher(stop)
        try:
            # The stand's own refresh: its record names
            # the stand among its keys.
            await_record(lambda keys, form: "restand" in keys)
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-loop-seat', 'seat', %s)", (desk,))
            self.db.commit()
            await_state(["gr-loop-seat"])
            # The panel drops under the standing ear:
            # a cycle defers, its record naming the form.
            # The drop carries the cascade (GR #2551):
            # the composition stands on the panels, so
            # the lost panel takes the composition and
            # its panel with it, and the re-application
            # stands all three again.
            self.db.execute(
                "DROP MATERIALIZED VIEW presentation_workers CASCADE")
            self.db.commit()
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-loop-seat-2', 'seat', %s)", (desk,))
            self.db.commit()
            await_record(lambda keys, form: form == "deferred")
            # The re-application stands the panel again;
            # the standing keys' retry recomposes whole.
            domainread.apply_read_layer(self.db)
            await_state(["gr-loop-seat-2"])
            # The ear's connection dies under the loop:
            # it re-stands, and the write that lands in
            # the window still reaches the composed state.
            gen0 = watch.execute(
                "SELECT max(generation) FROM presentation_refreshes"
            ).fetchone()[0]
            # Every backend on this database but the
            # test's own two: the ear's among them, and
            # the serve's write connection beside it —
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
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-loop-seat-3', 'seat', %s)", (desk,))
            self.db.commit()
            await_state(["gr-loop-seat-3"])
            # The re-stand's own refresh stands in the
            # record past the generation the kill left.
            rows = watch.execute(
                "SELECT generation, keys FROM presentation_refreshes"
                " WHERE generation > %s ORDER BY generation",
                (gen0,)).fetchall()
            self.assertTrue(
                any("restand" in keys for _gen, keys in rows),
                "no re-stand refresh followed the ear's death")
        finally:
            stop.set()

    def test_the_domain_answers_carry_no_journal_head_field(self):
        # GR #1837 (census D3): "latest" is the journal
        # envelope's head-seq field; the domain answers
        # carry no seq for it to hold, and the field does
        # not stand in them as a standing null.
        # The public document stands composed first, in
        # the serve loop's form (GR #2420, slice 3): the
        # public leg answers from the stored projection.
        from gameright.signal.publish.domain_serve_health import (
            PublicDocumentComposer)

        PublicDocumentComposer().compose(
            self.db, {"deferred": False})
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
        # and its seat in two notice batches; the cycle
        # this specimen drives lands both before the
        # read (GR #2551's scoped refresh), so the
        # sample carries the converged set — desks 1,
        # workers 2 — not the mid-fold snapshot the
        # pre-cure refresh left standing at the read
        # (desks 1, workers 1).
        import psycopg

        from gameright.signal import domainread

        conn = psycopg.connect(self.dsn)
        refresher = domainread.PresentationRefresher(conn)
        refresher.listen()
        self.addCleanup(conn.close)
        status, answer = self._request("POST", "/events", {
            "type": "worker.started", "source_key": "t:series",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_000.0,
            "refs": {"parent": "GameRight", "issue_ref": "GameRight#1769"},
            "door": "signal.system", "label": "GameRight#1769",
        }, self._auth())
        self.assertEqual(status, 202)
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                break
        self.assertIsNotNone(record)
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
