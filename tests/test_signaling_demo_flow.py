"""The signaling page's flow section (GR #2798) and
the zoom rule's first surface (GR #2803): the Work
panel carries the chain's traffic bound from the
read layer's flow view, each row at its gist at
rest and its detail forward on the reader's open."""
from __future__ import annotations

import unittest

from signalingdemokit import SignalingPageFixture


class SignalingFlowTests(SignalingPageFixture,
                         unittest.TestCase):
    def test_the_work_panel_carries_the_flow(self):
        page = self._page()
        work = page.split("function renderWorkPrepared", 1)[1]
        work = work.split("\n}\n", 1)[0]
        # The flow section stands in the Work panel's
        # prepared render, bound from the state's own
        # flow member — the rows read as they stand.
        self.assertIn('"The flow"', work)
        self.assertIn("s.flow", work)
        self.assertIn("flowStageWords(f)", work)
        self.assertIn(
            '"The read layer does not carry the flow yet."',
            work)
        self.assertIn(
            '"No signal has moved in the window the "',
            work)

    def test_the_zoom_levels_stand_in_the_rows_form(self):
        page = self._page()
        # GR #2803 on this surface: the gist at rest,
        # the detail — the fuller stored text of the
        # same item — forward on the reader's open,
        # the open set kept across re-renders.
        self.assertIn("let flowOpen = new Set();", page)
        self.assertIn("function flowDetailText(f)", page)
        self.assertIn("detail.hidden = !flowOpen.has(key);",
                      page)
        self.assertIn(".flowdetail", page)


if __name__ == "__main__":
    unittest.main()
