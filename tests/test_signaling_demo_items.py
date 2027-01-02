"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoBoardTests(SignalingPageFixture):
    def test_the_board_carries_its_four_views(self):
        # Open issues, Recently closed, Waiting, Latest —
        # the four views of design/signal-board-views.md,
        # in their order, as the panel's own tabs.
        page = self._page()
        self.assertIn('[["open", "Open issues"], ["closed", "Recently closed"],',
                      page)
        self.assertIn('["waiting", "Waiting"], ["latest", "Latest"]', page)

    def test_recently_closed_is_the_last_hours_finished_work(self):
        # Terminal items whose last work movement stands
        # within the hour, from the completed-work
        # window, at the view's cap of eight with the
        # bound stated on the face.
        page = self._page()
        self.assertIn("genMs - new Date(r.finished_at).getTime() <= 3600e3",
                      page)
        self.assertIn(".slice(0, 8)", page)
        self.assertIn("Work finished in the last hour, cap eight", page)

    def test_waiting_is_open_work_no_worker_holds(self):
        # Open issues no worker holds, at the view's cap
        # of twelve with the bound stated — and the
        # derivation's own limit stated beside it: the
        # rows carry no per-issue movement moment, so
        # the order is the record's own.
        page = self._page()
        self.assertIn("i.state === \"open\" && !i.is_claimed", page)
        self.assertIn("all.slice(0, 12)", page)
        self.assertIn("The rows carry no ", page)
        self.assertIn("per-issue movement moment, so the order is the ", page)

    def test_latest_is_the_flows_newest_movements(self):
        page = self._page()
        self.assertIn('f.stream === "movement"', page)
        self.assertIn(".slice(0, 10)", page)
        self.assertIn("The newest movements on the flow, cap ten.", page)

    def test_the_filters_derive_from_the_rows(self):
        # Repo and milestone filtering, the options
        # derived from the rows standing — never a
        # hardcoded list the record could outgrow.
        page = self._page()
        self.assertIn('id="bfilter-repo"', page)
        self.assertIn('id="bfilter-mile"', page)
        self.assertIn("new Set((s.issues || [])", page)
        self.assertIn("rows.filter((r) => r.repo === boardRepo)", page)
        self.assertIn("rows.filter((r) => r.milestone === boardMilestone)",
                      page)

    def test_the_headers_sort(self):
        # Sortable headers on the Board's tables: a
        # header names its key, a second act on the same
        # header reverses the order.
        page = self._page()
        self.assertIn('class="sortable" data-sort="', page)
        self.assertIn("if (boardSort.key === k) boardSort.dir = -boardSort.dir;",
                      page)

    def test_completed_stands_in_the_bottom_panel(self):
        # Finished work in the bottom panel's Completed
        # area: the worker, its desk, its work, its
        # moment — and the word done, which is the
        # glance's third state standing in its place.
        page = self._page()
        self.assertIn('<section id="bottompanel" hidden>', page)
        self.assertIn("<h2>Completed</h2>", page)
        self.assertIn('class="g-done">done</span> by ', page)
        self.assertIn("more finished in the record's window", page)

    def test_the_figures_state_their_window(self):
        # The movement figures: the last hour, the day
        # where the hour stands empty, the window stated
        # on the face either way — never silently chosen.
        page = self._page()
        self.assertIn("workers finished in ", page)
        self.assertIn("the last hour stands empty", page)
        self.assertIn("the record carries no figures", page)
