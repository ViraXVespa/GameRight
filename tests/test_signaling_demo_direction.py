"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoDirectionTests(SignalingPageFixture):
    def test_direction_rides_the_answers_texts_member(self):
        # Direction carrying (GR #3212, statement 118):
        # the answer's texts member, beside the state —
        # present only while a livestream period stands
        # open, carrying the Author's words at or after
        # the period's start. The page reads it; it
        # asks for nothing.
        page = self._page()
        self.assertIn("const texts = DOC.texts;", page)
        self.assertIn("Array.isArray(texts)", page)
        self.assertIn("On the livestream — the Author's ", page)

    def test_no_member_no_strip(self):
        # Off means absent: no member, no strip, no
        # placeholder — the strip hides and empties, and
        # the floor's livestream line hides with it.
        page = self._page()
        self.assertIn("strip.hidden = true;", page)
        self.assertIn('strip.innerHTML = "";', page)
        self.assertIn('$("livetag").hidden = true;', page)

    def test_no_livestream_control_stands_on_the_page(self):
        # GR #1449's discipline, whole: no button, no
        # parameter, no settings switch, no stored state
        # — nothing on the page turns a livestream on or
        # off, and nothing on the page writes the
        # periods record.
        page = self._page()
        self.assertNotIn("URLSearchParams", page)
        self.assertNotIn("location.search", page)
        self.assertNotIn("localStorage", page)
        self.assertNotIn("sessionStorage", page)
        self.assertNotIn("/livestream", page)
        self.assertNotIn("livestream_mode", page)
        settings = page.split("function panelSettings()")[1] \
            .split("function wireSettings")[0]
        self.assertNotIn("livestream", settings)

    def test_direction_is_never_collected_into_a_list(self):
        # The Author's words stand in the strip and
        # nowhere else: they are not collected into the
        # flow, the notices, or any panel's list.
        page = self._page()
        self.assertEqual(page.count("DOC.texts"), 1)
        self.assertNotIn("texts", page.split("function panelTriggers()")[1]
                         .split("function wireTriggers")[0])
