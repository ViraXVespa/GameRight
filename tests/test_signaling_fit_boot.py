"""The signaling fit suite: the boot and direction
carrying, rendered (its notes stand in
tests/signalingfitnotes_a.py)."""
import time

from signalingfitkit import SignalingFitFixture
import signalingfitdocs as docs


class SignalingFitBootTests(SignalingFitFixture):
    def _open_raw(self, holder, state_status=200):
        """Open the page with the state route answering
        as the test states — a refusal, a misshape — and
        no scene wait: the boot's face is the subject."""
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            if state_status == "abort":
                route.abort()
            else:
                import json
                route.fulfill(
                    status=state_status,
                    content_type="application/json",
                    body=json.dumps(holder["document"]))

        page.route("**/state", state_route)
        page.route("**/auth/session", lambda r: r.fulfill(
            status=401, content_type="application/json",
            body='{"error": "no session stands"}'))
        page.set_content(self._html)
        page.wait_for_timeout(1200)
        return page

    def test_an_unreachable_record_states_itself(self):
        page = self._open_raw({}, state_status="abort")
        try:
            text = page.inner_text("#boot")
            self.assertIn(
                "This page could not reach the house's record.",
                text)
            self.assertIn("Nothing here is current", text)
            self.assertTrue(page.is_hidden("#stage"))
        finally:
            page.close()

    def test_a_misshapen_answer_states_itself(self):
        doc = docs.house_document()
        doc["presentation"] = {"generation": 1}  # the retired shape
        page = self._open_raw({"document": doc})
        try:
            text = page.inner_text("#boot")
            self.assertIn("in a shape this page does not read", text)
            self.assertTrue(page.is_hidden("#stage"))
        finally:
            page.close()

    def test_an_empty_record_stands_and_states_itself(self):
        holder = {"document": docs.empty_document()}
        page = self._open(holder)
        try:
            kinds = page.evaluate("""() => [...document.querySelectorAll(
              '#tree [data-node]')].map(n => n.dataset.kind)""")
            self.assertEqual(kinds, ["author"])
            counts = page.inner_text("#counts")
            self.assertIn("0 desks standing", counts)
            self.assertIn("0 workers standing", counts)
            figures = page.inner_text("#figures")
            self.assertIn("the record carries no figures", figures)
        finally:
            page.close()

    def test_an_aged_generation_wears_the_stale_badge(self):
        old = time.time() - 7200
        holder = {"document": docs.house_document(now=old)}
        page = self._open(holder)
        try:
            self.assertTrue(page.is_visible("#stalebadge"))
            self.assertIn("newest movement is",
                          page.inner_text("#stalebadge"))
        finally:
            page.close()

    def test_a_quiet_house_reads_quiet(self):
        holder = {"document": docs.quiet_document()}
        page = self._open(holder)
        try:
            kinds = page.evaluate("""() => [...document.querySelectorAll(
              '#tree [data-node]')].map(n => n.dataset.node)""")
            self.assertEqual(kinds,
                             ["author:Vira", "surface:muse"])
            counts = page.inner_text("#counts")
            self.assertIn("0 workers standing", counts)
            self.assertIn("2 desks standing", counts)
        finally:
            page.close()


class SignalingFitDirectionTests(SignalingFitFixture):
    def test_the_strip_stands_where_the_member_stands(self):
        holder = {"document": docs.direction_document()}
        page = self._open(holder)
        try:
            self.assertTrue(page.is_visible("#direction"))
            self.assertIn("watching the page stand up",
                          page.inner_text("#direction"))
            self.assertTrue(page.is_visible("#livetag"))
        finally:
            page.close()

    def test_no_member_no_strip(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self.assertTrue(page.is_hidden("#direction"))
            self.assertTrue(page.is_hidden("#livetag"))
        finally:
            page.close()

    def test_a_livestream_parameter_enables_nothing(self):
        holder = {"document": docs.house_document()}
        page = self._open(
            holder, url="http://signaling.test/signaling/"
                        "?livestream=1")
        try:
            self.assertTrue(page.is_hidden("#direction"))
            text = page.inner_text("body")
            self.assertNotIn("livestream=1", text)
            controls = page.evaluate("""() => [...document
              .querySelectorAll('button, input, select')]
              .filter(e => /livestream/i.test(
                e.textContent || '')).length""")
            self.assertEqual(controls, 0)
        finally:
            page.close()
