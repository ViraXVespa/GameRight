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


class SignalingFit37Tests(SignalingFitFixture):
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

    def _row(self, id, name, kind, standing, desk_name,
             parent_id, last_movement, current_item=None):
        return {"id": id, "name": name, "kind": kind,
                "standing": standing, "desk_id": id,
                "desk_name": desk_name, "parent_id": parent_id,
                "level": 0 if parent_id is None else 1,
                "current_item": current_item, "door": None,
                "stale": False, "stale_since": None,
                "quiet_kind": None, "quiet_object": None,
                "last_movement": last_movement}

    def _staged(self):
        """A domain document standing three declared desks
        (GR #2808): GameRight with a seat in hand,
        DepthDriver with movement in the standing window
        and no seat standing, and Marketing with neither —
        its root's last movement three hours behind the
        document's head, past the layer's stale age."""
        import datetime
        doc = self._staged_document(PREPARED_DOCUMENT[
            "state"]["triggers"])
        now = time.time()

        def at(seconds_ago):
            return datetime.datetime.fromtimestamp(
                now - seconds_ago,
                datetime.timezone.utc).isoformat()

        doc["state"]["workers"] = [
            self._row(1, "GameRight", "desk", "open",
                      "GameRight", None, at(0)),
            self._row(2, "DepthDriver", "desk", "open",
                      "DepthDriver", None, at(600)),
            self._row(3, "Marketing", "desk", "open",
                      "Marketing", None, at(3 * 3600)),
            self._row(4, "gr-alpha-seat", "", "open",
                      "GameRight", 1, at(0),
                      current_item="GameRight#9001"),
            self._row(5, "dd-done-seat", "", "finished",
                      "DepthDriver", 2, at(600)),
        ]
        doc["state"]["issues"] = []
        doc["state"]["pull_requests"] = []
        return {"feed": live_shaped_feed(), "prepared": doc}

    def test_the_default_scene_draws_active_desks_only(self):
        # The amendment's default (GR #2808): a declared
        # desk with no worker in hand and no movement in
        # the standing window does not stand in the scene;
        # the desks with either term stand — DepthDriver
        # on its movement alone, its square standing with
        # no seat under it. The bar's figure still counts
        # the declared set whole: the figure states the
        # set, the drawing states the active part of it.
        page = self._open_document(self._staged())
        try:
            page.wait_for_function(
                "() => typeof feedMode !== 'undefined' &&"
                " feedMode === 'domain' &&"
                " typeof preparedRecord !== 'undefined' &&"
                " !!preparedRecord",
                timeout=15000)
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            facts = page.evaluate("""() => {
              const nodes = [...document.querySelectorAll(
                '#tree [data-node]')].map(g =>
                g.getAttribute('data-node'));
              const stat = [...document.querySelectorAll(
                '#monitorsrow .mstat')].find(s =>
                s.querySelector('.mname') &&
                s.querySelector('.mname').textContent
                  .trim().toLowerCase() === 'desks');
              return {
                nodes,
                desksFigure: stat ? parseInt(
                  stat.querySelector('.mcount').textContent,
                  10) : null,
              };
            }""")
            self.assertIn("desk:GameRight", facts["nodes"])
            self.assertIn("desk:DepthDriver", facts["nodes"])
            self.assertNotIn("desk:Marketing", facts["nodes"])
            self.assertEqual(facts["desksFigure"], 3)
        finally:
            page.close()

    def test_the_settings_switch_stands_the_full_set(self):
        # The reveal in the page's own form (GR #2808):
        # the settings surface's Inactive desks switch
        # stands the full declared set in the drawing —
        # the hidden desks hidden, not deleted, and
        # reachable on the Author's ask.
        page = self._open_document(self._staged())
        try:
            page.wait_for_function(
                "() => typeof feedMode !== 'undefined' &&"
                " feedMode === 'domain' &&"
                " typeof preparedRecord !== 'undefined' &&"
                " !!preparedRecord",
                timeout=15000)
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            page.click("#settingsbtn")
            page.click("#inactiveswitch")
            page.wait_for_selector(
                '#tree [data-node="desk:Marketing"]',
                timeout=15000)
            page.wait_for_timeout(700)
            nodes = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-node]')].map(g =>
              g.getAttribute('data-node'))""")
            self.assertIn("desk:Marketing", nodes)
            self.assertIn("desk:GameRight", nodes)
        finally:
            page.close()
