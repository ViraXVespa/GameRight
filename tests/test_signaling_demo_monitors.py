"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoMonitorsTests(SignalingPageFixture):
    def test_the_three_monitors_stand_in_the_agents_panel(self):
        # Users, Desks, Workers — each with its counter
        # and its trace, the traces drawn from the
        # answer's own series member (the layer's
        # samples, GR #1818), never recomputed here.
        page = self._page()
        self.assertIn('monitor("users", "Users", "#e879a6")', page)
        self.assertIn('monitor("desks", "Desks", "#57c98a")', page)
        self.assertIn('monitor("workers", "Workers", "#7cc4ff")', page)
        self.assertIn("DOC.series", page)
        self.assertIn("function spark(canvas, pts, key, color)", page)

    def test_the_agents_widget_stands_in_the_dock(self):
        # The monitors' widget is itself the control —
        # no Monitors button stands anywhere.
        page = self._page()
        self.assertIn('{ id: "agents", name: "Agents" }', page)
        self.assertNotIn("Monitors</button>", page)
        self.assertIn('data-spark="workers"', page)

    def test_the_class_account_stands_in_the_workers_monitor(self):
        # The working class and the stopped class, from
        # the extents the layer states — a stopped worker
        # is a flag stop, named in Triggers.
        page = self._page()
        self.assertIn("ext.workers - ext.stopped", page)
        self.assertIn("the class account the record carries", page)
        self.assertIn("a stopped worker is a flag stop, named in Triggers",
                      page)

    def test_users_read_presence_and_enrolments(self):
        # The Users monitor's detail: who stands present,
        # and every surface's enrolment standing — read
        # from the members, in their rows' own fields.
        page = self._page()
        self.assertIn("No user presence stands in the record.", page)
        self.assertIn("<th>Surface</th><th>Standing</th>", page)
        self.assertIn("e.standing", page)

    def test_the_floor_counts_carry_their_units(self):
        # The cold-visitor cure (GR #3030): every count
        # on the floor carries its unit in words — desks
        # standing, workers standing, open issues, jobs
        # running and queued.
        page = self._page()
        for unit in ("desk standing", "desks standing",
                     "worker standing", "workers standing",
                     "worker stopped", "workers stopped",
                     "open issue", "open issues",
                     "open pull request", "open pull requests",
                     "job running", "jobs running",
                     "job queued", "jobs queued"):
            self.assertIn(unit, page)

    def test_the_clock_and_the_records_moment_stand_on_the_floor(self):
        # Live reads as live on the first screen: a
        # ticking Chicago clock, the record's own moment
        # stated, and the stale badge at the standing
        # bar — a generation older than a minute.
        page = self._page()
        self.assertIn('id="clock"', page)
        self.assertIn('"America/Chicago"', page)
        self.assertIn("the record as of ", page)
        self.assertIn("Date.now() - genMs > 60000", page)
        self.assertIn("the record's newest movement", page)
