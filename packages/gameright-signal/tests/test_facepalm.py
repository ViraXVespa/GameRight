"""The facepalm event (issue #1377): the Author's 🤦 as a
journal event — the desk it landed on, the chat and the
message it stands on, and its form — denominated in the
envelope, built by one deriver, and recorded through the
publish route into a journal's read-back.

The form's refusals are the denomination's: a facepalm
naming no desk, carrying no chat or no message, or naming
a form outside the two the marker stands in (a reaction on
a message; the marker in her message's text) is refused in
plain words at every door. Its summary is the deriver's
mechanical statement — never chat text — and its identity
is its source record's: the same marker read twice derives
the same event, and the journal fires it once.
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli  # noqa: E402
from gameright.signal.envelope import FACEPALM_TYPE, Event  # noqa: E402
from gameright.signal.facepalm import facepalm_event  # noqa: E402
from gameright.signal.journal import open_journal  # noqa: E402

CHAT = "09c272fc-b8c7-43f5-ac8f-eb7abafe3686"
MESSAGE = "assistant-msg-01a28eaf-f207-7aa3-8a03-8590ed5574f2"


def _run(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


class FacepalmEventTests(unittest.TestCase):
    def build(self, **overrides):
        fields = dict(
            desk="GameRight", chat=CHAT, message=MESSAGE,
            form="reaction", occurred_at=1000.0, observed_at=1001.0,
            ingress="orchestrator",
        )
        fields.update(overrides)
        return facepalm_event(**fields)

    def test_a_facepalm_event_carries_its_form(self):
        event = self.build()
        assert event.type == FACEPALM_TYPE
        assert event.sub_contact == "GameRight"
        assert event.worker == ""
        assert event.refs == {"chat": CHAT, "message": MESSAGE,
                              "form": "reaction"}
        assert event.line == ""
        assert event.provenance == "observed"
        # The record line is the deriver's mechanical
        # statement, built from the event's own fields —
        # never the chat's text.
        assert event.summary == "The Author 🤦 in GameRight"
        assert event.source_key == \
            f"principal:facepalm:{CHAT}:{MESSAGE}"
        assert Event.from_dict(event.to_dict()) == event

    def test_a_text_marker_names_its_own_message(self):
        event = self.build(form="message", message="her-message-1")
        assert event.refs["form"] == "message"
        assert event.source_key == \
            "principal:facepalm:" + CHAT + ":her-message-1"

    def test_the_same_marker_read_twice_keys_identically(self):
        # The same source record, derived twice by two
        # cycles, is one event: the journal fires it once.
        assert self.build().dedupe_key == self.build().dedupe_key
        assert self.build().event_id == self.build().event_id

    def test_a_facepalm_naming_no_desk_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(desk="")
        assert "names the desk it landed on" in str(caught.exception)

    def test_a_facepalm_naming_no_chat_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(chat="")
        assert "names the chat it landed in" in str(caught.exception)

    def test_a_facepalm_naming_no_message_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(message="")
        assert "names the message it stands on" in str(caught.exception)

    def test_a_facepalm_in_no_standing_form_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.build(form="sticker")
        assert "names its form" in str(caught.exception)


class FacepalmPublishRouteTests(unittest.TestCase):
    """The publish door's specimen: a facepalm recorded
    through the shipped publish command standing in the
    journal's own read-back."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.logs = self.tmp_path / "logs"
        self.journal = self.tmp_path / "journal.db"

    def tearDown(self):
        self._tmpdir.cleanup()

    def publish(self, *args: str) -> tuple[int, str]:
        return _run(["signal", "publish", *args], self.logs)

    def test_a_facepalm_recorded_through_publish_stands_in_the_read_back(self):
        code, out = self.publish(
            "principal.facepalm", "--journal", str(self.journal),
            "--desk", "GameRight", "--chat", CHAT,
            "--message", MESSAGE, "--form", "reaction")
        self.assertEqual(code, 0, out)
        self.assertIn("journaled at seq 1", out)

        journal = open_journal(str(self.journal))
        read = journal.read()
        journal.close()
        assert read.dead_letters == []
        assert len(read.events) == 1
        _seq, event = read.events[0]
        assert event.type == FACEPALM_TYPE
        assert event.sub_contact == "GameRight"
        assert event.refs == {"chat": CHAT, "message": MESSAGE,
                              "form": "reaction"}
        assert event.provenance == "observed"
        assert event.summary == "The Author 🤦 in GameRight"

    def test_the_publish_door_refuses_a_malformed_facepalm_in_plain_words(self):
        code, out = self.publish(
            "principal.facepalm", "--journal", str(self.journal),
            "--desk", "GameRight", "--form", "reaction")
        self.assertNotEqual(code, 0)
        self.assertIn("refused:", out)
        self.assertIn("names the chat it landed in", out)
        journal = open_journal(str(self.journal))
        assert journal.count() == 0
        journal.close()


if __name__ == "__main__":
    unittest.main()
