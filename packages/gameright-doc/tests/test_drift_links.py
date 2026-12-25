from driftkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from driftkit import DriftCase, _declare, _write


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
