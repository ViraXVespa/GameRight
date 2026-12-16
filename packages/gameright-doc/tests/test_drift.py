"""Doc drift tests: the four restatement kinds (value, set, copy,
links), the anti-vacuity rules (a source that states nothing, a
class with too few homes), declaration refusals, degradation when
nothing is declared, and CLI dispatch as `gameright doc drift`."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.doc.drift import build_drift


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _declare(root: Path, body: str) -> None:
    _write(root, "design/drift.toml", body)


VALUE_AGREE = """
[[class]]
name = "starter types"
kind = "value"
[[class.source]]
count = "types/*.yaml"
owner = true
[[class.source]]
file = "README.md"
pattern = "(\\\\d+) starter types"
"""

SET_AGREE = """
[[class]]
name = "event kinds"
kind = "set"
[[class.source]]
file = "code.py"
pattern = "report\\\\(\\"([a-z_]+)\\""
[[class.source]]
file = "docs/EVENTS.md"
pattern = "^- `([a-z_]+)`"
section = "## What is sent"
"""


class DriftCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def build(self):
        return build_drift(self.root)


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


class TestLinks(DriftCase):
    def _tree(self, target: str) -> None:
        _write(self.root, "docs/guide.md", f"See [the other doc]({target}).\n")
        _write(self.root, "docs/other.md", "# other\n")
        _declare(self.root, """
[[class]]
name = "doc links"
kind = "links"
files = ["docs/*.md"]
""")

    def test_resolving_link_passes(self):
        self._tree("other.md")
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)

    def test_broken_link_fails_naming_home_and_target(self):
        self._tree("gone.md")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("docs/guide.md:1", text)
        self.assertIn("docs/gone.md", text)

    def test_absolute_and_anchor_links_are_not_judged(self):
        self._tree("https://example.com/x.md")
        _write(self.root, "docs/guide.md",
               "See [site](https://example.com/x.md) and [top](#top).\n")
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["statements"], 0)


class TestDeclarations(DriftCase):
    def test_one_home_value_class_is_refused(self):
        _write(self.root, "a.md", "Version 1.\n")
        _declare(self.root, """
[[class]]
name = "version"
kind = "value"
[[class.source]]
file = "a.md"
pattern = "Version (\\\\d+)"
""")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("at least two" in line for line in found.lines))

    def test_unknown_kind_is_refused(self):
        _declare(self.root, """
[[class]]
name = "mystery"
kind = "vibes"
""")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("not one of" in line for line in found.lines))

    def test_pattern_without_a_group_is_refused(self):
        _write(self.root, "a.md", "Version 1.\n")
        _write(self.root, "b.md", "Version 1.\n")
        _declare(self.root, """
[[class]]
name = "version"
kind = "value"
[[class.source]]
file = "a.md"
pattern = "Version \\\\d+"
[[class.source]]
file = "b.md"
pattern = "Version \\\\d+"
""")
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("captures no group" in line for line in found.lines))


class TestDispatch(unittest.TestCase):
    def test_cli_dispatch_doc_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, "design/drift.toml", """
[[class]]
name = "shipped checks"
kind = "copy"
files = ["a.yaml", "b.yaml"]
""")
            (root / "a.yaml").write_bytes(b"x\n")
            (root / "b.yaml").write_bytes(b"x\n")
            import io
            stream = io.StringIO()
            code = cli.main(
                ["doc", "drift", "--root", str(root)],
                stream=stream,
                log_root=root / "wdb-logs",
            )
            self.assertEqual(code, 0, stream.getvalue())
            self.assertTrue(
                stream.getvalue().splitlines()[-1].startswith("RESULT PASS"))


if __name__ == "__main__":
    unittest.main()
