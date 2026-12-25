"""Tests for the diff-semantic prove checks (issue #546).

Each detector is pinned both ways over a throwaway git repo:
a change set exhibiting the class fails with the class named
and the evidence cited; the neighbouring clean change passes.
The umbrella tests pin the selection and the ruleset behaviour:
the checks run under the default (no-ruleset) selection, a
declared ruleset names their classes in the run's
failed_classes, disabling and the allow confession both stand
the drift verdict down, and an allow list on a check that has
none is refused as an unusable ruleset.
"""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from gameright.prove.diffprove import prove_diff
from gameright.prove.diffsemantics import diff_claim, diff_drift, diff_stale


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


class DiffRepoTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, ".gitignore", "__pycache__/\n")

    def commit(self) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")


class DiffDriftTests(DiffRepoTests):
    def _lib_and_user(self) -> None:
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
        self.commit()

    def test_removed_function_still_called_fails(self):
        self._lib_and_user()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        found = diff_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("DRIFT")
                and "helper_token" in line
                and "user_mod.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_root_changelog_naming_a_removed_function_is_history(self):
        self._lib_and_user()
        write(self.root, "CHANGELOG.md", "- helper_token was the old entry point.\n")
        write(
            self.root,
            "user_mod.py",
            "import lib_mod\n\n\nVALUE = lib_mod.keep_me()\n",
        )
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        self.assertEqual(diff_drift(self.root).status, "PASS")

    def test_removed_function_named_nowhere_passes(self):
        self._lib_and_user()
        write(
            self.root,
            "user_mod.py",
            "import lib_mod\n\n\nVALUE = lib_mod.keep_me()\n",
        )
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        self.assertEqual(diff_drift(self.root).status, "PASS")

    def test_moved_function_is_not_removed(self):
        self._lib_and_user()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        write(self.root, "lib_b.py", "def helper_token():\n    return 1\n")
        self.assertEqual(diff_drift(self.root).status, "PASS")

    def test_range_form_judges_the_committed_diff(self):
        self._lib_and_user()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "remove helper_token")
        found = diff_drift(self.root, range_spec="HEAD~1...HEAD")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("helper_token" in line for line in found.lines),
            found.lines,
        )

    def test_binary_addition_in_range_is_judged_not_raised(self):
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        self.commit()
        blob = self.root / "assets" / "blob.bin"
        blob.parent.mkdir(parents=True, exist_ok=True)
        blob.write_bytes(b"\x00\xa4\xff\x10not utf-8 text")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "add binary asset")
        found = diff_drift(self.root, range_spec="HEAD~1...HEAD")
        self.assertEqual(found.status, "PASS")

    def test_allow_pair_stands_the_hit_down(self):
        self._lib_and_user()
        write(self.root, "lib_mod.py", "def keep_me():\n    return 2\n")
        found = diff_drift(
            self.root, allow=("user_mod.py|helper_token",)
        )
        self.assertEqual(found.status, "PASS")

    def test_deleted_path_still_named_fails(self):
        write(self.root, "data/thing_data.json", "{}\n")
        write(
            self.root,
            "guide.md",
            "The data lives in data/thing_data.json today.\n",
        )
        self.commit()
        (self.root / "data/thing_data.json").unlink()
        found = diff_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("DRIFT") and "thing_data.json" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_relative_link_to_the_moved_file_is_not_drift(self):
        write(self.root, "samples/guide_page.md", "# Guide\n")
        write(self.root, "state/README.md", "# State\n")
        self.commit()
        (self.root / "state/samples").mkdir(parents=True)
        (self.root / "samples/guide_page.md").rename(
            self.root / "state/samples/guide_page.md"
        )
        write(
            self.root,
            "state/README.md",
            "# State\n\nSee [samples/guide_page.md](samples/guide_page.md).\n",
        )
        found = diff_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_relative_mention_that_resolves_to_nothing_fails(self):
        write(self.root, "samples/guide_page.md", "# Guide\n")
        write(self.root, "notes/README.md", "# Notes\n")
        self.commit()
        (self.root / "samples/guide_page.md").unlink()
        write(self.root, "state/samples/guide_page.md", "# Guide\n")
        write(
            self.root,
            "notes/README.md",
            "# Notes\n\nSee [samples/guide_page.md](samples/guide_page.md).\n",
        )
        found = diff_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("DRIFT") and "notes/README.md" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_an_untracked_generated_output_is_not_a_removal(self):
        # Issue #1747: a declared generated surface's output
        # the change set untracks changed form — committed
        # copy to materialized instance — and the tree goes
        # on naming it because the machinery goes on
        # producing it. The registry surface is the witness:
        # its catalogue deleted, its name standing in a
        # surviving file, and the read passes; a neighbouring
        # non-surface deletion in the same tree still fails
        # (test_deleted_path_still_named_fails).
        write(self.root, "generated/catalog.md", "# Command catalog\n")
        write(self.root, "generated/mcp_tools.json", "{}\n")
        write(
            self.root,
            "packages/gameright-core/src/gameright/core/generate/__init__.py",
            "# gen\n",
        )
        write(
            self.root,
            "guide.md",
            "The catalogue stands at generated/mcp_tools.json today.\n",
        )
        self.commit()
        (self.root / "generated/mcp_tools.json").unlink()
        found = diff_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_removed_json_key_still_named_fails(self):
        write(
            self.root,
            "data/config_data.json",
            '{\n  "alpha_key": 1,\n  "beta_key": 2\n}\n',
        )
        write(
            self.root,
            "reader_mod.py",
            'CONFIG = "data/config_data.json"\nKEY = "alpha_key"\n',
        )
        self.commit()
        write(self.root, "data/config_data.json", '{\n  "beta_key": 2\n}\n')
        found = diff_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("DRIFT") and "alpha_key" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_removed_flag_still_named_fails(self):
        write(
            self.root,
            "tool_mod.py",
            "import argparse\n\n"
            "P = argparse.ArgumentParser()\n"
            'P.add_argument("--old-flag")\n'
            'P.add_argument("--keep-flag")\n',
        )
        write(
            self.root,
            "tools.md",
            "Run tool_mod.py with --old-flag for the old way.\n",
        )
        self.commit()
        write(
            self.root,
            "tool_mod.py",
            "import argparse\n\n"
            "P = argparse.ArgumentParser()\n"
            'P.add_argument("--keep-flag")\n',
        )
        found = diff_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("DRIFT") and "--old-flag" in line
                for line in found.lines
            ),
            found.lines,
        )


