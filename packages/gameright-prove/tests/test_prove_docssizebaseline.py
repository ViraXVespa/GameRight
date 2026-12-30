from provekit import *  # noqa: F401,F403
from provekit import DocsSizeTestsBase  # noqa: E402,F401

class DocsSizeTests(DocsSizeTestsBase):
    def test_shrunk_doc_is_stale_until_the_baseline_is_resaved(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        write(self.root, "docs/guide.md", "x" * 12_500)
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["stale"], 1)
        self._save_docs_baseline()
        self.assertEqual(
            docs_size(self.root, tiers=self.TIERS).status, "PASS"
        )

    def test_resave_carries_an_entry_note_forward(self):
        # Issue #463: the size-baseline writer shares the cap
        # writer's round trip — a re-save must carry the user's
        # own keys (a "note", any extra annotation) forward,
        # updating only the measured "bytes".
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(
            self.root,
            "design/docs-baseline.json",
            json.dumps(
                [
                    {
                        "path": "docs/guide.md",
                        "bytes": 12_000,
                        "note": "release-check: allow",
                        "owner": "docs",
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        # The re-save raises the entry (12000 -> 13000), so under
        # #472 it lands only with the raise allowance; the
        # allowance's record rides the entry it authorises.
        self._save_docs_baseline(
            allow_raise=("the guide grew on purpose", "#472")
        )
        records = json.loads(
            (self.root / "design/docs-baseline.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(
            records,
            [
                {
                    "path": "docs/guide.md",
                    "bytes": 13_000,
                    "note": "release-check: allow",
                    "owner": "docs",
                    "raises": [
                        {
                            "from": 12_000,
                            "to": 13_000,
                            "reason": "the guide grew on purpose",
                            "issue": "#472",
                        }
                    ],
                }
            ],
        )

    def test_resave_preserves_an_unchanged_entrys_form(self):
        # Issue #562: the size writer shares the cap writer's
        # form preservation — an entry the re-save does not
        # change keeps its standing text byte for byte, here a
        # single-line entry standing in an expanded file,
        # while the entry the save does change is re-rendered.
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(self.root, "docs/other.md", "x" * 13_500)
        noted = (
            '{"path": "docs/other.md", "bytes": 13500, '
            '"note": "release-check: allow"}'
        )
        write(
            self.root,
            "design/docs-baseline.json",
            "[\n"
            "  {\n"
            '    "path": "docs/guide.md",\n'
            '    "bytes": 14000\n'
            "  },\n"
            f"  {noted}\n"
            "]\n",
        )
        self._save_docs_baseline()
        text = (self.root / "design/docs-baseline.json").read_text(
            encoding="utf-8"
        )
        self.assertIn(f"  {noted}\n", text)
        records = {r["path"]: r for r in json.loads(text)}
        self.assertEqual(records["docs/guide.md"]["bytes"], 13_000)
        self.assertEqual(records["docs/other.md"]["bytes"], 13_500)
        self.assertEqual(
            records["docs/other.md"]["note"], "release-check: allow"
        )

    def test_unchanged_docs_resave_rewrites_the_file_as_itself(self):
        # Issue #562: with nothing to change, the re-save is
        # the identity — the file comes back byte for byte,
        # single-line entries and all.
        write(self.root, "docs/guide.md", "x" * 13_000)
        before = '[\n  {"path": "docs/guide.md", "bytes": 13000}\n]\n'
        write(self.root, "design/docs-baseline.json", before)
        self._save_docs_baseline()
        self.assertEqual(
            (self.root / "design/docs-baseline.json").read_text(
                encoding="utf-8"
            ),
            before,
        )

    def test_resave_refuses_a_raise_bare(self):
        # Issue #472: the docs-size writer shares the never-up
        # enforcement — a bare re-save that would raise the
        # recorded entry is refused and writes nothing.
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(
            self.root,
            "design/docs-baseline.json",
            json.dumps(
                [{"path": "docs/guide.md", "bytes": 12_000}], indent=2
            )
            + "\n",
        )
        before = (self.root / "design/docs-baseline.json").read_text(
            encoding="utf-8"
        )
        found = docs_size(
            self.root,
            tiers=self.TIERS,
            save_baseline="design/docs-baseline.json",
        )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "docs/guide.md" in line and "12000 -> 13000" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertEqual(
            (self.root / "design/docs-baseline.json").read_text(
                encoding="utf-8"
            ),
            before,
        )

    def test_flat_sweep_never_ratchets(self):
        # The baseline belongs to the tier judgement: the flat
        # sweep stays the long-standing INFO listing even with a
        # baseline file standing in the tree.
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(
            self.root,
            "design/docs-baseline.json",
            '[{"path": "docs/guide.md", "bytes": 13000}]\n',
        )
        found = docs_size(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertNotIn("baseline", found.fields)

    def test_malformed_docs_baseline_fails_plainly(self):
        write(self.root, "docs/guide.md", "x" * 13_000)
        write(self.root, "design/docs-baseline.json", "{broken\n")
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")


class DocsSizeChangeBaseTests(DocsSizeTestsBase):
    """Issue #2841: the docs-size change form. The movement —
    grown and stale alike — is measurement, the weekly
    consolidation act's working list; the one failure the
    form carries is the claims' form. The bare form keeps
    the chain's verdict whole."""
    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)
    def _base_with_a_doc(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, "docs/guide.md", "x" * 13_000)
        self._save_docs_baseline()
        self._commit_all("a standing doc, baselined")
    def test_growth_and_staleness_are_measurement_in_the_change_form(self):
        self._base_with_a_doc()
        write(self.root, "docs/guide.md", "x" * 13_500)
        found = docs_size(self.root, tiers=self.TIERS, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields.get("unbaselined"), 1)
        self.assertTrue(
            any(line.startswith("GREW") for line in found.lines),
            found.lines,
        )
        write(self.root, "docs/guide.md", "x" * 12_500)
        found = docs_size(self.root, tiers=self.TIERS, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields.get("stale"), 1)
        # The same tree in the bare form: the chain's verdict
        # stands as it stands today.
        found = docs_size(self.root, tiers=self.TIERS)
        self.assertEqual(found.status, "FAIL", found.lines)
    def test_a_malformed_claim_fails_the_change_form(self):
        self._base_with_a_doc()
        write(self.root, "docs/guide.md", "x" * 13_500)
        write(
            self.root,
            "design/docs-baseline.json",
            json.dumps(
                [
                    {
                        "path": "docs/guide.md",
                        "bytes": 13_500,
                        "raises": [
                            {
                                "from": 13_000,
                                "to": 13_500,
                                "reason": "",
                                "issue": "#2841",
                            }
                        ],
                    }
                ],
                indent=2,
            )
            + "\n",
        )
        found = docs_size(self.root, tiers=self.TIERS, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        # Two claims'-form problems, both in the records the
        # change itself carries: the record states no reason,
        # and the rise it was meant to cover stands uncovered.
        self.assertEqual(found.fields.get("change_claim_problems"), 2)
        self.assertTrue(
            any("cannot stand" in line for line in found.lines),
            found.lines,
        )

class DocsSaveReadBackTests(DocsSizeTestsBase):
    """Issue #2550, the read-back half in the docs
    writer's form: a save whose written baseline cannot
    be read back does not report success — the docs save
    stage dropped the loader's problem exactly as the
    file-cap stage did."""

    def test_a_docs_save_whose_read_back_fails_does_not_report_success(self):
        import unittest.mock

        write(self.root, "docs/guide.md", "x" * 13_000)
        with unittest.mock.patch(
            "gameright.prove.docssizerun.stage3._load_size_baseline",
            return_value=(None, None, "specimen read-back problem"),
        ):
            found = docs_size(
                self.root,
                tiers=self.TIERS,
                save_baseline="design/docs-baseline.json",
            )
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "size-baseline-unreadable")
        self.assertTrue(
            any("could not be read back" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(
                "specimen read-back problem" in line
                for line in found.lines
            ),
            found.lines,
        )
