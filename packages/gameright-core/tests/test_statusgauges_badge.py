from statusgaugeskit import *  # noqa: F401,F403
import json
import unittest
from unittest import mock
from gameright.core import definitions, found, mcp, statusgauges, statuspacket, statustool
from gameright.core.statusgauges import (
    checkout_state,
    compute_section,
    gauge_entry,
    parse_badge,
    run_gauges_check,
    section_lines,
)
from statusgaugeskit import BADGE_AGREE, BADGE_SHA, BLOB_SHA, FakeGh, NOW, REMOTE_SHA, make_git_checkout, make_tree


class BadgeParseTests(unittest.TestCase):
    def test_the_render_shape_parses(self):
        badge, defect = parse_badge(BADGE_AGREE)
        self.assertEqual(defect, "")
        self.assertEqual(
            badge, {"done": 2, "total": 3, "percent": 67}
        )

    def test_non_json_is_a_defect(self):
        badge, defect = parse_badge("not json")
        self.assertIsNone(badge)
        self.assertIn("not JSON", defect)

    def test_a_missing_message_is_a_defect(self):
        badge, defect = parse_badge(json.dumps({"label": "roadmap"}))
        self.assertIsNone(badge)
        self.assertIn("no message", defect)

    def test_an_off_shape_message_is_a_defect(self):
        badge, defect = parse_badge(
            json.dumps({"message": "halfway there"})
        )
        self.assertIsNone(badge)
        self.assertIn("not the render's", defect)


class GaugeEntryTests(unittest.TestCase):
    ROADMAP_SECTION = {
        "done": 2, "total": 3, "percent": 67,
        "github": {"ref": "main", "sha": BLOB_SHA},
    }

    def test_agreement(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION,
            {"done": 2, "total": 3, "percent": 67, "sha": BADGE_SHA},
            "read", "",
        )
        self.assertEqual(entry["verdict"], "agree")
        self.assertEqual(entry["badge"]["sha"], BADGE_SHA)
        self.assertEqual(
            entry["packet_source"], "github main@1a8e1eddb513"
        )

    def test_a_forced_divergence_names_both_figures(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION,
            {"done": 1, "total": 3, "percent": 33},
            "read", "",
        )
        self.assertEqual(entry["verdict"], "diverged")
        (line,) = [
            line for line in section_lines(
                compute_section([entry], [], NOW)
            )
            if "figures disagree" in line
        ]
        self.assertIn("2 of 3 done (67%)", line)
        self.assertIn("1 of 3 done (33%)", line)
        self.assertIn("github main@1a8e1eddb513", line)

    def test_an_absent_badge_is_unmeasured_with_its_reason(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION, None, "absent", ""
        )
        self.assertEqual(entry["verdict"], "unmeasured")
        self.assertIn("no committed roadmap-badge.json", entry["reason"])
        self.assertNotIn("badge", entry)

    def test_a_failed_badge_read_is_unmeasured_with_its_reason(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION, None, "failed",
            "the GitHub read of roadmap-badge.json failed",
        )
        self.assertEqual(entry["verdict"], "unmeasured")
        self.assertIn("failed", entry["reason"])


class CheckoutStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)

    def test_a_missing_path_is_named_missing(self):
        entry = checkout_state(
            self.root, "acme/widgets", "nope", ("main", REMOTE_SHA, "")
        )
        self.assertEqual(entry["state"], "missing")
        self.assertTrue(entry["path"].endswith("nope"))

    def test_a_plain_folder_is_unversioned(self):
        (self.root / "plain").mkdir()
        entry = checkout_state(
            self.root, "acme/widgets", "plain", ("main", REMOTE_SHA, "")
        )
        self.assertEqual(entry["state"], "unversioned")

    def test_a_current_checkout(self):
        path, head = make_git_checkout(self.root)
        entry = checkout_state(
            self.root, "acme/widgets", str(path), ("main", head, "")
        )
        self.assertEqual(entry["state"], "current")
        self.assertEqual(entry["head"], head)

    def test_a_behind_checkout_is_measured(self):
        path, head = make_git_checkout(self.root)
        api = {
            f"repos/acme/widgets/compare/{head}...{REMOTE_SHA}": {
                "ahead_by": 0, "behind_by": 3,
            }
        }
        gh = FakeGh(api=api)
        with mock.patch.object(found, "_gh", gh):
            entry = checkout_state(
                self.root, "acme/widgets", str(path),
                ("main", REMOTE_SHA, ""),
            )
        self.assertEqual(entry["state"], "behind")
        self.assertEqual(entry["behind"], 3)
        (line,) = [
            line for line in section_lines(
                compute_section([], [entry], NOW)
            )
            if "behind" in line
        ]
        self.assertIn("3 commit(s) behind main@", line)
        self.assertIn(str(path), line)

    def test_ahead_and_diverged(self):
        path, head = make_git_checkout(self.root)
        for counts, state in (
            ({"ahead_by": 2, "behind_by": 0}, "ahead"),
            ({"ahead_by": 2, "behind_by": 5}, "diverged"),
        ):
            api = {
                f"repos/acme/widgets/compare/{head}...{REMOTE_SHA}": counts
            }
            with mock.patch.object(found, "_gh", FakeGh(api=api)):
                entry = checkout_state(
                    self.root, "acme/widgets", str(path),
                    ("main", REMOTE_SHA, ""),
                )
            self.assertEqual(entry["state"], state, counts)

    def test_an_unread_remote_leaves_the_state_unmeasured(self):
        path, _head = make_git_checkout(self.root)
        entry = checkout_state(
            self.root, "acme/widgets", str(path),
            (None, None, "GitHub did not name the default branch"),
        )
        self.assertEqual(entry["state"], "unmeasured")
        self.assertIn("default branch", entry["reason"])

    def test_an_unanswered_compare_leaves_the_state_unmeasured(self):
        path, _head = make_git_checkout(self.root)
        with mock.patch.object(found, "_gh", FakeGh(api={})):
            entry = checkout_state(
                self.root, "acme/widgets", str(path),
                ("main", REMOTE_SHA, ""),
            )
        self.assertEqual(entry["state"], "unmeasured")
        self.assertIn("compare", entry["reason"])


class SectionStateTests(unittest.TestCase):
    def test_the_sound_state(self):
        section = compute_section(
            [{"repo": "acme/widgets", "verdict": "agree"}], [], NOW
        )
        self.assertEqual(section["state"], "sound")
        self.assertIn("sound", section_lines(section)[-1])

    def test_divergence_outranks_the_rest(self):
        section = compute_section(
            [
                {"repo": "acme/widgets", "verdict": "diverged",
                 "packet": {"done": 2, "total": 3, "percent": 67},
                 "badge": {"done": 1, "total": 3, "percent": 33}},
                {"repo": "acme/gadgets", "verdict": "unverified",
                 "problem": "no read"},
            ],
            [{"repo": "acme/widgets", "path": "/x", "state": "missing"}],
            NOW,
        )
        self.assertEqual(section["state"], "diverged")

    def test_an_unread_board_is_partial(self):
        section = compute_section(
            [{"repo": "acme/widgets", "verdict": "unverified",
              "problem": "no read"}],
            [], NOW,
        )
        self.assertEqual(section["state"], "partial")

    def test_a_missing_checkout_flags(self):
        section = compute_section(
            [{"repo": "acme/widgets", "verdict": "agree"}],
            [{"repo": "acme/widgets", "path": "/x", "state": "missing"}],
            NOW,
        )
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(section["counts"]["checkouts_flagged"], 1)
        self.assertTrue(
            any("does not exist" in line for line in section_lines(section))
        )
