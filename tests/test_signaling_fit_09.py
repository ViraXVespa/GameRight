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


class SignalingFit09Tests(SignalingFitFixture):
    def test_no_livestream_control_stands_on_the_page(self):
        holder = {"feed": directed_feed()}

        def traveller_facts(page) -> dict:
            return page.evaluate("""() => {
              const items = [...document.querySelectorAll(
                '#tree .traveler')];
              return {
                texts: items.map(t => t.textContent),
                directions: items.filter(t =>
                  t.classList.contains('direction')).length,
                hasToggle: !!document.getElementById('livetoggle'),
                hasSwitch: !!document.getElementById('liveswitch'),
                settingsSwitch: !!document.querySelector(
                  '#settingspanel #liveswitch'),
                hasAnim: !!document.getElementById('animswitch'),
                hasMoves: !!document.getElementById('moves'),
                stored: window.localStorage.getItem(
                  'signal-livestream'),
                liveOn
              };
            }""")

        # A visitor's page: no livestream control stands
        # anywhere — not in the page's standing chrome (her
        # finding, #1168 — the old dock switch's id stands
        # nowhere) and not in the settings surface (the
        # switch the #1400 cure housed there, the control's
        # third form, removed whole by #1449) — the mode
        # stands off with cold storage, the page writes no
        # stored state of its own, no list stands to carry
        # a direction in (§6.3, #1207), and the direction
        # the journal already carries stands nowhere.
        page = self._open(holder, url="http://signaling.test/")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["hasToggle"])
            self.assertFalse(facts["hasSwitch"])
            self.assertFalse(facts["settingsSwitch"])
            self.assertTrue(facts["hasAnim"])
            self.assertFalse(facts["hasMoves"])
            self.assertIsNone(facts["stored"])
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("rename chain" in t for t in facts["texts"]))
            # The settings surface, opened and read whole:
            # its rows are the animations switch and the
            # depth control — no Livestream row stands
            # among them.
            page.click("#settingsbtn")
            rows = page.evaluate(
                "[...document.querySelectorAll("
                "'#settingspanel .setrow')]"
                ".map(r => r.textContent)")
            self.assertFalse(
                any("Livestream" in r for r in rows))
            self.assertTrue(
                any("Animations" in r for r in rows))
        finally:
            page.close()

        # The parameter enables nothing: the page opened
        # with `livestream` on its URL and cold storage
        # stands exactly as a page without it — mode off,
        # the recorded direction nowhere.
        page = self._open(
            holder, url="http://signaling.test/?livestream=1")
        try:
            facts = traveller_facts(page)
            self.assertFalse(facts["hasToggle"])
            self.assertFalse(facts["hasSwitch"])
            self.assertFalse(facts["hasMoves"])
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("rename chain" in t for t in facts["texts"]))
        finally:
            page.close()

        # The stored key is inert (#1449): a browser still
        # holding the #1400 form's value under
        # `signal-livestream` opens with the mode off —
        # nothing in the page reads the key — and a fresh
        # direction recorded while the value stands there
        # travels nowhere: with no control on the page, no
        # viewing the page serves stands under the mode
        # at all.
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
            self.assertEqual(facts["stored"], "on")
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            now = int(time.time())
            feed = directed_feed()
            feed["events"].append({
                "type": "principal.directed", "event_id": "dir-fresh",
                "occurred_at": now, "sub_contact": "GameRight",
                "refs": {"issue_ref": "GameRight#1082"},
                "line": "Pause the sweep work until the corpus lands",
                "line_source": "authored",
                "summary":
                    "The Author directed GameRight at GameRight#1082"})
            feed["events"].sort(key=lambda e: e["occurred_at"])
            feed["served_at"] = now
            holder["feed"] = feed
            page.evaluate("load()")
            page.wait_for_timeout(1200)
            facts = traveller_facts(page)
            self.assertFalse(facts["liveOn"])
            self.assertEqual(facts["directions"], 0)
            self.assertFalse(
                any("Pause the sweep work" in t
                    for t in facts["texts"]))
            # And the fit still holds: the tree region does
            # not scroll and every node stands inside it.
            fit = self._fit_facts(page)
            self.assertLessEqual(fit["scrollW"], fit["clientW"])
            self.assertLessEqual(fit["scrollH"], fit["clientH"])
            self.assertEqual(fit["outside"], 0)
        finally:
            page.close()
