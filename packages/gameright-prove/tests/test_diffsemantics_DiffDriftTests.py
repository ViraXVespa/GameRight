from __future__ import annotations
from diffsemanticskit import *  # noqa: F401,F403
from gameright.prove.diffsemantics import diff_claim, diff_drift, diff_stale
from diffsemanticskit import DiffRepoTests, git, write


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

    def test_allow_entries_own_text_is_not_drift(self):
        # Issue #2019's specimen, in the standing rules
        # file's shape: the diff-drift allow list itself
        # names the removed path — its entries are the
        # confession's own text, and the judge does not
        # indict its own exemptions. The pairs passed are
        # the ones the ruleset carries; no pair confesses
        # the rules file itself.
        write(self.root, "benchmarks/results/SUMMARY.md", "# Summary\n")
        write(
            self.root,
            "design/prove_rules.yaml",
            "checks:\n  diff-drift:\n    allow:\n"
            '      - "CHANGELOG.md|SUMMARY.md"\n'
            '      - "state/benchmarks/README.md|SUMMARY.md"\n',
        )
        self.commit()
        (self.root / "benchmarks/results/SUMMARY.md").unlink()
        found = diff_drift(
            self.root,
            allow=(
                "CHANGELOG.md|SUMMARY.md",
                "state/benchmarks/README.md|SUMMARY.md",
            ),
        )
        self.assertEqual(found.status, "PASS", found.lines)

    def test_rules_file_prose_naming_the_symbol_still_fails(self):
        # The boundary: prose in the rules file naming the
        # removed path outside an allow entry is a survivor
        # naming like any other — only the entries
        # themselves stand down.
        write(self.root, "benchmarks/results/SUMMARY.md", "# Summary\n")
        write(
            self.root,
            "design/prove_rules.yaml",
            "# The old SUMMARY.md report stood here once.\n"
            "checks:\n  diff-drift:\n    allow:\n"
            '      - "CHANGELOG.md|SUMMARY.md"\n',
        )
        self.commit()
        (self.root / "benchmarks/results/SUMMARY.md").unlink()
        found = diff_drift(
            self.root, allow=("CHANGELOG.md|SUMMARY.md",)
        )
        self.assertEqual(found.status, "FAIL")
        hits = [line for line in found.lines if line.startswith("DRIFT")]
        self.assertEqual(len(hits), 1, found.lines)
        self.assertIn("prove_rules.yaml:1", hits[0])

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

    def test_mass_deletion_named_nowhere_passes(self):
        for i in range(300):
            write(
                self.root,
                f"state/records/population-{i:04d}-record.json",
                "{}\n",
            )
        write(self.root, "guide.md", "# Guide\n")
        self.commit()
        for path in (self.root / "state" / "records").glob("*.json"):
            path.unlink()
        found = diff_drift(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_mass_deletion_with_one_surviving_naming_fails(self):
        for i in range(300):
            write(
                self.root,
                f"state/records/population-{i:04d}-record.json",
                "{}\n",
            )
        write(
            self.root,
            "guide.md",
            "One record stands apart: "
            "state/records/population-0142-record.json\n",
        )
        self.commit()
        for path in (self.root / "state" / "records").glob("*.json"):
            path.unlink()
        found = diff_drift(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any(
                line.startswith("DRIFT")
                and "population-0142-record.json" in line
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
        # Judged under issue #1811: the registry surface's
        # committed outputs are now the catalogue and the job
        # index; the witness here stays the unversioned
        # instance, whose standing that change did not move.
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

    def test_a_surface_output_renamed_to_its_source_is_not_a_removal(self):
        # Issue #2126: the split form — a declared surface's
        # output renamed to its authored source (the code
        # map's form: the render's path becomes the source's
        # sibling, the render standing at the old path when
        # published). The gone is a rename gone, whose owner
        # is the new path; the exemption judges the removed
        # path itself, so the rename of a surface output to
        # its source is not a removal, and the tree goes on
        # naming the output's path because the machinery
        # goes on producing it there.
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
        write(
            self.root,
            "notes.md",
            "Regenerate mcp_tools.json nightly.\n",
        )
        self.commit()
        (self.root / "generated/mcp_tools.json").rename(
            self.root / "generated/mcp_tools_source.json"
        )
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "split the output to its source")
        found = diff_drift(self.root, range_spec="HEAD~1...HEAD")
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
