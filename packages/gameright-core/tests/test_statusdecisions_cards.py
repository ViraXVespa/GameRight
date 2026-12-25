from statusdecisionskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, mcp, statusdecisions, statuspacket
from gameright.core.statusdecisions import (
    parse_register,
    parse_stamp,
    run_cards,
    run_decisions_check,
    run_lag_check,
)
from statusdecisionskit import ISSUE_PATH, NOW, SOUND, SOUND_GH, fake_gh, write_tree


class CardTests(unittest.TestCase):
    def cards(self, text, issues, gh=SOUND_GH):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        write_tree(root, {"open-decisions.md": text})
        with mock.patch.object(statusdecisions.fetch, "_gh_json", gh):
            found, summary = run_cards(
                root / "open-decisions.md", issues, now=NOW, root=root
            )
        tmp.cleanup()
        return found, summary

    def test_a_card_whose_undecided_claim_is_falsified(self):
        # The 2026-12-11 re-ask, pinned: the register
        # records the ruling, its citation resolves,
        # and the card may not be presented as open.
        found, summary = self.cards(SOUND, ["acme/widgets#9"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "already-decided")
        self.assertTrue(
            any("ALREADY DECIDED" in line for line in found.lines)
        )

    def test_a_genuinely_undecided_card_passes(self):
        gh = fake_gh(
            {
                "repos/acme/widgets/issues/77": {
                    "state": "open",
                    "body": "A fresh question.",
                }
            }
        )
        found, summary = self.cards(SOUND, ["acme/widgets#77"], gh=gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(summary["worst"], "undecided")

    def test_a_claimed_ruling_that_does_not_resolve_is_unverified(self):
        text = (
            "## Decided 2026-12-12\n\n"
            "- **The widget question (acme/widgets#9).** "
            "Ruled 2026-12-12 — the record stands at "
            "https://github.com/acme/widgets/issues/9"
            "#issuecomment-42424242.\n"
        )
        found, summary = self.cards(text, ["acme/widgets#9"], gh=fake_gh({}))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "unverified")

    def test_a_card_for_a_closed_issue_is_already_decided(self):
        gh = fake_gh({ISSUE_PATH: {"state": "closed", "body": "Done."}})
        found, summary = self.cards(
            "# Register\n\n## Open\n", ["acme/widgets#9"], gh=gh
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "already-decided")

    def test_a_card_already_open_on_the_register_is_not_new(self):
        text = (
            "## Open\n\n"
            "- **acme/widgets#9 — the widget question.** "
            "Opened 2026-12-10; awaiting a ruling.\n"
        )
        found, summary = self.cards(text, ["acme/widgets#9"])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(summary["worst"], "registered-open")

    def test_a_bare_card_is_refused(self):
        found, summary = self.cards(SOUND, ["#9"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(summary["worst"], "unverified")
