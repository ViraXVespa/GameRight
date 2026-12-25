from statusissuesortkit import *  # noqa: F401,F403
import unittest
from gameright.core import statusissuesort as sort_mod
from statusissuesortkit import CFG, FakeGh, record, tables


class EventTests(unittest.TestCase):
    def sorter_for(self, issues):
        gh = FakeGh(issues)
        return gh, sort_mod.IssueSort(gh, CFG, tables())

    def test_issue_opened_is_sorted(self):
        gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        event = {"action": "opened",
                 "issue": {"number": 1, "user": {"type": "User"}}}
        self.assertEqual(
            sorter.handle_event("issues", event)[1],
            "row-labelled+desk-defaulted",
        )

    def test_bot_comment_is_ignored(self):
        _gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        event = {
            "action": "created",
            "comment": {"user": {"type": "Bot"}},
            "issue": {"number": 1, "user": {"type": "User"}},
        }
        self.assertEqual(
            sorter.handle_event("issue_comment", event)[1], "ignored (bot)"
        )

    def test_pull_request_comment_is_ignored(self):
        _gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        event = {
            "action": "created",
            "comment": {"user": {"type": "User"}},
            "issue": {"number": 1, "pull_request": {},
                      "user": {"type": "User"}},
        }
        self.assertEqual(
            sorter.handle_event("issue_comment", event)[1],
            "ignored (pull request)",
        )

    def test_closed_issue_is_ignored(self):
        gh, sorter = self.sorter_for([record(1, "Row (predicted): smoke")])
        gh.issues[1]["state"] = "closed"
        event = {"action": "opened",
                 "issue": {"number": 1, "user": {"type": "User"}}}
        self.assertEqual(
            sorter.handle_event("issues", event)[1], "ignored (closed)"
        )

    def test_comment_carrying_a_record_sorts(self):
        gh, sorter = self.sorter_for(
            [record(1, "Filed bare.", labels=["desk:hq"],
                    comments=["Row (predicted): catalog"])]
        )
        event = {
            "action": "created",
            "comment": {"user": {"type": "User"}},
            "issue": {"number": 1, "user": {"type": "User"}},
        }
        self.assertEqual(
            sorter.handle_event("issue_comment", event)[1], "row-labelled"
        )
        self.assertIn("row:catalog", gh.issues[1]["labels"])
