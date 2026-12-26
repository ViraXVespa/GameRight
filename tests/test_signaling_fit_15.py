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


class SignalingFit15Tests(SignalingFitFixture):
    def test_an_empty_journal_states_no_figures(self):
        holder = {"feed": {"events": [],
                           "served_at": int(time.time()),
                           "viewers": 0}}
        page = self._browser.new_page(
            viewport={"width": 360, "height": 800},
            device_scale_factor=2)
        page.route("**/*", lambda r: r.abort())

        def feed_route(route):
            route.fulfill(status=200, content_type="application/json",
                          headers=CORS,
                          body=json.dumps(holder["feed"]))

        page.route("**/feed**", feed_route)
        page.set_content(self._html)
        try:
            page.wait_for_function(
                "document.getElementById('feedline').textContent"
                ".indexOf('empty') >= 0", timeout=15000)
            facts = page.evaluate("""() => ({
              panelHidden: document.getElementById('monitorpanel')
                .hidden,
              figHidden: document.getElementById('figstrip').hidden,
              figCount: document.querySelectorAll(
                '#figstrip .widget').length,
              emptyShown: !document.getElementById('empty').hidden,
              emptyText: document.getElementById('empty')
                .textContent,
              treeNodes: document.querySelectorAll(
                '#tree [data-node]').length,
              desks: [...document.querySelectorAll(
                '#tree [data-node^="desk:"]')].map(n => ({
                  id: n.getAttribute('data-node'),
                  quiet: n.classList.contains('stale'),
                  shape: n.querySelector('.shape')
                    ? n.querySelector('.shape').tagName : ''
                })),
              workers: document.querySelectorAll(
                '#tree [data-node^="worker:"]').length,
              scene: getComputedStyle(
                document.getElementById('tree')).backgroundColor,
              widgetsIdle: [...document.querySelectorAll(
                '#monitorwidgets .mwidget')].every(
                  n => n.classList.contains('idle')),
              statsIdle: [...document.querySelectorAll(
                '#monitorsrow .mstat')].every(
                  n => n.classList.contains('idle')),
              house: HOUSE_DESKS.slice(),
              stands: deskStands({ workers: [] }, []),
              panelCounts: [...document.querySelectorAll(
                '#monitorsrow .mstat .mcount')].map(
                  b => b.textContent),
              barNames: [...document.querySelectorAll(
                '#monitorwidgets .mwidget .mwname')].map(
                  s => s.textContent),
              barCounters: document.querySelectorAll(
                '#monitorwidgets .mwidget .mwcount').length
            })""")
            # An empty journal states no figures: the rows
            # stand hidden rather than reading a stillness
            # into silence. The scene stands in its resting
            # state (§6.1, GR #1335): mostly black, the
            # house's desks drawn as inactive monitors —
            # squares, quiet, not removed — and the empty
            # sentence over them. No worker stands. The
            # population stays in the record (GR #1436)
            # and the Desks counter reads it. The dock's
            # monitors are idle. The panel stands
            # collapsed, as on every load, and the bar
            # carries its four widgets (GR #1351).
            self.assertTrue(facts["panelHidden"])
            self.assertTrue(facts["figHidden"])
            self.assertEqual(facts["figCount"], 0)
            self.assertTrue(facts["emptyShown"])
            self.assertEqual(
                " ".join(facts["emptyText"].replace(
                    "\u2019", "'").split()),
                "No one's here! Connect your agent(s) "
                "to begin!")
            self.assertEqual(facts["scene"], "rgb(7, 8, 10)")
            self.assertEqual(facts["workers"], 0)
            self.assertEqual(
                sorted(d["id"] for d in facts["desks"]),
                sorted("desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street",
                    "Isekai")))
            self.assertTrue(all(
                d["quiet"] and d["shape"] == "rect"
                for d in facts["desks"]))
            self.assertEqual(facts["treeNodes"],
                             1 + len(facts["desks"]))
            self.assertEqual(facts["house"], [
                "Main Chat", "DepthDriver", "GameRight",
                "WhatDwellsBelow", "Marketing", "Cutter",
                "The Critic", "Man on the Street", "Isekai"])
            self.assertTrue(facts["stands"])
            self.assertTrue(facts["widgetsIdle"])
            self.assertTrue(facts["statsIdle"])
            self.assertEqual(facts["panelCounts"], ["0", "9", "0"])
            self.assertEqual(facts["barNames"],
                             ["Desks", "Work", "Board", "Triggers"])
            self.assertEqual(facts["barCounters"], 4)
        finally:
            page.close()
