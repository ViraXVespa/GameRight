from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest


class StandingConditionsPostgres_part2:
    def test_standing_condition_row_needs_no_object(self):
        self.db.execute(
            "INSERT INTO wake_entries (kind, subject)"
            " VALUES ('standing-condition', 'presentation')")
        self.db.commit()
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO wake_entries (kind, subject,"
                " issue_id, worker_id) VALUES"
                " ('standing-condition', 'x', %s, %s)",
                (self.issue, self.seat))
            self.db.commit()
        self.db.rollback()
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO wake_entries (kind, subject)"
                " VALUES ('no-such-kind', 'x')")
            self.db.commit()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
