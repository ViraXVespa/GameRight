from statusdecisionskit import *  # noqa: F401,F403
import unittest
from statusdecisionskit import COMMENTS_PATH, ISSUE_PATH, defects_of, fake_gh, run_register


class OpenEntryTests(unittest.TestCase):
    def test_an_open_entry_over_a_decided_subject_is_already_decided(self):
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n\n"
            "## Decided 2026-12-12\n\n"
            "- **The widget question (acme/widgets#9).** "
            'Ruled 2026-12-12 (Vira): "Ship it."\n'
        )
        found, section = run_register(text)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["already-decided"])

    def test_an_open_entry_over_a_closed_issue_is_stale(self):
        gh = fake_gh({ISSUE_PATH: {"state": "closed", "body": "Done."}})
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, section = run_register(text, gh=gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(defects_of(section), ["stale-decided"])

    def test_thread_movement_is_a_note_not_a_defect(self):
        gh = fake_gh(
            {
                ISSUE_PATH: {"state": "open", "body": "The question."},
                COMMENTS_PATH: [
                    {
                        "body": "Any news on this?",
                        "created_at": "2026-12-12T00:00:00Z",
                    }
                ],
            }
        )
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, section = run_register(text, gh=gh)
        self.assertEqual(found.status, "PASS")
        notes = [
            note["kind"]
            for entry in section["entries"]
            for note in entry["notes"]
        ]
        self.assertEqual(notes, ["thread-moved"])

    def test_an_open_entry_whose_issue_cannot_be_read_is_unverified(self):
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, section = run_register(text, gh=fake_gh({}))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
