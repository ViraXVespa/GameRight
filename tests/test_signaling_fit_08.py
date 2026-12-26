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


class SignalingFit08Tests(SignalingFitFixture):
    def test_the_dock_fits_the_phone_width(self):
        # The dock's own width at the Author's screen
        # target (issue #1196). The target, named in
        # the harness's own terms (her correction of
        # 2026-12-18: "Screen target should be 720x1600"):
        # 720x1600 is the device resolution; the harness
        # renders it at a device pixel ratio of 2, so the
        # CSS viewport is 360x800 — captures come out at
        # 720x1600 device pixels, and layout is measured
        # in the CSS pixels the page is laid out in, never
        # one reported as the other. This specimen is the
        # suite's first measured at that target; the older
        # specimens' 360x740 stands provisional under the
        # correction.
        #
        # The finding it guards: the control bar's five
        # controls carry a min-content floor (~442 CSS px)
        # wider than the phone, and the row could not
        # shrink them below it — re-measured at this
        # target on the pre-cure page, the Monitors
        # toggle's right edge stood at 442 against the 360
        # CSS px viewport, the only element on the page
        # over the width, reachable only by a sideways
        # drag. The dock specimen above asserts the dock's
        # children and its bottom; this one asserts its
        # width: the dock does not overflow itself, the
        # page does not widen past the viewport, and every
        # control's box stands inside the width — in the
        # panel's standing (collapsed) state and in its
        # open state alike.
        #
        # The specimen stands as the re-founded build's
        # requirement (the desk's routing, 2026-12-18):
        # the page stands interim until the build to the
        # re-derived §6 replaces it, and on the interim
        # page this specimen fails by the recorded
        # measurement — 442 against 360 — wherever a
        # browser stands. The bar rearrangement that met
        # it here (the depth bar on its own row at phone
        # width, the toggles sharing the row under it;
        # measured whole at the target) stands
        # named on #1196's face as the rebuild's
        # input, held with the rest of the bottom panel's
        # form for the re-derived plan to govern. The
        # re-founded build's form (§6.2/§6.5, #1207), as
        # cured on the Author's witness findings (#1219)
        # and re-derived by GR #1351:
        # the bottom UI is exactly one row — the monitor
        # widgets and the settings gear — and the
        # controls this specimen measures are the dock's
        # whole standing set: the four widgets and the
        # gear.
        holder = {"feed": live_shaped_feed()}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            def width_facts() -> dict:
                return page.evaluate("""() => {
                  const dock = document.querySelector('.stripdock');
                  const controls = [...dock.querySelectorAll(
                    '#monitorwidgets .mwidget, #settingsbtn')];
                  return {
                    dpr: window.devicePixelRatio,
                    dockScrollW: dock.scrollWidth,
                    dockClientW: dock.clientWidth,
                    docScrollW:
                      document.documentElement.scrollWidth,
                    edges: controls.map(b => {
                      const r = b.getBoundingClientRect();
                      return { label: b.textContent.trim(),
                        left: r.left, right: r.right };
                    })
                  };
                }""")

            for state in ("standing", "expanded"):
                if state == "expanded":
                    page.click(
                      '#monitorwidgets .mwidget[data-panel="agents"]')
                    # The panel's opening re-fits the tree;
                    # its transition settles before any box
                    # is measured.
                    page.wait_for_timeout(700)
                facts = width_facts()
                self.assertEqual(facts["dpr"], 2)
                self.assertLessEqual(facts["dockScrollW"],
                                     facts["dockClientW"] + 1.5)
                self.assertLessEqual(facts["docScrollW"], 360 + 1.5)
                self.assertEqual(len(facts["edges"]), 5)
                for edge in facts["edges"]:
                    self.assertGreaterEqual(edge["left"], -1.5,
                                            edge["label"])
                    self.assertLessEqual(edge["right"], 360 + 1.5,
                                         edge["label"])
            # And the fit still holds with the bar in its
            # phone form: the tree region does not scroll and
            # every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()
