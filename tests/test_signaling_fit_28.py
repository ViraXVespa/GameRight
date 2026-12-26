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


class SignalingFit28Tests(SignalingFitFixture):
    def test_readonly_workers_draw_hollow(self):
        # GR #1455's acceptance on the page itself, in
        # both lives: a read-only worker and a write
        # worker stand side by side — the marked worker
        # hollow, marked on its node, named in the legend
        # and in its own card; the unmarked worker filled
        # as a write worker stands. The distinction holds
        # at the standing depth levels wherever the
        # worker forms themselves hold.
        feed = readonly_shaped_feed()
        served = _served_corpus(feed["events"])
        holder = {"feed": {**feed, "events": served}}
        page = self._open(holder)
        try:
            self._assert_the_readonly_pair(page)
        finally:
            page.close()
        state_holder = {"events": feed["events"],
                        "served_at": feed["served_at"]}
        page = self._open_state(state_holder)
        try:
            self._assert_the_readonly_pair(page)
        finally:
            page.close()

    def test_the_orchestrator_draws_as_a_circle(self):
        # The Orchestrator's own form (GR #1344): the
        # circle its table has always named — the
        # root's shape in the scene is a circle, and its
        # card's figure with it, distinct from every
        # desk's square at a glance.
        page = self._open({"feed": live_shaped_feed()}, dsf=2)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const root = document.querySelector(
                '#tree [data-node="root"] .shape');
              const desk = document.querySelector(
                '#tree [data-node^="desk:"] .shape');
              const g = document.querySelector(
                '#tree [data-node="root"]');
              g.dispatchEvent(new MouseEvent('click',
                { bubbles: true }));
              const p = document.getElementById('nodepanel');
              return { rootTag: root.tagName,
                deskTag: desk.tagName,
                fig: p.querySelector('.fig').className };
            }""")
            self.assertEqual(facts["rootTag"], "circle")
            self.assertEqual(facts["deskTag"], "rect")
            self.assertIn("circle", facts["fig"])
        finally:
            page.close()

    def test_the_view_scope_narrows_the_drawing(self):
        # GR #1323's scope, honored by GR #1344: the state
        # answers carry a view scope naming one desk, and
        # the drawing stands that desk alone — the other
        # desk does not stand in the scene, in the counts,
        # or in the tiles — while the frame stands whole:
        # the Orchestrator and the lane are the house's,
        # not a desk's.
        now = int(time.time())

        def ev(seq, type_, ago, **fields):
            base = {
                "event_id": f"scope-{seq}",
                "type": type_,
                "occurred_at": now - ago,
                "observed_at": now - ago,
                "provenance": "reported",
                "source_key": f"scope:{seq}",
                "source_hash": "",
                "ingress": "script-reader",
                "sub_contact": None,
                "worker": None,
                "refs": {},
                "summary": type_,
                "repo": None,
                "seq": seq,
            }
            base.update(fields)
            return base

        holder = {"events": [
            ev(1, "worker started", 900, worker="w-scope-gr",
               sub_contact="GameRight",
               refs={"issue_ref": "GameRight#1323"},
               summary="worker started"),
            ev(2, "worker started", 800, worker="w-scope-dd",
               sub_contact="DepthDriver",
               refs={"issue_ref": "DepthDriver#1323"},
               summary="worker started"),
            ev(3, "gpu.job_started", 700, worker="gpu-feeder",
               sub_contact="DepthDriver",
               refs={"job_id": "job-scope"},
               summary="gpu.job_started"),
        ], "served_at": now, "view_scope": ["GameRight"]}
        page = self._open_state(holder)
        try:
            self._stand_full_set(page)
            facts = page.evaluate("""() => {
              const ids = [...document.querySelectorAll(
                '#tree [data-node]')]
                .map(g => g.getAttribute('data-node'));
              const mon = {};
              for (const s of document.querySelectorAll(
                  '#monitorsrow .mstat')) {
                mon[s.querySelector('.mname').textContent] =
                  s.querySelector('.mcount').textContent;
              }
              return { ids, mon };
            }""")
            self.assertIn("desk:GameRight", facts["ids"])
            self.assertNotIn("desk:DepthDriver", facts["ids"],
                             "the unnamed desk does not stand")
            self.assertFalse(any(
                i.startswith("worker:DepthDriver")
                for i in facts["ids"]),
                "its workers go with it")
            self.assertTrue(any(
                i.startswith("worker:GameRight")
                for i in facts["ids"]))
            self.assertIn("root", facts["ids"],
                          "the frame is not desk-scoped")
            self.assertIn("gpu", facts["ids"],
                          "the house's lane stands as it "
                          "stands")
            self.assertEqual(facts["mon"]["Desks"], "1",
                             "the named desk alone stands "
                             "in the count")
            self.assertEqual(facts["mon"]["Workers"], "1",
                             "the named desk's worker alone")
        finally:
            page.close()