class DiffClaimTests(DiffRepoTests):
    def _two_modules(self) -> None:
        write(self.root, "claim_alpha.py", "VALUE = 1\n")
        write(self.root, "claim_beta.py", "VALUE = 2\n")
        self.commit()

    def test_new_comment_naming_untouched_module_fails(self):
        self._two_modules()
        write(
            self.root,
            "claim_alpha.py",
            "# see claim_beta for the other half\nVALUE = 1\n",
        )
        found = diff_claim(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("CLAIM") and "claim_beta" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_new_comment_naming_a_touched_module_passes(self):
        self._two_modules()
        write(
            self.root,
            "claim_alpha.py",
            "# see claim_beta for the other half\nVALUE = 1\n",
        )
        write(self.root, "claim_beta.py", "VALUE = 3\n")
        self.assertEqual(diff_claim(self.root).status, "PASS")

    def test_new_code_line_naming_a_module_passes(self):
        self._two_modules()
        write(
            self.root,
            "claim_alpha.py",
            "import claim_beta\n\nVALUE = claim_beta.VALUE\n",
        )
        self.assertEqual(diff_claim(self.root).status, "PASS")


class DiffStaleTests(DiffRepoTests):
    def _tool_and_doc(self) -> None:
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "guide.md",
            "stale_tool.py does the thing.\n"
            "It keeps zeta_token handling for the road.\n",
        )
        self.commit()

    def test_untouched_dependent_repeating_new_token_fails(self):
        self._tool_and_doc()
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("STALE") and "guide.md" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_dependent_without_the_token_passes(self):
        self._tool_and_doc()
        write(
            self.root,
            "guide.md",
            "stale_tool.py does the thing.\nIt keeps the road swept.\n",
        )
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "doc")
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        self.assertEqual(diff_stale(self.root).status, "PASS")

    def test_touched_dependent_is_not_reported(self):
        self._tool_and_doc()
        write(
            self.root,
            "stale_tool.py",
            '"""Does the thing with zeta_token handling."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "guide.md",
            "stale_tool.py does the thing.\n"
            "It keeps zeta_token handling for the road, updated.\n",
        )
        self.assertEqual(diff_stale(self.root).status, "PASS")

    def test_a_baseline_record_quoting_the_token_is_not_a_dependent(self):
        # Issue #1873's specimen, in GR #1802's shape: the
        # owner's docstring gains a token; a standing
        # baseline resolve record quotes that token in its
        # raise reason — the ratchet's own record, not
        # prose standing for a reader. The leg runs clean.
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "state/baseline-records/docs-baseline/"
            "domainwrite.py--aaaa.json",
            '{\n  "baseline": "design/docs-baseline.json",\n'
            '  "kind": "resolve",\n'
            '  "entry": {"path": "domainwrite.py", "raises": '
            '[{"reason": "the row_stamp stamp column"}]}\n}\n',
        )
        self.commit()
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows, row_stamp stamped."""\n'
            "\nVALUE = 1\n",
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_prose_dependent_repeating_the_token_still_fails(self):
        # The boundary exempts the machinery record, not
        # prose: a guide repeating the token the owner's
        # docstring gained still fires (issue #1873's
        # second acceptance leg).
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows."""\n\nVALUE = 1\n',
        )
        write(
            self.root,
            "state/baseline-records/docs-baseline/"
            "domainwrite.py--aaaa.json",
            '{\n  "baseline": "design/docs-baseline.json",\n'
            '  "kind": "resolve",\n'
            '  "entry": {"path": "domainwrite.py", "raises": '
            '[{"reason": "the row_stamp stamp column"}]}\n}\n',
        )
        write(
            self.root,
            "guide.md",
            "domainwrite.py writes the rows.\n"
            "Its row_stamp stamp is carried on every row.\n",
        )
        self.commit()
        write(
            self.root,
            "domainwrite.py",
            '"""Writes the domain rows, row_stamp stamped."""\n'
            "\nVALUE = 1\n",
        )
        found = diff_stale(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("STALE") and "guide.md" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertFalse(
            any("baseline-records" in line for line in found.lines),
            found.lines,
        )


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
