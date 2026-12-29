from signalingfitkit import *  # noqa: F401,F403
from signalingfitkit import SignalingFitFixture
from signalingfitfeeds_a import *  # noqa: F401,F403
from signalingfitfeeds_b import *  # noqa: F401,F403
from signalingfitfeeds_c import *  # noqa: F401,F403
from signalingfitfeeds_d import *  # noqa: F401,F403
from signalingfitfeeds_e import *  # noqa: F401,F403
from signalingfitfeeds_f import *  # noqa: F401,F403
from signalingfitfeeds_g import *  # noqa: F401,F403
from signalingfitfeeds_h import *  # noqa: F401,F403
from signalingfitfeeds_i import *  # noqa: F401,F403


class SignalingFit36Tests(SignalingFitFixture):
    def _open_document(self, holder):
        """Open the page against an endpoint answering the
        state route with the holder's domain document and
        the feed route with its journal (fit_35's opener,
        in its standing form)."""
        page = self._browser.new_page(
            viewport={"width": 720, "height": 1600})
        page.route("**/*", lambda r: r.abort())

        def state_route(route):
            route.fulfill(status=200,
                          content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["prepared"]))

        def feed_route(route):
            route.fulfill(status=200,
                          content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/state**", state_route)
        page.route("**/feed**", feed_route)
        page.route("https://api.github.com/**", lambda r: r.fulfill(
            status=200, content_type="application/json", body="{}"))
        page.set_content(self._html)
        return page

    def test_the_work_panel_draws_the_view_and_states_its_extent(self):
        # GR #2680: the serve composes the page's document
        # as a view — the standing rows that stand stale or
        # unplaceable no longer travel it, and the standing
        # extent travels as a figure in the view's extents
        # member. Staged here in that shape: the layer's
        # standing set is six (a desk, its live seat, a
        # live own-root seat, a stale seat, a stale root,
        # and a row the record cannot place); the view
        # carries the three placeable non-stale rows and
        # the extent six. The panel draws the carried set
        # — three lines under their desks, the stale and
        # unplaceable names nowhere — and states the
        # extent in its metric, in the counts' form: a
        # stated figure, not drawn rows. Against the
        # standing composition the stale seat and the
        # unplaceable row stood in the list as drawn
        # lines and the metric counted the rows it drew.
        doc = self._staged_document(
            PREPARED_DOCUMENT["state"]["triggers"])
        seat = {"standing": "open", "parent_id": None,
                "current_item": None, "stale": False,
                "stale_since": None, "quiet_kind": None,
                "quiet_object": None, "last_movement": None,
                "kind": ""}
        doc["state"]["workers"] = [
            dict(seat, id=1, name="GameRight",
                 desk_name="GameRight", kind="desk"),
            dict(seat, id=2, name="gr-live-seat",
                 desk_name="GameRight", parent_id=1),
            dict(seat, id=5, name="gr-live-root",
                 desk_name="gr-live-root"),
        ]
        doc["state"]["extents"] = {"workers": 6}
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_document(holder)
        try:
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.click(
                '#monitorwidgets .mwidget[data-panel="work"]')
            page.wait_for_function(
                """() => {
                  const slot = document.getElementById('tilesslot');
                  return slot && slot.textContent
                    .includes('workers standing');
                }""", timeout=30000)
            facts = page.evaluate("""() => {
              const slot = document.getElementById('tilesslot');
              return {
                text: slot.textContent,
                desks: [...slot.querySelectorAll('.pdesk')]
                  .map(d => d.textContent),
                lines: [...slot.querySelectorAll('.pwork li')]
                  .map(li => li.textContent)
              };
            }""")
            self.assertIn("6 workers standing", facts["text"])
            self.assertNotIn("3 workers standing", facts["text"])
            self.assertEqual(facts["desks"],
                             ["GameRight", "gr-live-root"])
            self.assertEqual(len(facts["lines"]), 3)
            joined = " ".join(facts["lines"])
            self.assertIn("gr-live-seat", joined)
            self.assertIn("gr-live-root", joined)
            self.assertNotIn("gr-stale-seat", facts["text"])
            self.assertNotIn("a-row-without-a-desk",
                              facts["text"])
        finally:
            page.close()
