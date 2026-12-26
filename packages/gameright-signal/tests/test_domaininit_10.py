from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import unittest


class FullRepullLockForm_part2:
    def test_read_layer_application_holds_no_lock_across_statements(self):
        import threading
        import time

        import psycopg

        from gameright.signal import domainread

        self._stand_quiet()
        builds_before = self.db.execute(
            "SELECT count(*) FROM presentation_refreshes"
            " WHERE form = 'build'").fetchone()[0]
        self.db.commit()
        # The standing reader in its live form: the
        # serve poll's own read of the composed state,
        # its transaction held open across the
        # application — the share the desk's specimens
        # name. The read's locks stand on the prepared
        # state alone (a materialized view's read does
        # not expand to its sources), and the only act
        # that asks against them is the last panel's
        # re-statement, so the application travels its
        # whole list before it waits — the moment the
        # one-transaction form stood holding every
        # lock it had taken.
        blocker = psycopg.connect(self.dsn)
        domainread.read_state(blocker)
        apply_db = psycopg.connect(self.dsn)
        apply_pid = apply_db.execute(
            "SELECT pg_backend_pid()").fetchone()[0]
        apply_db.commit()
        errors: list[BaseException] = []

        def apply() -> None:
            try:
                domainread.apply_read_layer(apply_db)
            except BaseException as exc:
                errors.append(exc)

        thread = threading.Thread(target=apply, daemon=True)
        try:
            thread.start()
            # The application reaches the last panel's
            # re-statement and waits on the held read:
            # an ungranted exclusive request standing
            # against presentation_state.
            deadline = time.monotonic() + 30
            waiting = 0
            while time.monotonic() < deadline:
                waiting = self.db.execute(
                    "SELECT count(*) FROM pg_locks"
                    " WHERE pid = %s AND NOT granted"
                    " AND mode = 'AccessExclusiveLock'"
                    " AND relation = 'presentation_state'::regclass::oid",
                    (apply_pid,)).fetchone()[0]
                self.db.commit()
                if waiting:
                    break
                time.sleep(0.1)
            self.assertEqual(
                waiting, 1,
                "the application never waited on the held read — "
                "the specimen did not stand")
            # While it waits, it holds nothing: no granted
            # exclusive relation lock stands against its
            # backend. The one-transaction form held
            # every table and view it had already touched
            # at this moment — the crossing's other half.
            held = self.db.execute(
                "SELECT count(*) FROM pg_locks"
                " WHERE pid = %s AND granted"
                " AND locktype = 'relation'"
                " AND mode = 'AccessExclusiveLock'",
                (apply_pid,)).fetchone()[0]
            self.db.commit()
            self.assertEqual(held, 0)
            # And the refresh completes across the wait
            # for the panel the crossing names: the
            # workers panel, whose source view the
            # application replaced first — the
            # one-transaction form still held that view
            # exclusive at this moment, and the refresh
            # of its panel waited on the hold. The
            # statement is the refresh act's own for one
            # panel; the whole act queues at the held
            # panel itself by the lock queue's fairness,
            # in either form — ordering, not deadlock —
            # and stands proved whole below, after the
            # wait clears.
            refresh_db = psycopg.connect(self.dsn, autocommit=True)
            try:
                refresh_db.execute("SET lock_timeout = '20s'")
                refresh_db.execute(
                    "REFRESH MATERIALIZED VIEW CONCURRENTLY "
                    "presentation_workers")
            finally:
                refresh_db.close()
        finally:
            blocker.rollback()
            blocker.close()
            thread.join(timeout=120)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        apply_db.close()
        # The whole refresh act, after the wait clears:
        # it completes, and its record stands.
        refresh_db = psycopg.connect(self.dsn, autocommit=True)
        try:
            record = domainread.refresh_presentation(
                refresh_db, ["issues"])
        finally:
            refresh_db.close()
        self.assertIn(record["form"], ("concurrent", "plain"))
        builds_after = self.db.execute(
            "SELECT count(*) FROM presentation_refreshes"
            " WHERE form = 'build'").fetchone()[0]
        self.assertEqual(builds_after, builds_before + 1)


if __name__ == "__main__":
    unittest.main()
