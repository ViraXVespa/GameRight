"""The signaling fit suite: the panels, rendered (its
notes stand in tests/signalingfitnotes_a.py)."""
from signalingfitkit import SignalingFitFixture
import signalingfitdocs as docs


class SignalingFitPanelTests(SignalingFitFixture):
    def test_the_agents_panel_reads_the_monitors(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "agents")
            text = page.inner_text(".panel")
            self.assertIn("Users — 1", text)
            self.assertIn("Desks — 3", text)
            self.assertIn("Workers — 3", text)
            # Every desk stands in the account, the quiet
            # one stated as quiet.
            self.assertIn("WhatDwellsBelow", text)
            self.assertIn("quiet", text)
            # The class account: working and stopped.
            self.assertIn("2 working", text)
            self.assertIn("1 stopped", text)
            self.assertIn("gr-100-page", text)
        finally:
            page.close()

    def test_the_work_panel_reads_work_queues_and_flow(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "work")
            text = page.inner_text(".panel")
            self.assertIn("ViraXVespa holds the floor", text)
            self.assertIn("gr-100-page — GameRight#100", text)
            self.assertIn("GPU queue — running", text)
            self.assertIn("1 job waiting", text)
            self.assertIn("gr-100-page started GameRight#100", text)
            # The detail stands hidden until the line opens.
            self.assertTrue(page.is_hidden(
                '[data-flow-detail="0"]'))
            page.click('[data-flow="0"]')
            page.wait_for_timeout(200)
            self.assertTrue(page.is_visible(
                '[data-flow-detail="0"]'))
            self.assertIn("the claim and the started emission stand",
                          page.inner_text('[data-flow-detail="0"]'))
        finally:
            page.close()

    def test_the_board_views_read_their_sets(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "board")
            text = page.inner_text(".panel")
            self.assertIn("The page, rebuilt", text)
            self.assertIn("The page PR", text)
            self.assertIn("gr-100-page", text)
            page.click('[data-view="waiting"]')
            page.wait_for_timeout(300)
            text = page.inner_text(".panel")
            self.assertIn("A waiting piece", text)
            self.assertNotIn("The page, rebuilt", text)
            page.click('[data-view="closed"]')
            page.wait_for_timeout(300)
            text = page.inner_text(".panel")
            self.assertIn("The finished piece", text)
            page.click('[data-view="latest"]')
            page.wait_for_timeout(300)
            text = page.inner_text(".panel")
            self.assertIn("gr-100-page started GameRight#100", text)
        finally:
            page.close()

    def test_the_open_panel_never_widens_the_page(self):
        # A panel standing open holds the page's width:
        # its tables and filters fit the phone's frame,
        # nothing standing outside it (the first
        # published captures' overflow, cured at
        # GR #3214's landing read).
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            for name in ("agents", "work", "board", "triggers"):
                self._open_panel(page, name)
                facts = page.evaluate("""() => ({
                  docW: document.documentElement.scrollWidth,
                  winW: window.innerWidth })""")
                self.assertLessEqual(facts["docW"],
                                     facts["winW"] + 1.5, name)
                page.click("#panelclose")
                page.wait_for_timeout(200)
        finally:
            page.close()

    def test_the_board_filters_and_sorts(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "board")
            page.select_option("#bfilter-repo", "DepthDriver")
            page.wait_for_timeout(300)
            text = page.inner_text(".panel")
            self.assertIn("The art pass", text)
            self.assertNotIn("The page, rebuilt", text)
            page.select_option("#bfilter-repo", "")
            page.wait_for_timeout(300)
            first = page.evaluate("""() => {
              const rows = document.querySelectorAll(
                '.panel table.grid tr');
              return rows[1].cells[0].textContent;
            }""")
            page.click('[data-sort="ref"]')
            page.wait_for_timeout(300)
            page.click('[data-sort="ref"]')
            page.wait_for_timeout(300)
            last = page.evaluate("""() => {
              const rows = document.querySelectorAll(
                '.panel table.grid tr');
              return rows[1].cells[0].textContent;
            }""")
            self.assertNotEqual(first, last)
        finally:
            page.close()

    def test_the_triggers_panel_reads_the_record(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "triggers")
            text = page.inner_text(".panel")
            self.assertIn("webhook", text)
            self.assertIn("2 fires", text)
            self.assertIn("dd-50-art — stopped", text)
            self.assertIn("domain: a claim stood", text)
            self.assertIn("wake-route-blocker", text)
        finally:
            page.close()

    def test_a_node_tap_opens_its_flyout(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            page.click('[data-node="worker:gr-100-page"]')
            page.wait_for_selector("#nodepanel:not([hidden])",
                                   timeout=5000)
            text = page.inner_text("#nodepanel")
            self.assertIn("gr-100-page", text)
            self.assertIn("GameRight#100", text)
            self.assertIn("working", text)
            page.click('[data-node="worker:dd-50-art"]')
            page.wait_for_timeout(300)
            text = page.inner_text("#nodepanel")
            self.assertIn("blocked", text)
        finally:
            page.close()
