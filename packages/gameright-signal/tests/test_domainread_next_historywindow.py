from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from datetime import datetime, timedelta, timezone  # noqa: E402
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part13:
    """GR #2420, slice 4 — the history window in the
    standing views: the views behind the issues and
    pull-request panels carry open rows whole and
    terminal rows only within a day of their
    terminal stamp; the store and the status
    packet's own views keep the epoch whole."""

    def _window_issue(self, number, state, closed_at, updated_at):
        return self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state,"
            " closed_at, updated_at) VALUES (%s, %s, %s, %s, %s, %s)"
            " RETURNING id",
            (self.repo, number, f"Window specimen {number}", state,
             closed_at, updated_at),
        ).fetchone()[0]

    def _window_pull_request(self, number, state, merged_at, updated_at):
        return self.db.execute(
            "INSERT INTO pull_requests (repository_id, number, title,"
            " state, head, merged_at, updated_at)"
            " VALUES (%s, %s, %s, %s, 'abc123', %s, %s) RETURNING id",
            (self.repo, number, f"Window specimen {number}", state,
             merged_at, updated_at),
        ).fetchone()[0]

    def _window_numbers(self, view):
        return {r[0] for r in self.db.execute(
            f"SELECT number FROM {view}").fetchall()}

    def test_open_rows_stand_whole_however_old_their_stamps(self):
        now = datetime.now(timezone.utc)
        old = now - timedelta(days=30)
        self._window_issue(9101, "open", None, old)
        self._window_pull_request(9102, "open", None, old)
        self.db.commit()
        self.assertIn(9101, self._window_numbers("standing_issues"))
        self.assertIn(
            9102, self._window_numbers("standing_pull_requests"))

    def test_closed_rows_stand_within_the_tail_and_fall_outside_it(self):
        now = datetime.now(timezone.utc)
        self._window_issue(9111, "closed", now - timedelta(hours=1),
                    now - timedelta(hours=1))
        self._window_issue(9112, "closed", now - timedelta(hours=25),
                    now - timedelta(hours=25))
        self._window_pull_request(9113, "merged", now - timedelta(hours=1),
                           now - timedelta(hours=1))
        self._window_pull_request(9114, "merged", now - timedelta(hours=25),
                           now - timedelta(hours=25))
        self.db.commit()
        issues = self._window_numbers("standing_issues")
        self.assertIn(9111, issues)
        self.assertNotIn(9112, issues)
        pulls = self._window_numbers("standing_pull_requests")
        self.assertIn(9113, pulls)
        self.assertNotIn(9114, pulls)
        # The store keeps the epoch whole: the rows the
        # window bounds out of the read stand in their
        # tables untouched.
        stored = {r[0] for r in self.db.execute(
            "SELECT number FROM issues").fetchall()}
        self.assertIn(9112, stored)
        stored = {r[0] for r in self.db.execute(
            "SELECT number FROM pull_requests").fetchall()}
        self.assertIn(9114, stored)

    def test_the_rows_own_update_stands_behind_an_absent_terminal_stamp(self):
        now = datetime.now(timezone.utc)
        # A close the record stamped only in
        # updated_at: the fallback stamp places it.
        self._window_issue(9121, "closed", None, now - timedelta(hours=1))
        self._window_issue(9122, "closed", None, now - timedelta(hours=25))
        # A closed-unmerged pull request carries no
        # merged_at; its own update is its stamp.
        self._window_pull_request(9123, "closed", None, now - timedelta(hours=1))
        self._window_pull_request(9124, "closed", None, now - timedelta(hours=25))
        self.db.commit()
        issues = self._window_numbers("standing_issues")
        self.assertIn(9121, issues)
        self.assertNotIn(9122, issues)
        pulls = self._window_numbers("standing_pull_requests")
        self.assertIn(9123, pulls)
        self.assertNotIn(9124, pulls)

    def test_the_terminal_stamp_governs_where_it_stands(self):
        now = datetime.now(timezone.utc)
        # A later update does not pull a terminal row
        # back into the window: where the terminal
        # stamp stands, it is the row's place in the
        # tail.
        self._window_issue(9131, "closed", now - timedelta(hours=25),
                    now - timedelta(hours=1))
        self._window_pull_request(9132, "merged", now - timedelta(hours=25),
                           now - timedelta(hours=1))
        self.db.commit()
        self.assertNotIn(
            9131, self._window_numbers("standing_issues"))
        self.assertNotIn(
            9132, self._window_numbers("standing_pull_requests"))

    def test_a_terminal_row_carrying_no_stamp_stands(self):
        self._window_issue(9141, "closed", None, None)
        self._window_pull_request(9142, "merged", None, None)
        self.db.commit()
        self.assertIn(9141, self._window_numbers("standing_issues"))
        self.assertIn(
            9142, self._window_numbers("standing_pull_requests"))

    def test_the_status_views_keep_the_epoch_whole(self):
        now = datetime.now(timezone.utc)
        self._window_issue(9151, "closed", now - timedelta(days=30),
                    now - timedelta(days=30))
        self._window_pull_request(9152, "merged", now - timedelta(days=30),
                           now - timedelta(days=30))
        self.db.commit()
        self.assertIn(
            9151, self._window_numbers("standing_status_issues"))
        self.assertIn(
            9152, self._window_numbers("standing_status_pull_requests"))
        self.assertNotIn(
            9151, self._window_numbers("standing_issues"))
        self.assertNotIn(
            9152, self._window_numbers("standing_pull_requests"))

    def test_the_window_indexes_stand_in_the_schema(self):
        names = {r[0] for r in self.db.execute(
            "SELECT indexname FROM pg_indexes"
            " WHERE schemaname = 'public'").fetchall()}
        self.assertIn("issues_state_closed_at", names)
        self.assertIn("pull_requests_state_merged_at", names)

    def test_the_panel_and_the_page_read_carry_the_window(self):
        now = datetime.now(timezone.utc)
        self._window_issue(9161, "closed", now - timedelta(hours=1),
                    now - timedelta(hours=1))
        self._window_issue(9162, "closed", now - timedelta(hours=25),
                    now - timedelta(hours=25))
        self._window_pull_request(9163, "merged", now - timedelta(hours=25),
                           now - timedelta(hours=25))
        self.db.commit()
        # The panel carries the window whole, read
        # live: the in-tail closed issue stands in
        # it, the out-of-tail rows stand in neither
        # read.
        panel = domainread.read_panel(self.db, "issues")
        numbers = {i["number"] for i in panel}
        self.assertIn(1767, numbers)
        self.assertIn(9161, numbers)
        self.assertNotIn(9162, numbers)
        pulls = domainread.read_panel(self.db, "pull_requests")
        pull_numbers = {p["number"] for p in pulls}
        self.assertIn(1771, pull_numbers)
        self.assertNotIn(9163, pull_numbers)
        # The page's Board member is the open set:
        # the in-tail closed issue stands in the
        # panel and explicitly not in the Board
        # member.
        drawn = domainread.read_page_state(self.db)
        board = {i["number"] for i in drawn["state"]["issues"]}
        self.assertIn(1767, board)
        self.assertNotIn(9161, board)
        self.assertNotIn(9162, board)
        board_pulls = {
            p["number"] for p in drawn["state"]["pull_requests"]}
        self.assertIn(1771, board_pulls)
        self.assertNotIn(9163, board_pulls)
