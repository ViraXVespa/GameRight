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


class SignalingFit27Tests(SignalingFitFixture):
    def test_the_lane_stands_congruent(self):
        # The GPU lane's congruence (GR #1344): its head
        # takes the place-head form — a square, desk-sized,
        # in its own colour, its name centred beneath it —
        # and its standing work is arranged by the stacking
        # law in its standing order: the tenant first, then
        # the staged work in queue order, in the law's rows
        # for their count, centred on the lane's axis, at
        # the lane points' own step. At the desks' depth
        # the head stands alone, as a desk stands without
        # its workers.
        page = self._open({"feed": live_shaped_feed()}, dsf=2)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const head = nodeById.get('gpu');
              const headG = document.querySelector(
                '#tree [data-node="gpu"]');
              const shape = headG.querySelector('.shape');
              const name = [...headG.querySelectorAll('text')]
                .map(t => t.textContent);
              const pts = [];
              for (const n of nodeById.values()) {
                if (n.kind.indexOf('gpu-') === 0) {
                  pts.push({ kind: n.kind, x: n.x, y: n.y,
                    cell: n.stackCell || null });
                }
              }
              return { hx: head.x, hy: head.y,
                tag: shape.tagName,
                w: shape.getAttribute('width'),
                name, pts };
            }""")
            self.assertEqual(facts["tag"], "rect",
                             "the lane's head is a square, "
                             "not the retired diamond")
            self.assertEqual(facts["w"], "28")
            self.assertIn("GPU pipeline", facts["name"])
            pts = facts["pts"]
            self.assertEqual(len(pts), 4,
                             "tenant and three staged stand")
            self.assertEqual(pts[0]["kind"], "gpu-tenant")
            rows = {}
            for p in pts:
                self.assertEqual(p["cell"], "seq:gpu",
                                 "the lane's work is dealt "
                                 "by the stacking law")
                rows.setdefault(p["y"], []).append(p["x"])
            self.assertEqual(len(rows), 2,
                             "four points stack in the law's "
                             "two rows of two")
            for y, xs in rows.items():
                self.assertEqual(len(xs), 2)
                self.assertAlmostEqual(
                    sum(xs) / 2, facts["hx"], places=6,
                    msg="each row centres on the lane's axis")
                self.assertAlmostEqual(
                    abs(xs[0] - xs[1]), 128, places=6,
                    msg="the lane's rows step by the "
                        "points' label measure")
            ys = sorted(rows)
            # The vertical fill stretches every y alike, so
            # the pitches read as their ratio: the rows
            # pitch by the shared pitch (46) under the
            # head's drop by the desks' drop (100).
            self.assertAlmostEqual(
                (ys[1] - ys[0]) / (ys[0] - facts["hy"]),
                46 / 100, delta=0.01,
                msg="the rows pitch by the shared pitch "
                    "under the head's desk drop")
            page.evaluate("setDepth(2, false)")
            page.wait_for_timeout(500)
            shallow = page.evaluate("""() => ({
              head: !!nodeById.get('gpu'),
              pts: [...nodeById.values()].filter(
                n => n.kind.indexOf('gpu-') === 0).length
            })""")
            self.assertTrue(shallow["head"],
                            "the lane's head stands at the "
                            "desks' depth")
            self.assertEqual(shallow["pts"], 0,
                             "its work waits for the "
                             "workers' depth, as a desk's does")
        finally:
            page.close()

    def test_job_holders_draw_as_machinery(self):
        # GR #1408's specimen, composed by GR #1344: a job
        # holder draws as a diamond in its desk's colour —
        # machinery, not a seat — so the drawing's
        # worker-triangle count is the header's worker
        # count by construction, and the holder is named
        # as machinery in the legend and in its own card.
        # The holders layer (GR #1464): the holder stands
        # only under its own switch — a fresh view draws
        # no holder at all.
        page = self._open({"feed": stale_shaped_feed()}, dsf=2)
        try:
            absent = page.evaluate("""() => [...document
              .querySelectorAll('#tree [data-holder="1"]')]
              .length""")
            self.assertEqual(absent, 0,
                             "no holder stands in the fresh "
                             "view: the layer is off by "
                             "default")
            page.click("#settingsbtn")
            page.wait_for_selector("#holderswitch",
                                   state="visible")
            page.check("#holderswitch")
            page.wait_for_timeout(500)
            page.click("#settingsbtn")
            facts = page.evaluate("""() => {
              const out = { triangles: 0, diamonds: 0,
                holder: null, workers: null };
              for (const g of document.querySelectorAll(
                  '#tree [data-node^="worker:"]')) {
                const shape = g.querySelector('.shape');
                const pts = (shape.getAttribute('points') || '')
                  .trim().split(/\\s+/).length;
                if (pts === 3) out.triangles += 1;
                if (pts === 4) out.diamonds += 1;
                if (g.getAttribute('data-holder') === '1') {
                  out.holder = g.getAttribute('data-node');
                }
              }
              for (const s of document.querySelectorAll(
                  '#monitorsrow .mstat')) {
                if (s.querySelector('.mname').textContent ===
                    'Workers') {
                  out.workers = s.querySelector('.mcount')
                    .textContent;
                }
              }
              return out;
            }""")
            self.assertEqual(facts["holder"],
                             "worker:DepthDriver|gpu-feeder")
            self.assertEqual(facts["diamonds"], 1,
                             "the holder stands as a diamond")
            self.assertEqual(facts["triangles"], 2,
                             "the live seat and the stale "
                             "standing draw as triangles")
            facts2 = page.evaluate("""() => {
              document.getElementById('legendbtn').click();
              const legend = document.getElementById(
                'legendpop').textContent;
              const g = document.querySelector(
                '[data-node="worker:DepthDriver|gpu-feeder"]');
              g.dispatchEvent(new MouseEvent('click',
                { bubbles: true }));
              const p = document.getElementById('nodepanel');
              return { legend,
                panel: p.hidden ? '' : p.textContent,
                fig: p.querySelector('.fig').className };
            }""")
            self.assertIn("Job holder", facts2["legend"],
                          "the legend names the form")
            self.assertIn("job holder", facts2["panel"],
                          "the holder's card names it "
                          "machinery")
            self.assertIn("diamond", facts2["fig"],
                          "the card's figure is the diamond")
            self.assertEqual(facts["workers"], "1",
                             "the header counts the live "
                             "seat alone — the stale standing "
                             "and the holder are not seats "
                             "at work")
        finally:
            page.close()
