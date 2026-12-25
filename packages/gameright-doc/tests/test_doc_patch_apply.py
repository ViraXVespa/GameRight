from dockit import *  # noqa: F401,F403
import json
from pathlib import Path
from gameright.doc.patch import build_patch
from dockit import DOC, PatchCase


class ApplyTests(PatchCase):
    def setUp(self):
        super().setUp()
        self.write("design/a.md", DOC)

    def plan(self, ops) -> Path:
        return self.write("plan.json", json.dumps(ops))

    def test_apply_runs_all_ops(self):
        plan = self.plan([
            {"op": "replace", "file": "design/a.md", "old": "hello world", "new": "hello WDB"},
            {"op": "ensure-line", "file": "design/a.md", "line": "added by plan"},
        ])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 2)
        text = self.read("design/a.md").decode()
        self.assertIn("hello WDB", text)
        self.assertIn("added by plan", text)

    def test_apply_validates_before_writing(self):
        before = self.read("design/a.md")
        plan = self.plan([
            {"op": "replace", "file": "design/a.md", "old": "hello world", "new": "hello WDB"},
            {"op": "replace", "file": "design/missing.md", "old": "a", "new": "b"},
        ])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("plan op 2", found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_apply_unknown_op_refused(self):
        plan = self.plan([{"op": "explode", "file": "design/a.md"}])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("unknown op", found.lines[0])

    def test_apply_bad_json_refused(self):
        self.write("plan.json", "{not json")
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")

    def test_apply_valid_plan_applies_byte_identically(self):
        self.plan([
            {"op": "replace", "file": "design/a.md", "old": "hello world", "new": "hello WDB"},
            {"op": "ensure-line", "file": "design/a.md", "line": "added by plan", "after": None},
        ])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            self.read("design/a.md"),
            (DOC.replace("hello world", "hello WDB") + "added by plan\n").encode(),
        )

    def test_apply_wrong_typed_value_refused_and_writes_nothing(self):
        before = self.read("design/a.md")
        self.plan([
            {"op": "replace", "file": "design/a.md", "old": "hello world", "new": ["y"]},
        ])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("plan op 1 (replace)", found.lines[0])
        self.assertIn('"new" must be a string, got a list', found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_apply_numeric_text_refused_and_file_not_created(self):
        self.plan([{"op": "write", "file": "design/b.md", "text": 7}])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"text" must be a string, got a number', found.lines[0])
        self.assertFalse((self.root / "design" / "b.md").exists())

    def test_apply_bad_op_among_good_ones_writes_nothing(self):
        before = self.read("design/a.md")
        self.plan([
            {"op": "replace", "file": "design/a.md", "old": "hello world", "new": "hello WDB"},
            {"op": "ensure-line", "file": "design/a.md", "line": "added by plan"},
            {"op": "set-read-when", "file": "design/a.md", "value": {"x": 1}},
        ])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("plan op 3 (set-read-when)", found.lines[0])
        self.assertIn('"value" must be a string, got an object', found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_apply_wrong_typed_file_and_after_refused(self):
        before = self.read("design/a.md")
        self.plan([{"op": "replace", "file": 5, "old": "a", "new": "b"}])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"file" must be a string, got a number', found.lines[0])
        self.plan([
            {"op": "ensure-line", "file": "design/a.md", "line": "x", "after": ["second line"]},
        ])
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"after" must be a string, got a list', found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)


class NonUtf8PatchTests(PatchCase):
    """User-supplied text/plan files that are not UTF-8 refuse plainly
    and write nothing (previously a UnicodeDecodeError traceback)."""

    def setUp(self):
        super().setUp()
        self.write("design/a.md", DOC)
        (self.root / "bin.txt").write_bytes(b"\xff\xfe")

    def test_replace_old_file_binary_refused(self):
        before = self.read("design/a.md")
        found = build_patch(
            self.root, "replace",
            {"file": "design/a.md", "old_file": "bin.txt", "new": "x"},
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_write_text_file_binary_refused(self):
        found = build_patch(
            self.root, "write",
            {"file": "design/b.md", "text_file": "bin.txt"},
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        self.assertFalse((self.root / "design" / "b.md").exists())

    def test_apply_plan_binary_refused(self):
        before = self.read("design/a.md")
        (self.root / "plan.json").write_bytes(b"\xff\xfe")
        found = build_patch(self.root, "apply", {"plan": "plan.json"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("plan file plan.json is not readable UTF-8 text", found.lines[0])
        self.assertEqual(self.read("design/a.md"), before)

    def test_replace_old_file_valid_still_works(self):
        self.write("old.txt", "hello world")
        found = build_patch(
            self.root, "replace",
            {"file": "design/a.md", "old_file": "old.txt", "new": "hello WDB"},
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("hello WDB", self.read("design/a.md").decode())
