from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
from gameright.signal import domainschema  # noqa: E402


class DomainSchemaPostgres_part5:
    """The diff apply's specimens (GR #2210): the fast
    path that takes no domain lock, and the changed
    apply that runs only the statements whose objects
    do not stand — the two forms the adoption's
    timeout was cured by."""

    def _apply_past_holder(self, holder_sql):
        """Run an apply on its own connection while a
        holder transaction stands open on another:
        (report, waited). The holder is committed
        either way before the answer returns, so a
        waited apply is released, not left hanging."""
        import threading

        import psycopg

        holder = psycopg.connect(self.dsn)
        holder.execute(holder_sql)
        outcome: dict = {}

        def run() -> None:
            conn = psycopg.connect(self.dsn)
            try:
                outcome["report"] = domainschema.apply_schema(conn)
            except Exception as exc:  # surfaced by the assert
                outcome["error"] = exc
            finally:
                conn.close()

        thread = threading.Thread(target=run)
        thread.start()
        thread.join(timeout=30)
        waited = thread.is_alive()
        holder.commit()
        holder.close()
        thread.join(timeout=30)
        self.assertNotIn("error", outcome)
        return outcome.get("report"), waited

    def test_the_fast_path_takes_no_domain_lock(self):
        # The standing record names this build's form
        # (setUp's apply wrote it): a re-apply stands
        # down at the record, having asked for no lock
        # on any domain relation — a holder standing
        # open on the issue table, whose ALTERs the old
        # form re-stated on every adoption, does not
        # delay it at all.
        report, waited = self._apply_past_holder(
            "SELECT count(*) FROM issues")
        self.assertFalse(waited)
        self.assertTrue(report["standing"])
        self.assertEqual(report["executed"], 0)
        self.assertEqual(
            report["skipped"], len(domainschema.SCHEMA_STATEMENTS))

    def test_a_changed_apply_runs_only_what_does_not_stand(self):
        # Three objects struck and the record struck
        # with them (the unadopted amendment's shape):
        # the apply restores exactly the struck objects
        # and skips the standing set — and a holder on
        # an unrelated relation, whose locks the struck
        # statements never ask for, does not delay it.
        self.db.execute("DROP INDEX samples_at")
        self.db.execute(
            "ALTER TABLE workers"
            " DROP CONSTRAINT workers_direction_relay_fk")
        self.db.execute(
            "DROP TRIGGER domain_observed_finish_notify"
            " ON surface_observations")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        report, waited = self._apply_past_holder(
            "SELECT count(*) FROM wake_entries")
        self.assertFalse(waited)
        self.assertFalse(report["standing"])
        self.assertLess(report["executed"], report["skipped"])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('samples_at')").fetchone()[0])
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM pg_constraint WHERE conname ="
            " 'workers_direction_relay_fk'").fetchone())
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM pg_trigger WHERE tgname ="
            " 'domain_observed_finish_notify'"
            " AND NOT tgisinternal").fetchone())
        # The record names the whole standing again:
        # the next apply is the fast path's.
        again = domainschema.apply_schema(self.db)
        self.assertTrue(again["standing"])

    def test_an_object_lost_under_an_agreeing_record(self):
        # The census is the fast path's second leg: the
        # claim view struck while the record stands in
        # agreement — the incident a hand re-adoption is
        # the named cure for — meets the diff, not the
        # fast path, and the view stands again.
        self.db.execute("DROP VIEW issue_claim")
        self.db.commit()
        report = domainschema.apply_schema(self.db)
        self.assertFalse(report["standing"])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('issue_claim')").fetchone()[0])
        again = domainschema.apply_schema(self.db)
        self.assertTrue(again["standing"])
