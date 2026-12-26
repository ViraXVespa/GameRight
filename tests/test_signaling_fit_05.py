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


class SignalingFit05Tests(SignalingFitFixture):
    def test_a_resolved_door_bands_and_a_doorless_worker_stands_ungrouped(self):
        holder = {"feed": resolved_door_feed()}
        # The specimen opens at the Author's screen target,
        # 720x1600: at the default phone size the fit thins
        # the door labels away on this feed (the standing
        # door specimen's recorded behavior), and the band
        # head's standing is part of what this specimen
        # witnesses.
        page = self._open(holder, width=720, height=1600)
        try:
            facts = page.evaluate("""() => {
              const facts = { workers: {}, labels: [] };
              for (const id of ["GameRight|w-resolved-b",
                                "GameRight|w-resolved-a",
                                "GameRight|w-unresolved"]) {
                const g = document.querySelector(
                  '[data-node="worker:' + id + '"]');
                const r = g.querySelector('.shape')
                  .getBoundingClientRect();
                facts.workers[id] = {
                  top: r.top, cx: r.left + r.width / 2,
                  door: g.getAttribute("data-door")
                };
              }
              for (const t of document.querySelectorAll(
                  '#tree .doorlabel')) {
                facts.labels.push(t.textContent);
              }
              return facts;
            }""")
            w = facts["workers"]
            # The resolved door bands its two workers at the
            # sequence's head under the map's own name; the
            # worker the supply resolved nothing for carries
            # no door, heads no band, and stands after them.
            self.assertEqual(w["GameRight|w-resolved-b"]["door"], "signal")
            self.assertEqual(w["GameRight|w-resolved-a"]["door"], "signal")
            self.assertIsNone(w["GameRight|w-unresolved"]["door"])
            self.assertEqual(facts["labels"], ["signal"])
            self.assertAlmostEqual(w["GameRight|w-resolved-b"]["top"],
                                   w["GameRight|w-resolved-a"]["top"],
                                   delta=2)
            self.assertLess(w["GameRight|w-resolved-a"]["top"],
                            w["GameRight|w-unresolved"]["top"])
        finally:
            page.close()

    def test_the_stacking_law_arranges_counts_as_drawn(self):
        # Her rendering (#1177): the rows for each count,
        # read off the drawing and measured — balanced rows
        # at the drawn widths, the taper at 10, the taper
        # with its last row doubled at 11, every row
        # centered on the desk's axis, the workers
        # filling the drawn positions in reading order in
        # their standing order.
        table = {1: [1], 2: [1, 1], 3: [2, 1], 4: [2, 2],
                 5: [2, 2, 1], 6: [2, 2, 2], 7: [3, 2, 2],
                 8: [3, 3, 2], 9: [3, 3, 3], 10: [4, 3, 2, 1],
                 11: [4, 3, 2, 2]}
        for count, want in table.items():
            holder = {"feed": stack_shaped_feed(count)}
            page = self._open(holder)
            try:
                self._stand_full_set(page)
                facts = self._stack_rows(page)
                self.assertEqual(
                    [r["size"] for r in facts["rows"]], want,
                    f"count {count}")
                for r in facts["rows"]:
                    self.assertAlmostEqual(
                        r["meanX"], facts["axis"], delta=1.5,
                        msg=f"count {count} row of {r['size']}")
                self.assertEqual(
                    facts["readingOrder"],
                    [f"worker:GameRight|w-stack-{i + 1}"
                     for i in range(count)],
                    f"count {count}")
                if count == 11:
                    fit = self._fit_facts(page)
                    self.assertLessEqual(fit["scrollW"], fit["clientW"])
                    self.assertLessEqual(fit["scrollH"], fit["clientH"])
                    self.assertEqual(fit["outside"], 0)
            finally:
                page.close()

    def test_the_stacking_composes_with_the_bands(self):
        # The composition stands (#1177 with #1079/#1162),
        # as cured (#1219): the phase bands decide the
        # sequence's order — gather before prove, however
        # late each started — and the law arranges the
        # WHOLE sequence in its place, never each band in
        # its own: the two gathers (the stated one and the
        # silent one, derived gather) as the head row's
        # pair, symmetric about the desk's axis, the prove
        # worker alone in the row below, on the axis.
        holder = {"feed": phase_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const nodes = [...nodeById.values()];
              const desk = nodes.find(
                n => n.id === 'desk:GameRight');
              const at = id => nodes.find(
                n => n.kind === 'worker' && n.id.endsWith(id));
              const pick = id => { const n = at(id);
                return { x: n.x, y: n.y }; };
              return { axis: desk.x, silent: pick('w-silent'),
                gather: pick('w-gather'), prove: pick('w-prove') };
            }""")
            self.assertLess(facts["silent"]["y"], facts["prove"]["y"])
            self.assertLess(facts["gather"]["y"], facts["prove"]["y"])
            self.assertAlmostEqual(facts["silent"]["y"],
                                   facts["gather"]["y"], delta=1.5)
            self.assertLess(facts["silent"]["x"], facts["axis"])
            self.assertGreater(facts["gather"]["x"], facts["axis"])
            self.assertAlmostEqual(
                (facts["silent"]["x"] + facts["gather"]["x"]) / 2,
                facts["axis"], delta=1.5)
            self.assertAlmostEqual(facts["prove"]["x"],
                                   facts["axis"], delta=1.5)
        finally:
            page.close()

    def test_desks_stand_grouped_and_offset_not_in_a_line(self):
        # Her direction (GR #1350, 2026-12-19): "Your
        # current desk layout is a horizontally aligned
        # line. They should be offset vertically so they
        # can be better grouped for visibility." The wide
        # set stands composed (GR #1436): the population's
        # desk nodes — eight, Main Chat standing as the
        # root — plus the feed's one foreign desk on its
        # workers' lifecycles (Grok); the feed's other
        # names resolve into the population through the
        # naming table's aliases (DepthDriver HQ to
        # DepthDriver, WDB hub to WhatDwellsBelow), as
        # they always have. Under the grouped dealing no
        # two desks
        # share a top — every desk's y is its own, the
        # offsets growing in dealing order — and the desks
        # spread across more than one row and more than
        # one column, grouped in the area instead of strung
        # along it. The fit holds over the dealing as over
        # every form before it.
        holder = {"feed": wide_shaped_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            places = self._desk_places(page)
            self.assertEqual(sorted(places), sorted(
                "desk:" + name for name in (
                    "DepthDriver", "GameRight",
                    "WhatDwellsBelow", "Marketing", "Cutter",
                    "The Critic", "Man on the Street", "Isekai",
                    "Grok")))
            ys = [p["y"] for p in places.values()]
            self.assertEqual(len(set(ys)), len(places),
                             "two desks share a top: the line "
                             "stands")
            xs = {p["x"] for p in places.values()}
            self.assertGreater(len(xs), 1)
            facts = self._fit_facts(page)
            self.assertLessEqual(facts["scrollW"], facts["clientW"])
            self.assertLessEqual(facts["scrollH"], facts["clientH"])
            self.assertEqual(facts["outside"], 0)
        finally:
            page.close()
