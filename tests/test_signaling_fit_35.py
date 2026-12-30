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


class SignalingFit35Tests(SignalingFitFixture):
    def _open_document(self, holder):
        """Open the page against an endpoint answering the
        state route with the holder's domain document and
        the feed route with its journal (fit_34's opener,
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

    def test_the_bar_reads_the_open_set_and_the_open_issues(self):
        # GR #2680, staged in the live population's shape:
        # beside the prepared document's standing rows
        # (five placed, one of them — worker 4 — under an
        # open flag stop) stand a stale seat under a desk,
        # a stale seat standing as its own root, a live
        # seat standing as its own root, and a standing
        # row the record cannot place. Nine rows stand
        # open; eight are placed; the open set is five.
        # The bar's figures read the members they name in
        # both of the bar's binds: Work the open set,
        # Board the document's open issues (seven here:
        # the document's six and one more, claimed by the
        # live own-root seat), Triggers the standing
        # trigger rows. The standing code read Work as
        # the placed count or as every standing row, and
        # Board as the fold's open views — zero — until
        # the prepared poll landed. The scene's present
        # is the standing set at work: the stale seats
        # stand nowhere in it, while the live own-root
        # seat stands in the root's band (GR #2680: the
        # scene's desk tier is the declared set, and a
        # placed worker naming no declared desk stands
        # at the root, under no desk node of its own).
        triggers = PREPARED_DOCUMENT["state"]["triggers"] + [
            {"config": {}, "failed_fires": 0, "id": 2,
             "last_fire_at": "2026-12-22T12:17:27.783311+00:00",
             "last_success_at": "2026-12-22T12:17:27.783311+00:00",
             "name": "queue-poller"},
            {"config": {}, "failed_fires": 0, "id": 3,
             "last_fire_at": None, "last_success_at": None,
             "name": "boot-recovery"},
        ]
        doc = self._staged_document(triggers)
        seat = {"standing": "open", "parent_id": 1,
                "current_item": None, "door": None,
                "stale_since": None, "quiet_kind": None,
                "quiet_object": None, "last_movement": None,
                "kind": ""}
        doc["state"]["workers"] = doc["state"]["workers"] + [
            dict(seat, id=7, name="gr-stale-seat",
                 desk_name="GameRight", stale=True,
                 stale_since="2026-12-22T12:17:27+00:00"),
            dict(seat, id=8, name="dd-stale-root",
                 desk_name="dd-stale-root", parent_id=None,
                 stale=True,
                 stale_since="2026-12-22T12:17:27+00:00"),
            dict(seat, id=9, name="gr-live-root",
                 desk_name="gr-live-root", parent_id=None,
                 stale=False, current_item="GameRight#9007"),
            dict(seat, id=None, name="a-row-without-a-desk",
                 desk_name=None, parent_id=None, stale=False),
        ]
        issue = {"blocked_by": None, "can_claim": True,
                 "claimed_at": None, "claimed_by": None,
                 "claimed_by_name": None, "id": 9010,
                 "is_claimed": False, "labels": [],
                 "milestone": None, "repo_name": "GameRight",
                 "repo_owner": "ViraXVespa", "repository_id": 1,
                 "title": "a staged issue"}
        doc["state"]["issues"] = doc["state"]["issues"] + [
            dict(issue, number=9007, state="open",
                 is_claimed=True, claimed_by=9,
                 claimed_at="2026-12-22T12:17:27+00:00"),
            dict(issue, number=9008, state="closed"),
            dict(issue, number=9009, state="closed"),
        ]
        holder = {"feed": live_shaped_feed(), "prepared": doc}
        page = self._open_document(holder)
        try:
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_function(
                """() => {
                  const w = document.querySelector(
                    '#monitorwidgets .mwidget[data-identity="work"]');
                  return w && w.querySelector('.mwcount')
                    .textContent === '5';
                }""", timeout=15000)
            facts = page.evaluate("""() => {
              const widgets = {};
              for (const b of document.querySelectorAll(
                  '#monitorwidgets .mwidget')) {
                widgets[b.dataset.identity] =
                  b.querySelector('.mwcount').textContent;
              }
              const nodes = [...document.querySelectorAll(
                '#tree [data-node]')].map(g =>
                g.getAttribute('data-node'));
              return { widgets, nodes };
            }""")
            self.assertEqual(facts["widgets"]["work"], "5")
            self.assertEqual(facts["widgets"]["board"], "7")
            self.assertEqual(facts["widgets"]["triggers"], "3")
            panel = self._panel_facts(page)
            self.assertEqual(panel["counts"]["desks"], "2")
            self.assertEqual(panel["counts"]["workers"], "5")
            self.assertIn("worker:w9", facts["nodes"])
            self.assertIn("worker:w4", facts["nodes"])
            self.assertNotIn("worker:w7", facts["nodes"])
            self.assertNotIn("worker:w8", facts["nodes"])
            self.assertNotIn("desk:gr-live-root", facts["nodes"])
            # The root-standing seat stands in the band
            # (GR #2767): its head is a drawn node of its
            # own, where the standing form hung the seat
            # on the root itself — nine standing nodes
            # read ten with the band's head counted.
            self.assertIn("band", facts["nodes"])
            self.assertEqual(len(facts["nodes"]), 10)
        finally:
            page.close()
