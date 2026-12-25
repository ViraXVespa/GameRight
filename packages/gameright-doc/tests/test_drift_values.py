from driftkit import *  # noqa: F401,F403
from gameright.doc.drift import build_drift
from driftkit import DriftCase, SET_AGREE, VALUE_AGREE, _declare, _write


class TestDegradation(DriftCase):
    def test_missing_root_is_info(self):
        found = build_drift(self.root / "nope")
        self.assertEqual(found.status, "INFO")

    def test_no_declarations_is_info_not_pass(self):
        found = self.build()
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["classes"], 0)
        self.assertTrue(any("nothing is guarded" in line for line in found.lines))

    def test_unparseable_declarations_fail(self):
        _declare(self.root, "[[class]\nname = ")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("do not parse" in line for line in found.lines))


class TestValue(DriftCase):
    def _tree(self, readme_count: int) -> None:
        for name in ("alpha", "beta", "gamma"):
            _write(self.root, f"types/{name}.yaml", "steps: []\n")
        _write(self.root, "README.md", f"We ship {readme_count} starter types.\n")
        _declare(self.root, VALUE_AGREE)

    def test_agreeing_value_passes(self):
        self._tree(3)
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["drifted"], 0)
        self.assertTrue(any("agree" in line for line in found.lines))

    def test_disagreement_names_both_statements_and_homes(self):
        self._tree(13)
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("'13'", text)
        self.assertIn("'3'", text)
        self.assertIn("README.md:1", text)
        self.assertIn("owner's statement", text)

    def test_source_stating_nothing_fails(self):
        self._tree(3)
        _write(self.root, "README.md", "We ship many starter types.\n")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("states nothing" in line for line in found.lines))

    def test_missing_source_file_fails(self):
        self._tree(3)
        (self.root / "README.md").unlink()
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("is missing" in line for line in found.lines))

    def test_casefold_normalization(self):
        _write(self.root, "a.md", "The lead is Ada.\n")
        _write(self.root, "b.md", "the lead is ADA.\n")
        _declare(self.root, """
[[class]]
name = "lead"
kind = "value"
normalize = "casefold"
[[class.source]]
file = "a.md"
pattern = "lead is (\\\\w+)"
[[class.source]]
file = "b.md"
pattern = "lead is (\\\\w+)"
""")
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)


class TestSet(DriftCase):
    def _tree(self, doc_kinds: list[str]) -> None:
        _write(self.root, "code.py",
               'report("boot")\nreport("save")\nreport("quit")\n')
        body = "## What is sent\n\n" + "".join(f"- `{k}`\n" for k in doc_kinds)
        body += "\n## Elsewhere\n\n- `ignored`\n"
        _write(self.root, "docs/EVENTS.md", body)
        _declare(self.root, SET_AGREE)

    def test_agreeing_sets_pass(self):
        self._tree(["boot", "save", "quit"])
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)

    def test_member_held_by_one_home_is_named_with_both(self):
        self._tree(["boot", "save"])
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("'quit'", text)
        self.assertIn("code.py", text)
        self.assertIn("docs/EVENTS.md", text)

    def test_section_limits_extraction(self):
        # 'ignored' sits outside the declared section and must not
        # enter the doc side's set.
        self._tree(["boot", "save", "quit"])
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)

    def test_missing_section_fails(self):
        self._tree(["boot", "save", "quit"])
        _write(self.root, "docs/EVENTS.md", "## Something else\n\n- `boot`\n")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("no section" in line for line in found.lines))

    def test_glob_source_by_stem(self):
        for name in ("one", "two"):
            _write(self.root, f"notes/{name}.md", "# note\n")
        _write(self.root, "index.md", "Notes: `one`, `two`.\n")
        _declare(self.root, """
[[class]]
name = "notes"
kind = "set"
[[class.source]]
glob = "notes/*.md"
take = "stem"
[[class.source]]
file = "index.md"
pattern = "`([a-z]+)`"
""")
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)


class TestCopy(DriftCase):
    def _tree(self, other: bytes) -> None:
        (self.root / "a.yaml").write_bytes(b"checks: []\n")
        (self.root / "b.yaml").write_bytes(other)
        _declare(self.root, """
[[class]]
name = "shipped checks"
kind = "copy"
files = ["a.yaml", "b.yaml"]
""")

    def test_identical_copy_passes(self):
        self._tree(b"checks: []\n")
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)

    def test_drifted_copy_fails_naming_both_files(self):
        self._tree(b"checks: [x]\n")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("a.yaml", text)
        self.assertIn("b.yaml", text)
        self.assertIn("first difference at byte", text)

    def test_missing_copy_file_fails(self):
        self._tree(b"checks: []\n")
        (self.root / "b.yaml").unlink()
        found = self.build()
        self.assertEqual(found.status, "FAIL")
