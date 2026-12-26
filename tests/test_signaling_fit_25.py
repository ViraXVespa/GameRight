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


class SignalingFit25Tests(SignalingFitFixture):
    def test_detail_follows_the_zoom(self):
        # The level of detail reads the view whole (GR
        # #1344): the fit's scale and the reader's zoom
        # together. The door specimen's fit deepens past
        # the labels' band, so at rest the door labels
        # stand thinned; zooming in carries the effective
        # scale back over the band and the labels return —
        # and no node's place moves at either crossing,
        # in either direction: within a standing layer set
        # a zoom changes only the dress.
        page = self._open({"feed": door_tall_feed()}, dsf=2)
        try:
            rest = page.evaluate("""() => ({
              s: treeFit.s,
              doorLabels: document.querySelectorAll(
                '#tree text.doorlabel').length,
              places: [...nodeById.values()]
                .map(n => n.id + '@' + n.x + ',' + n.y).sort()
            })""")
            self.assertLess(rest["s"], 0.62,
                            "the specimen's fit deepens past "
                            "the labels' band")
            self.assertEqual(rest["doorLabels"], 0,
                             "the door labels stand thinned "
                             "at the fit's own scale")
            page.mouse.move(180, 300)
            for _ in range(40):
                page.mouse.wheel(0, -120)
                page.wait_for_timeout(60)
                eff = page.evaluate(
                    "() => treeFit.s * viewNav.k")
                if eff >= 0.66:
                    break
            page.wait_for_timeout(400)
            zoomed = page.evaluate("""() => ({
              s: treeFit.s, k: viewNav.k,
              doorLabels: document.querySelectorAll(
                '#tree text.doorlabel').length,
              places: [...nodeById.values()]
                .map(n => n.id + '@' + n.x + ',' + n.y).sort()
            })""")
            self.assertGreaterEqual(zoomed["s"] * zoomed["k"],
                                    0.62)
            self.assertEqual(zoomed["s"], rest["s"],
                             "the fit itself never moved")
            self.assertGreater(zoomed["doorLabels"], 0,
                               "the door labels stand again "
                               "at reading size")
            self.assertEqual(zoomed["places"], rest["places"],
                             "no place moved across the "
                             "tier crossing")
            for _ in range(60):
                page.mouse.wheel(0, 120)
                page.wait_for_timeout(60)
                eff = page.evaluate(
                    "() => treeFit.s * viewNav.k")
                if eff < 0.58:
                    break
            page.wait_for_timeout(400)
            back = page.evaluate("""() => ({
              doorLabels: document.querySelectorAll(
                '#tree text.doorlabel').length,
              places: [...nodeById.values()]
                .map(n => n.id + '@' + n.x + ',' + n.y).sort()
            })""")
            self.assertEqual(back["doorLabels"], 0,
                             "zooming back out sheds the "
                             "labels again")
            self.assertEqual(back["places"], rest["places"],
                             "and still no place has moved")
        finally:
            page.close()
