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


class SignalingFit26Tests(SignalingFitFixture):
    def test_the_layer_switches_redeal_the_scene(self):
        # The layer switches and their defaults (GR
        # #1344, the defaults re-ruled by GR #1464): a
        # fresh view stands the Orchestrator and the
        # workers alone — triggers, boards, the GPU chain
        # and job holders all off by default, the lanes
        # alone standing on. Each switch stands its class
        # and takes it away whole: the boards switch the
        # desk nodes (their workers re-dealing to the
        # root while boards stand down, their homed
        # points standing down with their home), the
        # triggers switch every point in every home, the
        # GPU chain's own switch the GPU block in series
        # with the lanes switch, and each return restores
        # the set it left. The header's counts never move:
        # a hidden class is hidden, not finished.
        now = int(time.time())
        feed = live_shaped_feed()
        feed["events"].extend([
            {"type": "trigger.fired", "occurred_at": now - 120,
             "provenance": "reported", "ingress": "queue-poller",
             "refs": {"trigger": "queue-poller",
                      "outcome": "delivered"},
             "summary": "Queue poller: the queue read landed."},
            {"type": "trigger.fired", "occurred_at": now - 600,
             "provenance": "reported", "ingress": "orchestrator",
             "refs": {"trigger": "board-reconciler",
                      "outcome": "refused",
                      "detail": "a board read was refused"},
             "summary": "Board reconciler: a board read was "
                        "refused."},
        ])
        feed["events"].sort(key=lambda e: e["occurred_at"])
        page = self._open({"feed": feed}, dsf=2)
        try:
            def scene():
                return page.evaluate("""() => {
                  const ids = [...document.querySelectorAll(
                    '#tree [data-node]')]
                    .map(g => g.getAttribute('data-node'));
                  const mon = {};
                  for (const s of document.querySelectorAll(
                      '#monitorsrow .mstat')) {
                    mon[s.querySelector('.mname').textContent] =
                      s.querySelector('.mcount').textContent;
                  }
                  const sw = {};
                  for (const id of ['trigswitch', 'laneswitch',
                      'boardswitch', 'gpuswitch',
                      'holderswitch']) {
                    sw[id] = document.getElementById(id)
                      .checked;
                  }
                  return { ids, mon, sw };
                }""")

            def fits():
                return self._fit_facts(page)

            def steady(s):
                self.assertEqual(s["mon"], base["mon"],
                                 "the counts never moved")
                self.assertEqual(fits()["outside"], 0,
                                 "the re-dealt scene still fits")

            base = scene()
            self.assertEqual(base["sw"], {
                "trigswitch": False, "laneswitch": True,
                "boardswitch": False, "gpuswitch": False,
                "holderswitch": False},
                "the defaults: every layer off but the lanes")
            self.assertTrue(any(
                i.startswith("worker:") for i in base["ids"]),
                "the workers stand in the fresh view")
            self.assertFalse(any(
                i.startswith("desk:") for i in base["ids"]),
                "no board stands in the fresh view")
            self.assertFalse(any(
                i.startswith("trigger:") for i in base["ids"]),
                "no trigger point stands in the fresh view")
            self.assertNotIn("gpu", base["ids"],
                             "the GPU chain stands down in "
                             "the fresh view")
            self.assertEqual(fits()["outside"], 0)
            page.click("#settingsbtn")
            page.wait_for_selector("#trigswitch", state="visible")
            page.check("#boardswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertTrue(any(
                i.startswith("desk:") for i in s["ids"]),
                "boards on: the desk nodes stand")
            self.assertTrue(any(
                i.startswith("worker:") for i in s["ids"]),
                "the workers stand under their boards")
            steady(s)
            page.check("#trigswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertTrue(any(
                i.startswith("trigger:webhook")
                for i in s["ids"]),
                "triggers on: the desk-homed points stand")
            self.assertTrue(any(
                i.startswith("trigger:router-")
                for i in s["ids"]),
                "triggers on: the root's chains stand")
            self.assertNotIn("trigger:queue-poller", s["ids"],
                             "the lane's point waits on its "
                             "home: the chain stands down")
            steady(s)
            page.check("#gpuswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertIn("gpu", s["ids"],
                          "the GPU chain stands under both "
                          "its switches")
            self.assertTrue(any(
                i.startswith("gpu:") for i in s["ids"]),
                "the lane's work stands under its head")
            self.assertIn("trigger:queue-poller", s["ids"],
                          "the lane's point stands with "
                          "its home")
            steady(s)
            full = s
            page.uncheck("#boardswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertFalse(any(
                i.startswith("desk:") for i in s["ids"]),
                "boards off: no desk node stands")
            self.assertFalse(any(
                i.startswith("trigger:webhook")
                for i in s["ids"]),
                "the desk-homed points stand down with "
                "their home")
            self.assertTrue(any(
                i.startswith("trigger:router-")
                for i in s["ids"]),
                "the root's chains stand on")
            self.assertIn("gpu", s["ids"],
                          "the GPU chain stands on")
            self.assertTrue(any(
                i.startswith("worker:") for i in s["ids"]),
                "the workers stand at the root")
            steady(s)
            page.uncheck("#trigswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertFalse(any(
                i.startswith("trigger:") for i in s["ids"]),
                "triggers off: no point stands in any home")
            self.assertIn("gpu", s["ids"],
                          "the lane stands without its point")
            steady(s)
            page.uncheck("#laneswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertNotIn("gpu", s["ids"],
                             "lanes off takes the chain with "
                             "it, its own switch standing on")
            self.assertFalse(any(
                i.startswith("gpu") for i in s["ids"]))
            steady(s)
            page.check("#trigswitch")
            page.check("#laneswitch")
            page.check("#boardswitch")
            page.wait_for_timeout(500)
            restored = scene()
            self.assertEqual(sorted(restored["ids"]),
                             sorted(full["ids"]),
                             "every switch back: the whole "
                             "set stands again")
            page.uncheck("#trigswitch")
            page.uncheck("#boardswitch")
            page.uncheck("#gpuswitch")
            page.wait_for_timeout(500)
            s = scene()
            self.assertEqual(sorted(s["ids"]),
                             sorted(base["ids"]),
                             "the switches returned: the "
                             "Author's default set stands")
        finally:
            page.close()
