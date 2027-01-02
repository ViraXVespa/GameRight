"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoFlowTests(SignalingPageFixture):
    def test_the_work_panel_carries_the_flow(self):
        # The flow stands in the Work panel: the house's
        # movements, newest first, read from the
        # document's flow member at the asking.
        page = self._page()
        self.assertIn("<h3>The flow</h3>", page)
        self.assertIn("DOC.state.flow || []", page)
        self.assertIn("movements, newest first", page)

    def test_the_gist_stands_at_rest_and_the_detail_on_open(self):
        # The zoom rule's first surface: a movement's
        # gist at rest; its detail stands beneath, hidden
        # until the reader opens the line — the record's
        # own detail, or its absence stated.
        page = self._page()
        self.assertIn('class="gist" data-flow="', page)
        self.assertIn('class="detail" hidden data-flow-detail="', page)
        self.assertIn("the record carries no more for this movement", page)

    def test_current_work_travels_with_its_worker(self):
        # A worker's line stands with the worker — in the
        # scene under its mark, and in the Work panel's
        # current-work list — never collected into a
        # diary of its own (the retired form).
        page = self._page()
        self.assertIn("<h3>Current work</h3>", page)
        self.assertIn("w.current_item", page)
        self.assertNotIn("Latest, in plain words", page)

    def test_the_queues_stand_in_the_work_panel(self):
        # Running jobs as lines, the waiting counted with
        # its unit — the queues' account in the panel,
        # beside the lane the scene draws.
        page = self._page()
        self.assertIn("<h3>The queues</h3>", page)
        self.assertIn('q.state === "started"', page)
        self.assertIn(" jobs waiting", page)
        self.assertIn(" job waiting", page)
