from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapBaselineTestsBase  # noqa: E402,F401

class FileCapBaselineTests(FileCapBaselineTestsBase):
    def test_no_baseline_file_is_the_longstanding_behaviour(self):
        sized(self.root, "src/big.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("baseline", found.fields)

    def test_saved_baseline_acquits_the_standing_debt(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        # The debt is still listed and counted — the baseline
        # acquits the verdict, never the report.
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["unbaselined"], 0)
        self.assertEqual(found.fields["stale"], 0)
        self.assertTrue(
            any(line.startswith("OVER\t") and "src/big.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_new_over_file_fails_as_new_debt(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        sized(self.root, "src/new.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["baselined"], 1)
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertTrue(
            any(line.startswith("NEW\t") and "src/new.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_grown_baselined_file_fails(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        sized(self.root, "src/big.py", 6_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unbaselined"], 1)
        self.assertTrue(
            any(line.startswith("GREW\t") and "src/big.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_shrunk_entry_is_stale_until_the_baseline_is_resaved(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        sized(self.root, "src/big.py", 500)  # still over the 100 cap
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self.assertTrue(
            any(line.startswith("STALE\t") and "src/big.py" in line
                for line in found.lines),
            found.lines,
        )
        # Re-saving banks the shrink; then the smaller debt stands.
        self._save()
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_vanished_entry_is_stale(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        (self.root / "src/big.py").unlink()
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)

    def test_malformed_baseline_fails_plainly(self):
        sized(self.root, "src/big.py", 5_000)
        write(self.root, "design/file-cap-baseline.json", "not json\n")
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")



    def test_saved_baseline_acquits_the_standing_dupe(self):
        # Issue #338: the baseline records dupes too — a
        # {"dupe", "paths"} record beside the size records.
        self._dupe_tree()
        saved = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json"
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(saved.fields["dupes_baselined"], 1)
        records = json.loads(
            (self.root / "design/file-cap-baseline.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIn(
            {"dupe": "same.py", "paths": ["src/a/same.py", "src/b/same.py"]},
            records,
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        # The dupe is still listed and counted — the baseline
        # acquits the verdict, never the report.
        self.assertEqual(found.fields["dupes"], 1)
        self.assertEqual(found.fields["dupes_baselined"], 1)
        self.assertEqual(found.fields["dupes_unbaselined"], 0)
        self.assertEqual(found.fields["dupes_stale"], 0)

    def test_saved_baseline_acquits_over_cap_dupes_on_both_halves(self):
        write(self.root, "design/routes.yaml", self.DUPE_ROUTES)
        sized(self.root, "src/a/same.py", 5_000)
        sized(self.root, "src/b/same.py", 5_000)
        saved = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json"
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(saved.fields["baselined"], 2)
        self.assertEqual(saved.fields["dupes_baselined"], 1)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["over"], 2)
        self.assertEqual(found.fields["dupes"], 1)
        self.assertEqual(found.fields["baselined"], 2)
        self.assertEqual(found.fields["dupes_baselined"], 1)

    def test_new_dupe_fails_as_new_debt(self):
        self._dupe_tree()
        self._save()
        sized(self.root, "src/a/other.py", 50)
        sized(self.root, "src/b/other.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_baselined"], 1)
        self.assertEqual(found.fields["dupes_unbaselined"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-NEW\t") and "other.py" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_baselined_dupe_with_more_paths_fails_as_grown(self):
        self._dupe_tree()
        self._save()
        sized(self.root, "src/c/same.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_unbaselined"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-GREW\t") and "same.py" in line
                for line in found.lines
            ),
            found.lines,
        )
