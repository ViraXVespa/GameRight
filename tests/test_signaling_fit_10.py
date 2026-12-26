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


class SignalingFit10Tests(SignalingFitFixture):
    def test_a_facepalm_stands_nowhere_on_the_page(self):
        # The facepalm kind (#1377) is retired whole
        # (GR #1566): no reader lands it, no deriver builds
        # it, and the page carries no carriage for it in
        # any form — so a facepalm event standing in a feed
        # (the standing journal's record carries its past
        # events, and a feed may carry one still) stands
        # nowhere on the page: not on a cold page, not
        # under the `livestream` parameter (which enables
        # nothing), and not under a stored
        # `signal-livestream` value a browser still holds
        # from the switch's form (the key is inert, read by
        # nothing), fresh or recorded. Where the specimen
        # once judged a gate's discipline, it now judges
        # the retirement's trigger: nothing on the board
        # when the mode is off, and the inert routes
        # (the query, the stored key) still enable
        # nothing. The mode's own carriage is a later
        # specimen.
        def facepalm_feed():
            feed = directed_feed()
            feed["events"] = [
                e for e in feed["events"]
                if e["type"] != "principal.directed"]
            now = int(time.time())
            feed["events"].append({
                "type": "principal.facepalm",
                "event_id": "fp-old", "occurred_at": now - 120,
                "provenance": "observed",
                "ingress": "orchestrator",
                "sub_contact": "GameRight",
                "refs": {"chat": "chat-gr",
                         "message": "msg-old",
                         "form": "reaction"},
                "summary": "The Author 🤦 in GameRight"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            return feed

        def fresh_facepalm(now):
            return {
                "type": "principal.facepalm",
                "event_id": "fp-fresh", "occurred_at": now,
                "provenance": "observed",
                "ingress": "orchestrator",
                "sub_contact": "GameRight",
                "refs": {"chat": "chat-gr",
                         "message": "msg-fresh",
                         "form": "reaction"},
                "summary": "The Author 🤦 in GameRight"}

        def traveller_facts(page) -> dict:
            return page.evaluate("""() => {
              const items = [...document.querySelectorAll(
                '#tree .traveler')];
              return {
                texts: items.map(t => t.textContent),
                facepalms: items.filter(t =>
                  t.classList.contains('facepalm')).length,
                liveOn
              };
            }""")

        holder = {"feed": facepalm_feed()}
        page = self._open(holder, url="http://signaling.test/")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
        finally:
            page.close()

        page = self._open(
            holder, url="http://signaling.test/?livestream=1")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
        finally:
            page.close()

        # The stored key seeded with the switch form's
        # value: the page opens with the mode off all the
        # same, and a fresh marker recorded while the value
        # stands there travels nowhere.
        page = self._open(holder, url="http://signaling.test/")
        try:
            page.evaluate(
                "window.localStorage.setItem("
                "'signal-livestream', 'on')")
            page.reload()
            page.wait_for_selector("#tree [data-node]",
                                   timeout=15000)
            page.wait_for_timeout(700)
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
            now = int(time.time())
            feed = facepalm_feed()
            feed["events"].append(fresh_facepalm(now))
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_timeout(1200)
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["facepalms"], 0)
            self.assertFalse(
                any("🤦" in t for t in facts["texts"]))
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()

    def test_a_direction_travels_through_a_crowded_gather(self):
        # The crowded gather (#1401): in the state life a
        # patch batches everything the journal did while
        # the patch was being computed, so a direction can
        # arrive inside a crowd of ordinary movements. The
        # traveller cap binds the movements; a principal
        # event is not a movement in that traffic and never
        # competes with it for the last six — the Author's
        # word is not dropped by the crowd it arrived in.
        # The specimen judges the direction. A facepalm
        # rides the same cap exemption when livestream
        # mode is on (GR #1488); that carriage is its
        # own specimen.
        holder = {"feed": directed_feed()}
        page = self._open(holder, url="http://signaling.test/")
        try:
            self._stand_full_set(page)
            # No control on the page sets the mode (#1449),
            # so the specimen sets the page's mode state
            # directly: the act judges the traveller layer's
            # cap exemption, not an activation route — the
            # assignment is a specimen act, standing in no
            # shipped surface — and the mode stands on from
            # before every event it judges (liveSince zero),
            # so no settling wait stands between the act and
            # the records.
            page.evaluate("() => { liveOn = true; liveSince = 0; }")
            self.assertTrue(page.evaluate("() => liveOn"))
            now = int(time.time())
            feed = directed_feed()
            feed["events"].append({
                "type": "principal.directed", "event_id": "dir-crowd",
                "occurred_at": now, "sub_contact": "GameRight",
                "refs": {"issue_ref": "GameRight#1082"},
                "line": "Hold the release until the audit lands",
                "line_source": "authored",
                "summary":
                    "The Author directed GameRight at GameRight#1082"})
            for i in range(8):
                feed["events"].append({
                    "type": "worker activity",
                    "event_id": f"crowd-{i}",
                    "occurred_at": now,
                    "sub_contact": "GameRight",
                    "worker": "w-standing",
                    "summary": f"Crowd movement {i} in the same gather"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_function(
                "document.querySelectorAll("
                "'#tree .traveler.direction').length === 1",
                timeout=15000)
            texts = page.evaluate(
                "[...document.querySelectorAll('#tree .traveler')]"
                ".map(t => t.textContent)")
            carried = [t for t in texts
                       if "Hold the release" in t]
            self.assertEqual(len(carried), 1)
            self.assertIn("The Author", carried[0])
        finally:
            page.close()
