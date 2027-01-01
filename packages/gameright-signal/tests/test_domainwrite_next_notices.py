from __future__ import annotations
from domainwritekit import *  # noqa: F401,F403


class DomainWritePostgres_part12:
    # -- the notices record (GR #3027) --------

    def _notice_rows(self, channel=None):
        if channel is None:
            return self.db.execute(
                "SELECT channel, payload FROM notices"
                " ORDER BY id").fetchall()
        return self.db.execute(
            "SELECT channel, payload FROM notices"
            " WHERE channel = %s ORDER BY id",
            (channel,)).fetchall()

    def test_a_domain_write_lands_its_notices_in_the_record(self):
        # The desk's acceptance, first form: a notice
        # fired through the writer's own route stands
        # in the record with its channel, its payload
        # as fired, and its moment.
        self.writer.worker_event(self._worker_event(
            "worker.started", 1000.0, worker="gr-seat-a",
            sub_contact="GameRight", refs={"parent": ""},
            label="x"))
        rows = self._notice_rows("gameright_domain")
        self.assertTrue(rows)
        self.assertTrue(any(
            '"table":"workers"' in payload
            and "gr-seat-a" in payload
            for _, payload in rows))
        moment = self.db.execute(
            "SELECT fired_at FROM notices"
            " ORDER BY id LIMIT 1").fetchone()[0]
        self.assertIsNotNone(moment)

    def test_a_trigger_firing_lands_in_the_record(self):
        # A schema trigger's firing is recorded by
        # the same route: the delivery notice stands
        # with the payload the trigger fired, exactly
        # as fired.
        self.db.execute(
            "INSERT INTO deliveries (desk, kind)"
            " VALUES ('GameRight', 'ask')")
        self.db.commit()
        rows = self._notice_rows("gameright_domain")
        self.assertTrue(any(
            '"table":"deliveries"' in payload
            and '"key":"GameRight"' in payload
            for _, payload in rows))

    def test_a_rolled_back_firing_stands_nowhere(self):
        # The acceptance's negative: a firing inside a
        # rolled-back transaction leaves no row — the
        # record holds exactly the delivered notices,
        # because the row and the notice commit
        # together or neither does.
        self.db.execute(
            "SELECT record_notice('gameright_domain',"
            " '{\"table\":\"specimen\"}')")
        self.db.rollback()
        self.assertEqual(self._notice_rows(), [])
