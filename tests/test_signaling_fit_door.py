"""The signaling fit suite: the owner door, rendered
(its notes stand in tests/signalingfitnotes_a.py)."""
from signalingfitkit import SignalingFitFixture
import signalingfitdocs as docs


class SignalingFitDoorTests(SignalingFitFixture):
    def test_the_signed_out_door_carries_both_flows(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            page.click("#doorbtn")
            page.wait_for_selector("#doorcard:not([hidden])",
                                   timeout=5000)
            text = page.inner_text("#doorcard")
            self.assertIn("The owner door", text)
            self.assertIn("Sign in with GitHub", text)
            self.assertIn("Use a device code instead", text)
            self.assertNotIn("Sign out", text)
        finally:
            page.close()

    def test_the_notes_box_states_its_form_for_a_reader(self):
        holder = {"document": docs.house_document()}
        page = self._open(holder)
        try:
            self._open_panel(page, "work")
            text = page.inner_text("#notesbox")
            self.assertIn("The notes box is the owner's", text)
        finally:
            page.close()

    def test_the_device_flow_completes_to_sign_out_alone(self):
        holder = {"document": docs.house_document(),
                  "device": {"user_code": "WDJB-1234",
                             "verification_uri":
                                 "https://github.com/login/device",
                             "interval": 1, "expires_in": 900}}
        page = self._open(holder)
        try:
            page.click("#doorbtn")
            page.wait_for_selector("#doorcard:not([hidden])",
                                   timeout=5000)
            page.click("#doordevice")
            page.wait_for_selector("#devicecode", timeout=5000)
            self.assertEqual(page.inner_text("#devicecode"),
                             "WDJB-1234")
            page.wait_for_function(
                "document.getElementById('doorcard')"
                ".textContent.includes('Signed in as')",
                timeout=10000)
            card = page.evaluate("""() => {
              const c = document.getElementById('doorcard');
              return { buttons: [...c.querySelectorAll('button')]
                        .map(b => b.textContent),
                       text: c.textContent };
            }""")
            self.assertIn("ViraXVespa", card["text"])
            self.assertEqual(
                sorted(card["buttons"]), ["Close", "Sign out"])
        finally:
            page.close()

    def test_the_signed_in_boot_stands_the_notes_box(self):
        holder = {"document": docs.house_document(),
                  "session": {"owner": "ViraXVespa"},
                  "notes": [{"body": "a standing note",
                             "home_repo": "ViraXVespa/GameRight",
                             "home_issue": 100,
                             "home_kind": "issue",
                             "state": "standing",
                             "homed_ref": None}]}
        page = self._open(holder)
        try:
            self._open_panel(page, "work")
            page.wait_for_selector("#notetext", timeout=5000)
            text = page.inner_text("#notesbox")
            self.assertIn("a standing note", text)
            self.assertIn("ViraXVespa/GameRight #100", text)
            page.fill("#notetext", "a new note for the house")
            page.click("#notedrop")
            page.wait_for_function(
                "document.getElementById('notemsg')"
                ".textContent.includes('stands in the record')",
                timeout=5000)
            self.assertEqual(len(holder["notes_posted"]), 1)
            self.assertIn("a new note for the house",
                          holder["notes_posted"][0])
        finally:
            page.close()
