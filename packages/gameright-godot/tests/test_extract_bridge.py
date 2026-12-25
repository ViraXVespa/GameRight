from __future__ import annotations
from extractkit import *  # noqa: F401,F403
import unittest
from gameright.godot.prove import extract_check
from extractkit import ExtractTree


class ExtractBridge(ExtractTree):
    def test_no_key_refused_before_anything(self):
        found = extract_check(self.root, owner="scripts/owner.gd")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-key")

    def test_negative_limit_refused(self):
        found = extract_check(
            self.root, key=self.near["key"], owner="scripts/owner.gd", limit=-1
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")

    def test_zero_limit_refused(self):
        found = extract_check(
            self.root, key=self.near["key"], owner="scripts/owner.gd", limit=0
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "zero-limit")

    def test_missing_root_is_the_house_info(self):
        # _missing_root's shape, shared with dupes/unused: INFO and
        # "nothing was searched", not a verdict on the proposal.
        found = extract_check(
            self.root / "gone", key=self.near["key"], owner="scripts/owner.gd"
        )
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any("Root not found" in line for line in found.lines))

    def test_bridge_pass_matches_kit_fields(self):
        found = extract_check(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["key"], self.near["key"])
        self.assertEqual(found.fields["limit"], 10_000)


if __name__ == "__main__":
    unittest.main()
