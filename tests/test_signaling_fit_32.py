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


class SignalingFit32Tests(SignalingFitFixture):
    def test_quiet_boards_and_triggers_dim_and_return(self):
        # GR #1470 at 720x1600 device px. An inactive board
        # and a quiet trigger take the stale desk's dim
        # form. A staged work item and a staged firing
        # stand the node full and redraw its connection.
        now = int(time.time())
        holder = {"feed": {"events": [
            _worker("GameRight", "w-busy", "GameRight#1470",
                    now - 30),
            {"type": "trigger.fired", "event_id": "warden-old",
             "occurred_at": now - 8000, "ingress": "warden",
             "refs": {"trigger": "warden", "outcome": "delivered"},
             "summary": "warden fired"}],
            "served_at": now, "viewers": 1}}
        page = self._open(holder, width=360, height=800, dsf=2)
        try:
            self._stand_full_set(page)

            def quiet_facts():
                return page.evaluate("""() => {
                  const read = id => {
                    const g = document.querySelector(
                      '[data-node="' + id + '"]');
                    if (!g) return null;
                    return { quiet: g.getAttribute('data-quiet'),
                      stale: g.classList.contains('stale') };
                  };
                  const edge = id => {
                    const e = document.getElementById(id);
                    return e ? e.getAttribute('class') : null;
                  };
                  return {
                    marketing: read('desk:Marketing'),
                    game: read('desk:GameRight'),
                    warden: read('trigger:warden'),
                    marketingEdge: edge('edge-desk-Marketing'),
                    wardenEdge: edge('edge-trigger-warden')
                  };
                }""")

            before = quiet_facts()
            self.assertEqual(before["marketing"]["quiet"], "1")
            self.assertTrue(before["marketing"]["stale"])
            self.assertIsNone(before["game"]["quiet"])
            self.assertFalse(before["game"]["stale"])
            self.assertEqual(before["warden"]["quiet"], "1")
            self.assertIn("quiet", before["marketingEdge"])
            self.assertIn("quiet", before["wardenEdge"])
            holder["feed"] = {"events": [
                _worker("GameRight", "w-busy", "GameRight#1470",
                        now - 30),
                _worker("Marketing", "w-back", "GameRight#1470",
                        now),
                {"type": "trigger.fired", "event_id": "warden-old",
                 "occurred_at": now - 8000, "ingress": "warden",
                 "refs": {"trigger": "warden",
                          "outcome": "delivered"},
                 "summary": "warden fired"},
                {"type": "trigger.fired", "event_id": "warden-new",
                 "occurred_at": now, "ingress": "warden",
                 "refs": {"trigger": "warden",
                          "outcome": "delivered"},
                 "summary": "warden fired again"}],
                "served_at": now, "viewers": 1}
            page.evaluate("load()")
            page.wait_for_function(
                """() => {
                  const g = document.querySelector(
                    '[data-node="desk:Marketing"]');
                  return g && !g.getAttribute('data-quiet');
                }""",
                timeout=15000)
            after = quiet_facts()
            self.assertIsNone(after["marketing"]["quiet"])
            self.assertFalse(after["marketing"]["stale"])
            self.assertIsNone(after["warden"]["quiet"])
            self.assertNotIn("quiet", after["marketingEdge"])
            self.assertNotIn("quiet", after["wardenEdge"])
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="desk:Marketing"]'))
            self.assertIsNotNone(page.query_selector(
                '#tree [data-node="trigger:warden"]'))
        finally:
            page.close()

    def test_a_facepalm_renders_only_while_livestream_is_on(self):
        # GR #1488: livestream mode carries the marker as
        # part of that mode. No trigger node stands for it.
        now = int(time.time())
        feed = directed_feed()
        feed["events"] = [
            e for e in feed["events"]
            if e["type"] != "principal.directed"]
        feed["events"].append({
            "type": "principal.facepalm", "event_id": "fp-old",
            "occurred_at": now - 120, "sub_contact": "GameRight",
            "refs": {"chat": "chat-gr", "message": "msg-old",
                     "form": "reaction"},
            "summary": "The Author facepalm in GameRight"})
        holder = {"feed": feed}
        page = self._open(holder, url="http://signaling.test/")
        try:
            page.evaluate("() => { liveOn = true; liveSince = 0; }")
            fresh = {
                "type": "principal.facepalm", "event_id": "fp-fresh",
                "occurred_at": now, "sub_contact": "GameRight",
                "refs": {"chat": "chat-gr", "message": "msg-fresh",
                         "form": "reaction"},
                "summary": "The Author facepalm in GameRight"}
            feed["events"].append(fresh)
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_selector("#tree .traveler.facepalm",
                                   timeout=15000)
            facts = page.evaluate("""() => ({
              facepalms: document.querySelectorAll(
                '#tree .traveler.facepalm').length,
              trigger: document.querySelector(
                '[data-node="trigger:author-facepalm"]')
            })""")
            self.assertEqual(facts["facepalms"], 1)
            self.assertIsNone(facts["trigger"])
        finally:
            page.close()
