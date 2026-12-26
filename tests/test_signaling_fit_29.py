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


class SignalingFit29Tests(SignalingFitFixture):
    def test_a_firing_travels_to_its_consumer(self):
        # The flow layer (GR #1345, stage 4 of #1336): a
        # trigger's firing travels from its point to the
        # point its routing names — a fresh Postgres notice
        # flies to the staffing listener point it wakes,
        # and the listener takes the flowed form as it
        # lands. The travel is the page's default state
        # since the split (GR #1494): a fresh load, no
        # switch touched, flows it. Stilled by the switch's
        # one act nothing travels, and the same firing
        # reads from the points' states alone: both ends
        # stand flowed. The first render flows nothing —
        # standing state is not an update.
        def firing_feed():
            return live_shaped_feed()

        def fresh_firing(now):
            return {
                "type": "trigger.fired", "event_id": "flow-fire-1",
                "occurred_at": now, "provenance": "reported",
                "ingress": "postgres",
                "refs": {"trigger": "postgres-notify",
                         "outcome": "delivered"},
                "summary": "Postgres notices: a journal entry "
                           "raised its notice."}

        def flow_facts(page) -> dict:
            return page.evaluate("""() => {
              const g = id => document.querySelector(
                '#tree [data-node="' + id + '"]');
              const pulses = [...document.querySelectorAll(
                '#tree .flowpulse')].map(d => d.className);
              const rings = document.querySelectorAll(
                '#tree .flowring').length;
              const flowed = id => {
                const n = g(id);
                return n ? n.classList.contains('flowed')
                  : null;
              };
              return { pulses, rings,
                notify: flowed('trigger:postgres-notify'),
                listener: flowed('trigger:staffing-listener') };
            }""")

        holder = {"feed": firing_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            facts = flow_facts(page)
            self.assertEqual(facts["pulses"], [],
                             "the first render flows nothing")
            self.assertFalse(facts["listener"])
            # The default load: the fresh firing travels,
            # no switch touched.
            now = int(time.time())
            feed = firing_feed()
            feed["events"].append(fresh_firing(now))
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .flowpulse').length === 1",
                timeout=15000)
            facts = flow_facts(page)
            self.assertEqual(facts["pulses"], ["flowpulse firing"])
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"trigger:staffing-listener\"]')"
                ".classList.contains('flowed')",
                timeout=15000)
            facts = flow_facts(page)
            self.assertTrue(facts["listener"],
                            "the consumer stands flowed as "
                            "the firing lands")
            # The mark is state the render re-applies: a
            # further render inside the hold does not wipe
            # it — the state life rebuilds the scene as
            # patches land, and the form must stand for its
            # hold there too.
            page.evaluate("load()")
            facts = flow_facts(page)
            self.assertTrue(facts["listener"],
                            "the flowed form survives a "
                            "re-render inside its hold")
        finally:
            page.close()

        # Stilled by the switch's one act: no pulse
        # stands, and the firing reads from the points'
        # states alone.
        holder = {"feed": firing_feed()}
        page = self._open(holder)
        try:
            self._stand_full_set(page)
            page.click("#settingsbtn")
            page.uncheck("#animswitch")
            now = int(time.time())
            feed = firing_feed()
            feed["events"].append(fresh_firing(now))
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"trigger:staffing-listener\"]')"
                ".classList.contains('flowed')",
                timeout=15000)
            facts = flow_facts(page)
            self.assertEqual(facts["pulses"], [],
                             "stilled, nothing travels")
            self.assertTrue(facts["notify"],
                            "the firing point stands flowed")
            self.assertTrue(facts["listener"],
                            "the consumer stands flowed")
        finally:
            page.close()

    def test_a_merge_travels_from_the_webhook_to_its_worker(self):
        # The flow layer's merge act (GR #1345): a PR's
        # merge travels from the repo's webhook point to
        # the worker holding the PR, in the scene's merged
        # colour, and the worker takes the flowed-merge
        # form as it lands — the item closing in the scene.
        def merge_feed():
            now = int(time.time())
            events = [
                _worker("GameRight", "w-merge", "GameRight#1200",
                        now - 900),
                {"type": "pr opened", "occurred_at": now - 600,
                 "repo": "ViraXVespa/GameRight",
                 "worker": "w-merge",
                 "refs": {"pr": 1450},
                 "summary": "ViraXVespa/GameRight#1450 PR "
                            "opened: The flow specimen (#1200)"},
            ]
            events.sort(key=lambda e: e["occurred_at"])
            return {"events": events, "served_at": now,
                    "viewers": 1}

        holder = {"feed": merge_feed()}
        page = self._open(holder)
        try:
            page.click("#settingsbtn")
            page.check("#animswitch")
            now = int(time.time())
            feed = merge_feed()
            feed["events"].append({
                "type": "pr merged", "event_id": "flow-merge-1",
                "occurred_at": now,
                "repo": "ViraXVespa/GameRight",
                "refs": {"pr": 1450},
                "summary": "ViraXVespa/GameRight#1450 PR "
                           "merged: The flow specimen (#1200)"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .flowpulse.merge').length === 1",
                timeout=15000)
            page.wait_for_function(
                "document.querySelector("
                "'#tree [data-node=\"worker:GameRight|w-merge\"]')"
                ".classList.contains('flowed-merge')",
                timeout=15000)
            facts = page.evaluate("""() => {
              const g = document.querySelector(
                '#tree [data-node="worker:GameRight|w-merge"]');
              const halo = g.querySelector('.halo');
              return { stroke: getComputedStyle(halo).stroke,
                flowed: g.classList.contains('flowed') };
            }""")
            self.assertTrue(facts["flowed"],
                            "the worker stands flowed as the "
                            "merge lands")
        finally:
            page.close()
