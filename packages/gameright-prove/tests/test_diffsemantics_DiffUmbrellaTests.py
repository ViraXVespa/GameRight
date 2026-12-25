from __future__ import annotations
from diffsemanticskit import *  # noqa: F401,F403
import unittest
from gameright.prove.diffprove import prove_diff
from diffsemanticskit import DiffRepoTests, write


class DiffUmbrellaTests(DiffRepoTests):
    def _drift_repo(self, ruleset: str | None) -> None:
        write(
            self.root,
            "lib_mod.py",
            "def helper_token():\n    return 1\n\n\ndef keep_me():\n    return 2\n",
        )
        write(
            self.root,
            "user_mod.py",
            "import lib_mod\n\n\nVALUE = lib_mod.helper_token()\n",
        )
        if ruleset is not None:
            write(self.root, "design/prove_rules.yaml", ruleset)
        self.commit()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")

    def test_no_ruleset_runs_the_detectors_by_default(self):
        self._drift_repo(None)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("check diff-drift: FAIL")
                for line in found.lines
            ),
            found.lines,
        )

    def test_ruleset_names_the_failed_class(self):
        self._drift_repo("checks:\n  selftests:\n    enabled: false\n")
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("failed_classes"), ["drift"])
        self.assertTrue(
            any("check diff-drift: FAIL (drift)" in line for line in found.lines),
            found.lines,
        )

    def test_ruleset_can_disable_diff_drift(self):
        self._drift_repo(
            "checks:\n"
            "  selftests:\n"
            "    enabled: false\n"
            "  diff-drift:\n"
            "    enabled: false\n"
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS")

    def test_ruleset_allow_stands_the_drift_down(self):
        self._drift_repo(
            "checks:\n"
            "  selftests:\n"
            "    enabled: false\n"
            "  diff-drift:\n"
            '    allow: ["user_mod.py|helper_token"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS")

    def test_block_allow_keeps_the_release_marker_and_stands_drift(self):
        # Issue #1254: the marker stays on the line; the pair registers.
        rules = (
            "checks:\n  selftests:\n    enabled: false\n  diff-drift:\n    allow:\n"
            '      - "user_mod.py|helper_token"  # release-check: allow (deliberate)\n'
        )
        self._drift_repo(rules)
        raw = (self.root / "design/prove_rules.yaml").read_text(encoding="utf-8")
        self.assertIn("release-check: allow", raw)
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_allow_on_a_check_without_one_refuses_the_ruleset(self):
        self._drift_repo(
            "checks:\n"
            "  catalogs:\n"
            '    allow: ["user_mod.py|helper_token"]\n'
        )
        found = prove_diff(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "prove-rules-unusable")


if __name__ == "__main__":
    unittest.main()
