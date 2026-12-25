from dockit import *  # noqa: F401,F403
from gameright.doc import docio
from gameright.doc.patch import build_patch
from dockit import CRLF_DOC, DOC, PatchCase


class WriteTests(PatchCase):
    def test_write_creates_file_and_parents(self):
        found = build_patch(self.root, "write", {"file": "design/deep/new.md", "text": "# New\n"})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(self.read("design/deep/new.md"), b"# New\n")

    def test_write_bom_flag(self):
        build_patch(self.root, "write", {"file": "design/b.md", "text": "x\n", "bom": True})
        self.assertTrue(self.read("design/b.md").startswith(b"\xef\xbb\xbf"))

    def test_write_append(self):
        self.write("design/a.md", DOC)
        build_patch(self.root, "write", {"file": "design/a.md", "text": "tail\n", "append": True})
        self.assertTrue(self.read("design/a.md").decode().endswith("tail\n"))

    def test_write_refuses_empty_body(self):
        found = build_patch(self.root, "write", {"file": "design/a.md", "text": "  \n"})
        self.assertEqual(found.status, "FAIL")
        self.assertFalse((self.root / "design/a.md").exists())

    def test_write_refuses_escape_and_git(self):
        for target in ("../evil.md", "design/../../evil.md", ".git/config"):
            found = build_patch(self.root, "write", {"file": target, "text": "nope\n"})
            self.assertEqual(found.status, "FAIL", target)
        self.assertFalse((self.root.parent / "evil.md").exists())

    def test_write_b64(self):
        import base64

        body = base64.b64encode("# Via b64\n".encode()).decode()
        found = build_patch(self.root, "write", {"file": "design/b.md", "b64": body})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(self.read("design/b.md"), b"# Via b64\n")

    def test_write_bad_b64_refuses(self):
        found = build_patch(self.root, "write", {"file": "design/b.md", "b64": "!!!"})
        self.assertEqual(found.status, "FAIL")

    def test_write_through_a_file_fails_plainly(self):
        # Round-12 audit F1 (sweep): every doc writer funnels
        # through docio.write_text, whose mkdir was the same
        # unguarded shape as the named writers — a destination
        # through an existing file died as a raw traceback.
        self.write("design/blocker", "a file, not a folder\n")
        found = build_patch(
            self.root, "write",
            {"file": "design/blocker/new.md", "text": "# New\n"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("cannot write", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))
        self.assertFalse((self.root / "design" / "blocker" / "new.md").exists())

    def test_docio_write_text_raises_plain_words(self):
        # Round-12 audit F1, the shared helper: an uncreatable
        # destination raises docio.WriteError naming the path and
        # the OS reason, not a raw OSError.
        blocker = self.root / "blocker"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        with self.assertRaises(docio.WriteError) as caught:
            docio.write_text(blocker / "x.md", "hi\n")
        self.assertIn("cannot write", str(caught.exception))


class ReplaceFileTests(PatchCase):
    def setUp(self):
        super().setUp()
        self.write("design/a.md", CRLF_DOC)

    def test_rewrites_keeping_crlf_and_counts(self):
        found = self.patch("replace-file", text="one\ntwo\nthree\n")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["added"], 3)
        data = self.read("design/a.md")
        self.assertIn(b"two\r\n", data)

    def test_refuses_missing_file(self):
        found = build_patch(self.root, "replace-file", {"file": "design/nope.md", "text": "x\n"})
        self.assertEqual(found.status, "FAIL")

    def test_refuses_empty_body_and_writes_nothing(self):
        before = self.read("design/a.md")
        found = self.patch("replace-file", text="")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/a.md"), before)


class SafetyGuardTests(PatchCase):
    def test_python_syntax_break_refused(self):
        self.write("design/tool.py", "def ok():\n    return 1\n")
        before = self.read("design/tool.py")
        found = build_patch(
            self.root, "replace",
            {"file": "design/tool.py", "old": "return 1", "new": "return ("},
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("broken", found.lines[0])
        self.assertEqual(self.read("design/tool.py"), before)

    def test_python_future_import_guard(self):
        self.write("design/tool.py", '"""Doc."""\n\nfrom __future__ import annotations\n\nX = 1\n')
        before = self.read("design/tool.py")
        found = build_patch(
            self.root, "replace",
            {"file": "design/tool.py", "old": '"""Doc."""', "new": '"""Doc."""\n\nY = 2'},
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/tool.py"), before)

    def test_gd_text_gets_tabs(self):
        self.write("design/s.gd", "func f():\n    pass\n")
        build_patch(
            self.root, "replace",
            {"file": "design/s.gd", "old": "pass", "new": "pass\n    return"},
        )
        self.assertIn("\treturn", self.read("design/s.gd").decode())
