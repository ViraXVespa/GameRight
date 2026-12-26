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


class SignalingFit31Tests(SignalingFitFixture):
    def test_the_status_dot_holds_one_shape(self):
        # GR #1513 at the phone size (720x1600 device px):
        # live, stale, down, and behind are one circle.
        holder = {"feed": directed_feed()}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            shapes = page.evaluate("""() => {
              const dot = document.getElementById('statusdot');
              const out = {};
              for (const state of ['', 'live', 'stale', 'down', 'behind']) {
                dot.className = 'statusdot' + (state ? ' ' + state : '');
                const s = getComputedStyle(dot);
                out[state || 'empty'] = { w: s.width, h: s.height,
                  r: s.borderRadius };
              }
              return out;
            }""")
            base = shapes["live"]
            self.assertEqual(base["w"], base["h"])
            for state, box in shapes.items():
                self.assertEqual(box["w"], base["w"], state)
                self.assertEqual(box["h"], base["h"], state)
                self.assertEqual(box["r"], base["r"], state)
        finally:
            page.close()

    def test_the_settings_glyph_is_a_gear(self):
        # GR #1352 at 720x1600 device px: the control reads
        # as settings — a gear, teeth and a ring — and
        # still opens the settings surface.
        holder = {"feed": directed_feed()}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            glyph = page.evaluate("""() => {
              const b = document.getElementById('settingsbtn');
              const path = b.querySelector('path');
              return {
                circles: b.querySelectorAll('circle').length,
                rule: path.getAttribute('fill-rule'),
                d: path.getAttribute('d'),
                label: b.getAttribute('aria-label')
              };
            }""")
            self.assertEqual(glyph["circles"], 0)
            self.assertEqual(glyph["rule"], "evenodd")
            self.assertNotIn("M12 3.2", glyph["d"])
            self.assertEqual(glyph["label"], "Settings")
            page.click("#settingsbtn")
            self.assertFalse(page.evaluate(
                "() => document.getElementById('settingspanel').hidden"))
        finally:
            page.close()

    def test_settings_keep_the_authors_choice(self):
        # GR #1495 at 720x1600 device px. A first view
        # writes nothing and stands the shipped defaults.
        # A later view stands the choices, and no control
        # appears, disappears, or changes form.
        holder = {"feed": directed_feed()}
        page = self._open(holder, width=360, height=800, dsf=2,
                          url="http://signaling.test/")
        try:
            def census():
                return page.evaluate("""() => {
                  const ids = ['animswitch', 'trigswitch',
                    'laneswitch', 'boardswitch', 'gpuswitch',
                    'holderswitch', 'resetview'];
                  const depth = [...document.querySelectorAll(
                    '.depthbar button')].filter(b =>
                      b.classList.contains('on'))
                      .map(b => b.dataset.depth);
                  return {
                    stored: localStorage.getItem(
                      'signal-page-settings'),
                    animChecked: document.getElementById(
                      'animswitch').checked,
                    animOn, flowOn,
                    depth,
                    triggers: document.getElementById(
                      'trigswitch').checked,
                    lanes: document.getElementById(
                      'laneswitch').checked,
                    boards: document.getElementById(
                      'boardswitch').checked,
                    gpu: document.getElementById(
                      'gpuswitch').checked,
                    holders: document.getElementById(
                      'holderswitch').checked,
                    ids: ids.map(id => !!document.getElementById(id)),
                    rows: document.querySelectorAll(
                      '#settingspanel .setrow').length
                  };
                }""")

            first = census()
            self.assertIsNone(first["stored"])
            self.assertTrue(first["animChecked"])
            self.assertTrue(first["flowOn"])
            self.assertFalse(first["animOn"])
            self.assertEqual(first["depth"], ["3"])
            self.assertFalse(first["triggers"])
            self.assertTrue(first["lanes"])
            self.assertFalse(first["boards"])
            self.assertFalse(first["gpu"])
            self.assertFalse(first["holders"])
            self.assertEqual(first["ids"], [True] * 7)
            page.click("#settingsbtn")
            page.uncheck("#animswitch")
            page.uncheck("#laneswitch")
            page.check("#boardswitch")
            page.click('.depthbar button[data-depth="1"]')
            page.reload()
            page.wait_for_selector("#tree [data-node]", timeout=15000)
            page.wait_for_timeout(700)
            again = census()
            self.assertIsNotNone(again["stored"])
            stored = json.loads(again["stored"])
            self.assertEqual(set(stored), {
                "anim", "depth", "triggers", "lanes",
                "boards", "gpu", "holders"})
            self.assertFalse(again["animChecked"])
            self.assertFalse(again["animOn"])
            self.assertFalse(again["flowOn"])
            self.assertEqual(again["depth"], ["1"])
            self.assertFalse(again["lanes"])
            self.assertTrue(again["boards"])
            self.assertFalse(again["triggers"])
            self.assertFalse(again["gpu"])
            self.assertFalse(again["holders"])
            self.assertEqual(again["ids"], first["ids"])
            self.assertEqual(again["rows"], first["rows"])
        finally:
            page.close()
