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


class SignalingFit33Tests(SignalingFitFixture):
    def _open_document(self, holder):
        """Open the page against an endpoint answering the
        state route with the holder's domain document and
        the feed route with its journal (the staged form of
        kit D's openers, waiting on the scene itself)."""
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

    def test_unplaceable_rows_do_not_stop_the_population(self):
        # The live document's own shape (GR #2656): beside
        # its placed workers it carries standing worker
        # rows that name no desk and carry no id. The scene
        # places what the record places — the placed
        # workers stand as nodes, the feed line states the
        # live read — and the unplaced rows stand nowhere
        # in the scene, under no invented desk.
        doc = self._staged_document(PREPARED_DOCUMENT[
            "state"]["triggers"])
        doc["state"]["workers"] = doc["state"]["workers"] + [
            {"id": None, "name": "a-row-without-a-desk",
             "desk_name": None, "standing": "open",
             "parent_id": None, "current_item": None,
             "door": None, "stale": False, "stale_since": None,
             "quiet_kind": None, "quiet_object": None,
             "last_movement": None},
            {"id": None,
             "name": "9c8e7b6a-0000-4000-8000-000000000000",
             "desk_name": None, "standing": "open",
             "parent_id": None, "current_item": None,
             "door": None, "stale": False, "stale_since": None,
             "quiet_kind": None, "quiet_object": None,
             "last_movement": None},
        ]
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_document(holder)
        try:
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            facts = page.evaluate("""() => {
              const nodes = [...document.querySelectorAll(
                '#tree [data-node]')].map(g =>
                g.getAttribute('data-node'));
              return {
                nodes,
                feedline: document.getElementById('feedline')
                  .textContent,
                stray: nodes.filter(n =>
                  n.includes('a-row-without-a-desk') ||
                  n.includes('9c8e7b6a')),
              };
            }""")
            # The domain record's node ids are its own
            # keys: the placed workers stand by theirs.
            self.assertIn("worker:w3", facts["nodes"])
            self.assertIn("worker:w5", facts["nodes"])
            self.assertEqual(facts["stray"], [])
            self.assertEqual(len(facts["nodes"]), 8)
            self.assertTrue(
                facts["feedline"].startswith("Live"),
                facts["feedline"])
        finally:
            page.close()

    def test_a_failed_apply_states_itself_on_the_face(self):
        # The failure form (GR #2656): a document that
        # passes the shape gate but whose apply fails — a
        # triggers member carrying a null row, which is not
        # a row the layer states — stands the boot's stated
        # end on the face: the shape failure's line and the
        # not-connected banner, never the opening loading
        # line standing forever.
        doc = self._staged_document([None])
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_document(holder)
        try:
            page.wait_for_function(
                """() => document.getElementById('feedline')
                  .textContent.includes('does not read')""",
                timeout=15000)
            facts = page.evaluate("""() => ({
              feedline: document.getElementById('feedline')
                .textContent,
              staleHidden: document.getElementById('stale')
                .hidden,
              stale: document.getElementById('stale')
                .textContent,
            })""")
            self.assertEqual(
                facts["feedline"],
                "The serve answered in a shape this page does "
                "not read — nothing here is current.")
            self.assertFalse(facts["staleHidden"])
            self.assertIn("Not connected", facts["stale"])
        finally:
            page.close()
