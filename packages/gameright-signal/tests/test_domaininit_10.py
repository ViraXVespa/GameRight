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
        # The specimen's ground: one standing view's
        # definition moved by hand, and the standing
        # record made stale, so the application travels
        # its diff at all — with the record naming this
        # build's fingerprint and the census standing,
        # the applier stands down at once, having taken
        # no lock. (Until Step 6e (GR #2993) the specimen
        # stood against the composed state's last panel
        # and the refresh record's build count; both
        # retired with the composition, and the lock form
        # they priced — no lock held across statements —
        # stands proved here against a binding view.)
        self.db.execute(
            "CREATE OR REPLACE VIEW standing_conditions_window AS"
            " SELECT *, NULL::text AS specimen_extra"
            " FROM standing_conditions")
        self.db.execute(
            "UPDATE read_layer_standings"
            " SET statements_hash = 'specimen-stale' WHERE id = 1")
        self.db.commit()
        # The standing reader in its live form: a read of
        # the moved view, its transaction held open
        # across the application — the share the desk's
        # specimens name. The application's re-statement
        # of that view asks exclusive against the held
        # share, and waits; every act before it has
        # already committed, so at the wait the
        # application holds nothing — the moment the
        # one-transaction form stood holding every lock
        # it had taken.
        blocker = psycopg.connect(self.dsn)
        blocker.execute(
            "SELECT * FROM standing_conditions_window LIMIT 0")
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
            deadline = time.monotonic() + 30
            waiting = 0
            while time.monotonic() < deadline:
                waiting = self.db.execute(
                    "SELECT count(*) FROM pg_locks"
                    " WHERE pid = %s AND NOT granted"
                    " AND mode = 'AccessExclusiveLock'"
                    " AND relation ="
                    " 'standing_conditions_window'::regclass::oid",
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
            # backend.
            held = self.db.execute(
                "SELECT count(*) FROM pg_locks"
                " WHERE pid = %s AND granted"
                " AND locktype = 'relation'"
                " AND mode = 'AccessExclusiveLock'",
                (apply_pid,)).fetchone()[0]
            self.db.commit()
            self.assertEqual(held, 0)
            # And a fresh read completes across the wait:
            # the workers view the application re-stated
            # before the moved one stands readable while
            # its successor waits — the one-transaction
            # form still held it exclusive at this moment.
            fresh = psycopg.connect(self.dsn)
            try:
                fresh.execute(
                    "SELECT count(*) FROM standing_current_workers"
                ).fetchone()
                fresh.rollback()
            finally:
                fresh.close()
        finally:
            blocker.rollback()
            blocker.close()
            thread.join(timeout=120)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        apply_db.close()
        # The application, after the wait clears: it
        # completes, the moved view stands in the layer's
        # own form again (the specimen's extra column
        # gone), and the page read answers over it.
        columns = self.db.execute(
            "SELECT column_name FROM information_schema.columns"
            " WHERE table_name = 'standing_conditions_window'"
        ).fetchall()
        self.db.commit()
        self.assertNotIn(("specimen_extra",), columns)
        state = domainread.read_page_state(self.db)
        self.assertIn("conditions", state["state"])


if __name__ == "__main__":
    unittest.main()
