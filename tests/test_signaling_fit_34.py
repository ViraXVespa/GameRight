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


class SignalingFit34Tests(SignalingFitFixture):
    def _open_document(self, holder):
        """Open the page against an endpoint answering the
        state route with the holder's domain document and
        the feed route with its journal (fit_33's opener,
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

    def test_the_bar_counts_the_declared_desk_set(self):
        # The live population's shape (GR #2669): beside
        # the prepared document's two desk rows and their
        # parented seats, seats standing as their own
        # roots — each naming itself as its own desk, in
        # the form the live document carries by the
        # hundred. The bar's Desks figure is the layer's
        # declared desk set: the standing rows of kind
        # desk, two here. The record's desk map keys every
        # root name for the drawing, and its size would
        # read five; the bar reads the declared set. The
        # Workers figure is the open set (GR #2680): the
        # placed standing rows under no open flag stop —
        # the staged document's worker 4 stands under
        # one, so eight placed standing rows read seven.
        # (The standing form counted every placed row and
        # read eight; the restatement is this card's,
        # stated in the open.)
        doc = self._staged_document(PREPARED_DOCUMENT[
            "state"]["triggers"])
        own_root = {"standing": "open", "parent_id": None,
                    "current_item": None, "door": None,
                    "stale": False, "stale_since": None,
                    "quiet_kind": None, "quiet_object": None,
                    "last_movement": None, "kind": ""}
        for ident, name in (
                (101, "gr-own-root-a"),
                (102, "dd-own-root-b"),
                (103, "9c8e7b6a-0000-4000-8000-000000000000")):
            doc["state"]["workers"].append(
                dict(own_root, id=ident, name=name,
                     desk_name=name))
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_document(holder)
        try:
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            facts = self._panel_facts(page)
            self.assertEqual(facts["counts"]["desks"], "2")
            self.assertEqual(facts["counts"]["workers"], "7")
        finally:
            page.close()
