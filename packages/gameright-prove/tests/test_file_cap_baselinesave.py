from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapBaselineTestsBase  # noqa: E402,F401

class FileCapBaselineTests(FileCapBaselineTestsBase):
    def test_shrunk_dupe_is_stale_until_the_baseline_is_resaved(self):
        self._dupe_tree()
        self._save()
        (self.root / "src/b/same.py").unlink()
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes_stale"], 1)
        self.assertTrue(
            any(
                line.startswith("DUPE-STALE\t") and "same.py" in line
                for line in found.lines
            ),
            found.lines,
        )
        # Re-saving banks the shrink; then the tree stands clean.
        self._save()
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_malformed_dupe_record_fails_plainly(self):
        sized(self.root, "src/big.py", 5_000)
        write(
            self.root,
            "design/file-cap-baseline.json",
            '[{"dupe": "x.py", "paths": "notalist"}]\n',
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")

    # -- a re-save carries the user's own keys forward (issue #463) --


    def test_resave_carries_an_entry_note_forward(self):
        # The DepthDriver failure this fixes: a baseline entry
        # annotated {"note": "release-check: allow"} lost the
        # note on every re-save (DD PRs #1625/#1632/#1634 each
        # hand-reverted the loss). The baseline is the user's
        # committed record, not the writer's schema.
        sized(self.root, "src/media.py", 5_000)
        write(
            self.root,
            "design/file-cap-baseline.json",
            json.dumps(
                [
                    {
                        "path": "src/media.py",
                        "bytes": 5_000,
                        "note": "release-check: allow",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        self._save()
        self.assertEqual(
            self._records(),
            [
                {
                    "path": "src/media.py",
                    "bytes": 5_000,
                    "note": "release-check: allow",
                }
            ],
        )
        # And the annotated baseline still judges as it did.
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_resave_carries_arbitrary_extra_keys_and_updates_only_bytes(self):
        sized(self.root, "src/big.py", 5_000)
        write(
            self.root,
            "design/file-cap-baseline.json",
            json.dumps(
                [
                    {
                        "path": "src/big.py",
                        "bytes": 4_000,
                        "ticket": "DD-680",
                        "owner": "smoke",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        # The re-save raises the entry (4000 -> 5000), so under
        # #472 it lands only with the raise allowance; the
        # allowance's record rides the entry it authorises.
        self._save(allow_raise=("the file grew on purpose", "#472"))
        (record,) = self._records()
        self.assertEqual(
            record,
            {
                "path": "src/big.py",
                "bytes": 5_000,
                "ticket": "DD-680",
                "owner": "smoke",
                "raises": [
                    {
                        "from": 4_000,
                        "to": 5_000,
                        "reason": "the file grew on purpose",
                        "issue": "#472",
                    }
                ],
            },
        )
        # The carried keys keep their standing order, so an
        # entry the re-save does not otherwise touch serializes
        # exactly as the user committed it.
        self.assertEqual(
            list(record), ["path", "bytes", "ticket", "owner", "raises"]
        )

    def test_resave_leaves_an_untouched_baseline_byte_identical(self):
        sized(self.root, "src/big.py", 5_000)
        sized(self.root, "src/media.py", 6_000)
        text = (
            json.dumps(
                [
                    {"path": "src/big.py", "bytes": 5_000},
                    {
                        "path": "src/media.py",
                        "bytes": 6_000,
                        "note": "release-check: allow",
                    },
                ],
                indent=2,
            )
            + "\n"
        )
        write(self.root, "design/file-cap-baseline.json", text)
        self._save()
        self.assertEqual(
            (self.root / "design/file-cap-baseline.json").read_text(
                encoding="utf-8"
            ),
            text,
        )

    def test_resave_carries_a_dupe_records_note_forward(self):
        self._dupe_tree()
        write(
            self.root,
            "design/file-cap-baseline.json",
            json.dumps(
                [
                    {
                        "dupe": "same.py",
                        "paths": ["src/a/same.py", "src/b/same.py"],
                        "note": "one module, two homes on purpose",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        self._save()
        self.assertEqual(
            self._records(),
            [
                {
                    "dupe": "same.py",
                    "paths": ["src/a/same.py", "src/b/same.py"],
                    "note": "one module, two homes on purpose",
                }
            ],
        )

    def test_sliced_run_does_not_consult_the_baseline(self):
        sized(self.root, "src/big.py", 5_000)
        self._save()
        found = file_cap(self.root, type_name="python")
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("baselined", found.fields)
        self.assertTrue(
            any("was not consulted" in line for line in found.lines),
            found.lines,
        )
