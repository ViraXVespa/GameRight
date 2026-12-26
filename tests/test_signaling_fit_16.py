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


class SignalingFit16Tests(SignalingFitFixture):
    def test_the_depth_levels_are_navigable_scenes(self):
        # GR #1335 item 1, at 720x1600 device pixels. Main
        # Chat, Main Chat plus desks, and Main Chat plus
        # desks plus workers are three scenes. A depth
        # change draws a different layer. It does not
        # delete a desk: deskStands stays true, the house
        # list stays seeded, and the Desks counter does
        # not move. The fresh view's boards switch stays
        # off (GR #1464), so the workers' depth draws
        # workers without desk squares until boards are
        # asked for. The desks' depth draws the squares
        # anyway — that level is the desks.
        page = self._open({"feed": live_shaped_feed()}, dsf=2)
        try:
            def scene():
                return page.evaluate("""() => {
                  const ids = [...document.querySelectorAll(
                    '#tree [data-node]')]
                    .map(g => g.getAttribute('data-node'));
                  const on = document.querySelector(
                    '.depthbar button.on');
                  const mon = {};
                  for (const s of document.querySelectorAll(
                      '#monitorsrow .mstat')) {
                    mon[s.querySelector('.mname').textContent] =
                      s.querySelector('.mcount').textContent;
                  }
                  const shapeOf = prefix => {
                    const g = document.querySelector(
                      '#tree [data-node' +
                      (prefix ? '^="' + prefix + '"' : '="root"')
                      + '] .shape');
                    return g ? g.tagName : '';
                  };
                  const worker = document.querySelector(
                    '#tree [data-node^="worker:"] .shape');
                  const pts = worker
                    ? worker.getAttribute('points').trim()
                      .split(/\\s+/).length : 0;
                  return {
                    desks: ids.filter(
                      i => i.startsWith('desk:')).sort(),
                    workers: ids.filter(
                      i => i.startsWith('worker:')).length,
                    triggers: ids.filter(
                      i => i.startsWith('trigger:')).length,
                    root: ids.includes('root'),
                    head: document.querySelector(
                      '#tree [data-node="root"]').textContent,
                    label: on.getAttribute('aria-label'),
                    level: on.dataset.depth,
                    mon, stands: deskStands({}, []),
                    house: HOUSE_DESKS.length,
                    rootShape: shapeOf(''),
                    deskShape: shapeOf('desk:'),
                    workerPoints: pts
                  };
                }""")

            def go(level):
                page.click("#settingsbtn")
                page.click(
                    f'#settingspanel [data-depth="{level}"]')
                page.wait_for_timeout(500)
                page.click("#settingsbtn")

            full = scene()
            self.assertEqual(full["level"], "3")
            self.assertEqual(full["label"],
                             "Main Chat plus desks plus workers")
            self.assertGreater(full["workers"], 0)
            self.assertEqual(full["desks"], [])
            self.assertEqual(full["triggers"], 0)
            self.assertTrue(full["root"])
            self.assertIn("Muse", full["head"])
            self.assertEqual(full["rootShape"], "circle")
            self.assertEqual(full["workerPoints"], 3)
            self.assertTrue(full["stands"])
            self.assertEqual(full["house"], 9)
            monitors = full["mon"]
            self.assertEqual(monitors["Desks"], "9")

            go(1)
            chat = scene()
            self.assertEqual(chat["label"], "Main Chat")
            self.assertEqual(chat["level"], "1")
            self.assertTrue(chat["root"])
            self.assertEqual(chat["desks"], [])
            self.assertEqual(chat["workers"], 0)
            self.assertEqual(chat["triggers"], 0)
            self.assertEqual(chat["mon"], monitors)
            self.assertTrue(chat["stands"])
            self.assertEqual(chat["house"], 9)
            self.assertIn("Muse", chat["head"])

            go(2)
            desks = scene()
            self.assertEqual(desks["label"],
                             "Main Chat plus desks")
            self.assertEqual(desks["workers"], 0)
            self.assertEqual(desks["triggers"], 0)
            self.assertEqual(desks["desks"], sorted(
                "desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street",
                    "Isekai")))
            self.assertEqual(desks["deskShape"], "rect")
            self.assertEqual(desks["rootShape"], "circle")
            self.assertEqual(desks["mon"], monitors)
            self.assertTrue(desks["stands"])
            self.assertEqual(desks["house"], 9)
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)

            go(3)
            back = scene()
            self.assertGreater(back["workers"], 0)
            self.assertEqual(back["desks"], [])
            self.assertEqual(back["workerPoints"], 3)
            self.assertEqual(back["mon"], monitors)
            page.click("#settingsbtn")
            page.check("#boardswitch")
            page.wait_for_timeout(500)
            with_boards = scene()
            self.assertGreater(with_boards["workers"], 0)
            self.assertEqual(with_boards["desks"], desks["desks"])
            self.assertEqual(with_boards["mon"], monitors)
            self.assertEqual(with_boards["workerPoints"], 3)
            self.assertEqual(with_boards["deskShape"], "rect")
        finally:
            page.close()
