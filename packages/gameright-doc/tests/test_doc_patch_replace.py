from dockit import *  # noqa: F401,F403
from gameright.doc.patch import build_patch
from dockit import CRLF_DOC, DOC, PatchCase


class ReplaceTests(PatchCase):
    def setUp(self):
        super().setUp()
        self.write("design/a.md", DOC)

    def test_replace_first_occurrence(self):
        found = self.patch("replace", old="hello world", new="hello WDB")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("hello WDB", self.read("design/a.md").decode())

    def test_replace_is_idempotent(self):
        self.patch("replace", old="hello world", new="hello WDB")
        again = self.patch("replace", old="hello world", new="hello WDB")
        self.assertEqual(again.fields["changed"], 0)
        self.assertIn("already applied", again.lines[0])

    def test_replace_miss_refuses_and_writes_nothing(self):
        before = self.read("design/a.md")
        found = self.patch("replace", old="not there", new="replacement-zzz")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("patch miss", found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_replace_missing_file_refuses(self):
        found = build_patch(self.root, "replace", {"file": "design/nope.md", "old": "a", "new": "b"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("does not exist", found.lines[0])

    def test_replace_preserves_crlf(self):
        self.write("design/a.md", CRLF_DOC)
        self.patch("replace", old="hello world", new="hello WDB")
        data = self.read("design/a.md")
        self.assertIn(b"hello WDB\r\n", data)
        self.assertNotIn(b"\n", data.replace(b"\r\n", b""))

    def test_replace_preserves_bom(self):
        self.write("design/a.md", DOC, bom=True)
        self.patch("replace", old="hello world", new="hello WDB")
        self.assertTrue(self.read("design/a.md").startswith(b"\xef\xbb\xbf"))

    def test_replace_with_file_arguments(self):
        self.write("parts/old.txt", "second line\n")
        self.write("parts/new.txt", "SECOND\n")
        found = self.patch("replace", old_file="parts/old.txt", new_file="parts/new.txt")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("SECOND", self.read("design/a.md").decode())

    def test_replace_dry_run_writes_nothing(self):
        before = self.read("design/a.md")
        found = self.patch("replace", old="hello world", new="hello WDB", dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn("would write", found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_inline_newline_escape(self):
        found = self.patch("replace", old="hello world", new="one\\ntwo")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("one\ntwo", self.read("design/a.md").decode())


class EnsureLineTests(PatchCase):
    def setUp(self):
        super().setUp()
        self.write("design/a.md", DOC)

    def test_appends_when_missing(self):
        found = self.patch("ensure-line", line="brand new line")
        self.assertEqual(found.fields["changed"], 1)
        self.assertTrue(self.read("design/a.md").decode().endswith("brand new line\n"))

    def test_skip_when_present(self):
        found = self.patch("ensure-line", line="second line")
        self.assertEqual(found.fields["changed"], 0)

    def test_after_anchor(self):
        self.patch("ensure-line", line="inserted", after="hello world")
        lines = self.read("design/a.md").decode().split("\n")
        self.assertEqual(lines[lines.index("hello world") + 1], "inserted")

    def test_missing_anchor_refuses(self):
        before = self.read("design/a.md")
        found = self.patch("ensure-line", line="x", after="no such anchor")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/a.md"), before)


class SetReadWhenTests(PatchCase):
    def setUp(self):
        super().setUp()
        self.write("design/a.md", DOC)

    def test_sets_the_line(self):
        found = self.patch("set-read-when", value="new text")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("Read when: new text", self.read("design/a.md").decode())

    def test_missing_line_refuses(self):
        self.write("design/a.md", "# Doc\n\nno header line\n")
        found = self.patch("set-read-when", value="x")
        self.assertEqual(found.status, "FAIL")
