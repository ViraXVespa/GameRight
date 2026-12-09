"""Doc group tests: patch safety, task lifecycle, tunables rows, CLI dispatch.

The write paths are the point: every refusal case asserts the target
file is byte-for-byte unchanged afterwards — a patch tool that writes
on a refused edit is worse than no patch tool.
"""
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.doc import docio
from gameright.doc.patch import build_patch
from gameright.doc.tasks import build_task
from gameright.doc.tunables import build_tunable

DOC = "# Doc\n\nRead when: old text\n\nhello world\nsecond line\n"
CRLF_DOC = "# Doc\r\n\r\nhello world\r\n"

TUNABLES = (
    "# Tunables\n\n## Camera\n\n"
    "| Key | Live | Note |\n|-----|------|------|\n"
    "| `CAM_PITCH` | -58 | pitch |\n"
    "| `ZOOM_MIN` / `ZOOM_MAX` | 1.0 / 4.0 | zoom |\n\n"
    "## Motion\n\n"
    "| Key | Live | Note |\n|-----|------|------|\n"
    "| `move_speed` | 4.2 | walk |\n"
)
TUNABLES_COMBAT = (
    "# Combat tunables\n\n## Weapons\n\n"
    "| Key | Live | Note |\n|-----|------|------|\n"
    "| `axe_damage` | 12 | axe |\n"
)

TASKS_README = (
    "# Tasks\n\n<!-- tasks:begin -->\n(no open tasks)\n<!-- tasks:end -->\n"
)


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str, *, bom: bool = False) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + data)
        return path

    def read(self, rel: str) -> bytes:
        return (self.root / rel).read_bytes()


class PatchCase(TreeCase):
    def patch(self, action, **opts):
        opts.setdefault("file", "design/a.md")
        return build_patch(self.root, action, opts)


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


class TaskCase(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/tasks/README.md", TASKS_README)

    def task(self, action, **opts):
        return build_task(self.root, action, opts)

    def new_task(self, tid="first-task", **kw):
        opts = {
            "id": tid, "owner": "web", "title": "First task",
            "done_when": "the tests pass", "resume": "read the task file",
        }
        opts.update(kw)
        return self.task("new", **opts)


class TaskTests(TaskCase):
    def test_new_writes_file_and_index(self):
        found = self.new_task()
        self.assertEqual(found.status, "PASS")
        text = self.read("design/tasks/first-task.md").decode()
        self.assertIn("id: first-task", text)
        self.assertIn("status: open", text)
        readme = self.read("design/tasks/README.md").decode()
        self.assertIn("first-task | web | open | First task | -", readme)

    def test_new_with_needs_is_blocked(self):
        self.new_task()
        found = self.new_task("second-task", needs="first-task")
        self.assertEqual(found.status, "PASS")
        self.assertIn("status: blocked", self.read("design/tasks/second-task.md").decode())

    def test_new_rejects_bad_id_duplicate_and_unknown_needs(self):
        self.assertEqual(self.new_task("Bad ID").status, "FAIL")
        self.new_task()
        self.assertEqual(self.new_task().status, "FAIL")
        self.assertEqual(self.new_task("third-task", needs="ghost").status, "FAIL")
        self.assertFalse((self.root / "design/tasks/third-task.md").exists())

    def test_new_requires_owner_title_done_when_resume(self):
        found = self.task("new", id="x-task", owner="web")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("--title", found.lines[0])

    def test_list_and_show(self):
        self.new_task()
        listed = self.task("list")
        self.assertEqual(listed.fields["count"], 1)
        self.assertEqual(self.task("list", owner="bot").fields["count"], 0)
        shown = self.task("show", id="first-task")
        self.assertEqual(shown.status, "PASS")
        self.assertIn("file: design/tasks/first-task.md", shown.lines[-1])
        self.assertEqual(self.task("show", id="ghost").status, "FAIL")

    def test_update_status_needs_and_section(self):
        self.new_task()
        self.new_task("second-task")
        found = self.task("update", id="second-task", needs="first-task", status="blocked")
        self.assertEqual(found.status, "PASS")
        text = self.read("design/tasks/second-task.md").decode()
        self.assertIn("status: blocked", text)
        self.assertIn("needs: first-task", text)
        self.task("update", id="second-task", section="Open questions", body="none yet")
        self.assertIn("## Open questions", self.read("design/tasks/second-task.md").decode())

    def test_update_rejects_self_needs_and_empty_section(self):
        self.new_task()
        self.assertEqual(self.task("update", id="first-task", needs="first-task").status, "FAIL")
        self.assertEqual(self.task("update", id="first-task", section="Notes").status, "FAIL")
        self.assertEqual(self.task("update", id="first-task").status, "FAIL")

    def test_done_deletes_and_unblocks(self):
        self.new_task()
        self.new_task("second-task", needs="first-task")
        found = self.task("done", id="first-task")
        self.assertEqual(found.status, "PASS")
        self.assertFalse((self.root / "design/tasks/first-task.md").exists())
        text = self.read("design/tasks/second-task.md").decode()
        self.assertIn("needs: none", text)
        self.assertIn("status: open", text)
        readme = self.read("design/tasks/README.md").decode()
        self.assertNotIn("first-task", readme)

    def test_done_with_changelog_bullet(self):
        self.new_task()
        self.write("design/changelog/0.2.0.md", "## 0.2.0\n\n- Something else.\n")
        self.task("done", id="first-task", changelog="design/changelog/0.2.0.md")
        entry = self.read("design/changelog/0.2.0.md").decode()
        self.assertIn("- Finished task first-task: First task.", entry)
        self.assertLess(entry.index("Something else"), entry.index("Finished task"))

    def test_done_unknown_task_refused(self):
        self.assertEqual(self.task("done", id="ghost").status, "FAIL")

    def test_done_on_a_plain_notes_file_refuses_and_keeps_it(self):
        # Round-13 audit F4: done deleted any file in design/tasks/
        # named by --id without reading it. A plain notes file is
        # not a task: refuse, and the file stays byte-identical.
        notes = "# Scratch notes\n\nnot a task at all\n"
        self.write("design/tasks/notes.md", notes)
        found = self.task("done", id="notes")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/tasks/notes.md"), notes.encode())

    def test_update_on_a_plain_doc_refuses_and_leaves_it(self):
        # Round-13 audit F4, the mutating half: update stamped
        # "status: active" into a random doc that was not a task.
        doc = "# Some design doc\n\nbody text\n"
        self.write("design/tasks/readme2.md", doc)
        found = self.task("update", id="readme2", status="active")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/tasks/readme2.md"), doc.encode())

    def test_show_on_a_non_task_refuses(self):
        self.write("design/tasks/notes.md", "# Scratch notes\n")
        self.assertEqual(self.task("show", id="notes").status, "FAIL")

    def test_done_on_a_binary_file_refuses_and_keeps_it(self):
        blob = b"\xff\xfe\x00\x01binary"
        (self.root / "design" / "tasks" / "blob.md").write_bytes(blob)
        found = self.task("done", id="blob")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            (self.root / "design" / "tasks" / "blob.md").read_bytes(), blob)

    def test_done_on_a_real_task_still_completes(self):
        # Control for the F4 gate: a genuine task still completes.
        self.new_task()
        found = self.task("done", id="first-task")
        self.assertEqual(found.status, "PASS")
        self.assertFalse((self.root / "design/tasks/first-task.md").exists())

    def test_new_bootstraps_readme_on_a_fresh_tree(self):
        # No design/tasks/ at all: `new` creates the folder, the task
        # file, AND the README index its message claims — and `check`
        # passes on the result (the adopting guide promises this path).
        shutil.rmtree(self.root / "design" / "tasks")
        found = self.new_task()
        self.assertEqual(found.status, "PASS")
        readme = self.root / "design" / "tasks" / "README.md"
        self.assertTrue(readme.is_file())
        text = readme.read_text(encoding="utf-8")
        self.assertIn("<!-- tasks:begin -->", text)
        self.assertIn("first-task | web | open | First task | -", text)
        self.assertEqual(self.task("check").status, "PASS")
        # Completing the only task leaves an empty but valid folder.
        self.assertEqual(self.task("done", id="first-task").status, "PASS")
        self.assertEqual(self.task("check").status, "PASS")

    def test_check_clean_tree(self):
        self.new_task()
        found = self.task("check")
        self.assertEqual(found.status, "PASS")

    def test_check_catches_problems(self):
        self.new_task()
        # Break three rules by hand: misshapen owner, stale index,
        # blocked w/o needs. (Since #163 the owner vocabulary is
        # open — "nobody" would be a valid name here; a name that
        # is not a lowercase kebab name is the broken shape now.)
        path = self.root / "design/tasks/first-task.md"
        text = path.read_text(encoding="utf-8").replace("owner: web", "owner: Web Team")
        path.write_text(text, encoding="utf-8")
        self.write("design/tasks/stuck.md", "# Stuck\n\nid: stuck\nowner: bot\nstatus: blocked\ndone-when: x\n")
        found = self.task("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("owner:", joined)
        self.assertIn("blocked with no", joined)
        self.assertIn("stale", joined)

    def test_new_accepts_the_projects_own_owner(self):
        # Issue #163: the owner vocabulary is the project's, not the
        # tool's — a name from no shipped list is accepted as-is.
        found = self.new_task(owner="library")
        self.assertEqual(found.status, "PASS")
        self.assertIn("owner: library", self.read("design/tasks/first-task.md").decode())
        self.assertEqual(self.task("check").status, "PASS")
        self.assertEqual(self.task("list", owner="library").fields["count"], 1)

    def test_new_refuses_a_misshapen_owner(self):
        for bad in ("Web Team", "Library!", "two words", ""):
            found = self.new_task("bad-owner-task", owner=bad)
            self.assertEqual(found.status, "FAIL", bad)
            self.assertIn("kebab", found.lines[0], bad)
        self.assertFalse((self.root / "design/tasks/bad-owner-task.md").exists())

    def test_legacy_owners_still_pass_undeclared(self):
        # Backwards compat: the demo's three names validate exactly
        # as before in a tree that declares nothing.
        for i, owner in enumerate(("build", "web", "bot")):
            self.assertEqual(self.new_task(f"task-{i}", owner=owner).status, "PASS")
        self.assertEqual(self.task("check").status, "PASS")

    def test_declared_owners_are_enforced(self):
        self.write("design/routes.yaml", "task_owners: [library, docs]\n")
        self.assertEqual(self.new_task(owner="library").status, "PASS")
        refused = self.new_task("other-task", owner="build")
        self.assertEqual(refused.status, "FAIL")
        self.assertIn("library", refused.lines[0])
        self.assertFalse((self.root / "design/tasks/other-task.md").exists())
        # A hand-written file naming an undeclared owner fails check.
        self.write(
            "design/tasks/stray.md",
            "# Stray\n\nid: stray\nowner: build\nstatus: open\ndone-when: x\n",
        )
        self.task("index")
        found = self.task("check")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("task_owners", "\n".join(found.lines))

    def test_declared_owners_block_form_and_legacy_names(self):
        # The declaration is the project's list, in either list
        # shape routes.yaml allows; the demo's names work when the
        # project declares them for itself.
        self.write("design/routes.yaml", "task_owners:\n  - build\n  - library\n")
        self.assertEqual(self.new_task(owner="build").status, "PASS")
        self.assertEqual(self.new_task("second-task", owner="library").status, "PASS")
        self.assertEqual(self.task("check").status, "PASS")

    def test_broken_owner_declaration_is_reported_not_defaulted(self):
        self.write("design/routes.yaml", "task_owners: library\n")
        refused = self.new_task(owner="library")
        self.assertEqual(refused.status, "FAIL")
        self.assertIn("task_owners", refused.lines[0])
        checked = self.task("check")
        self.assertEqual(checked.status, "FAIL")
        self.assertIn("task_owners", "\n".join(checked.lines))

    def test_index_undeclared_owners_sort_alphabetically(self):
        # Issue #203: no built-in owner priority survives — a tree
        # that declares nothing gets a plain alphabetical index,
        # the demo's names included (build < docs < web here).
        self.new_task("a-task", owner="web")
        self.new_task("b-task", owner="docs")
        self.new_task("c-task", owner="build")
        readme = self.read("design/tasks/README.md").decode()
        positions = [readme.index(f"{t}-task") for t in ("c", "b", "a")]
        self.assertEqual(positions, sorted(positions))

    def test_index_declared_owners_lead_in_declaration_order(self):
        # The declaration is the order: declared owners list in
        # the order the tree declared them, not alphabetically —
        # web before build here because the tree says so.
        self.write("design/routes.yaml", "task_owners: [web, build]\n")
        self.new_task("a-task", owner="build")
        self.new_task("b-task", owner="web")
        readme = self.read("design/tasks/README.md").decode()
        positions = [readme.index(f"{t}-task") for t in ("b", "a")]
        self.assertEqual(positions, sorted(positions))

    def test_index_undeclared_owners_follow_declared_alphabetically(self):
        # Mixed: a hand-written task naming an undeclared owner is
        # a check failure, but the index still orders it — after
        # every declared owner, alphabetically among its peers
        # (build before web here).
        self.write("design/routes.yaml", "task_owners: [docs]\n")
        self.new_task("a-task", owner="docs")
        self.write(
            "design/tasks/b-task.md",
            "# B task\n\nid: b-task\nowner: web\nstatus: open\ndone-when: x\n",
        )
        self.write(
            "design/tasks/c-task.md",
            "# C task\n\nid: c-task\nowner: build\nstatus: open\ndone-when: x\n",
        )
        self.task("index")
        readme = self.read("design/tasks/README.md").decode()
        positions = [readme.index(f"{t}-task") for t in ("a", "c", "b")]
        self.assertEqual(positions, sorted(positions))

    def test_missing_folder_degrades_to_info(self):
        # Issue #160: the tasks surface is à la carte — a tree with
        # no design/tasks/ has not adopted it, so check and the
        # read actions degrade to a plain-words INFO (the sibling
        # surfaces' posture) instead of failing. `new` still
        # creates the surface; the write actions still refuse a
        # named task that is not there.
        bare = Path(tempfile.mkdtemp())
        checked = build_task(bare, "check", {})
        self.assertEqual(checked.status, "INFO")
        self.assertEqual(checked.fields["tasks"], 0)
        self.assertEqual(checked.fields["problems"], 0)
        self.assertIn("not adopted", "\n".join(checked.lines))
        listed = build_task(bare, "list", {})
        self.assertEqual(listed.status, "INFO")
        self.assertEqual(listed.fields["count"], 0)
        shown = build_task(bare, "show", {"id": "ghost"})
        self.assertEqual(shown.status, "INFO")
        self.assertIn("no task ghost to show", "\n".join(shown.lines))
        self.assertEqual(build_task(bare, "index", {}).status, "INFO")
        self.assertEqual(
            build_task(bare, "update", {"id": "ghost", "status": "active"}).status,
            "FAIL",
        )
        self.assertEqual(build_task(bare, "done", {"id": "ghost"}).status, "FAIL")

    def test_check_present_but_malformed_folder_still_fails(self):
        # The other half of #160: INFO is only for non-adoption.
        # A design/tasks/ that exists but breaks the format (here
        # the README index is gone) still FAILs.
        (self.root / "design" / "tasks" / "README.md").unlink()
        found = self.task("check")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("README.md is missing", "\n".join(found.lines))

    def test_index_action_refreshes(self):
        self.new_task()
        readme = self.root / "design/tasks/README.md"
        readme.write_text(TASKS_README, encoding="utf-8")  # stale again
        found = self.task("index")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("first-task", readme.read_text(encoding="utf-8"))


class NonUtf8TaskTests(TaskCase):
    """Non-UTF-8 task files, index, body files and changelog targets
    refuse plainly and change nothing (previously tracebacks)."""

    def test_update_binary_task_file_refused(self):
        self.new_task()
        path = self.root / "design/tasks/first-task.md"
        path.write_bytes(b"\xff\xfe")
        found = self.task("update", id="first-task", status="blocked")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        self.assertEqual(path.read_bytes(), b"\xff\xfe")

    def test_index_binary_readme_refused(self):
        self.new_task()
        (self.root / "design/tasks/README.md").write_bytes(b"\xff\xfe")
        found = self.task("index")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])

    def test_update_body_file_binary_refused(self):
        self.new_task()
        before = self.read("design/tasks/first-task.md")
        (self.root / "body.bin").write_bytes(b"\xff\xfe")
        found = self.task(
            "update", id="first-task", section="Notes", body_file="body.bin"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        self.assertEqual(self.read("design/tasks/first-task.md"), before)

    def test_done_binary_changelog_refused_and_task_kept(self):
        self.new_task()
        (self.root / "design" / "cl.bin").write_bytes(b"\xff\xfe")
        found = self.task("done", id="first-task", changelog="design/cl.bin")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        # The refusal lands before the task file is deleted.
        self.assertTrue((self.root / "design/tasks/first-task.md").is_file())
        self.assertEqual((self.root / "design" / "cl.bin").read_bytes(), b"\xff\xfe")

    def test_healthy_update_still_passes(self):
        self.new_task()
        found = self.task("update", id="first-task", status="blocked")
        self.assertEqual(found.status, "PASS")


class TunableCase(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/tunables.md", TUNABLES)
        self.write("design/tunables-combat.md", TUNABLES_COMBAT)

    def tunable(self, action, **opts):
        return build_tunable(self.root, action, opts)


class TunableTests(TunableCase):
    def test_get_exact_and_alias(self):
        found = self.tunable("get", key="CAM_PITCH")
        self.assertEqual(found.status, "PASS")
        self.assertIn("`CAM_PITCH` = -58", found.lines[1])
        alias = self.tunable("get", key="ZOOM_MAX")
        self.assertEqual(alias.fields["matches"], 1)

    def test_get_verbose_shows_aliases(self):
        found = self.tunable("get", key="move_speed", verbose=True)
        self.assertIn("aliases:", "\n".join(found.lines))

    def test_get_miss_fails_plainly(self):
        found = self.tunable("get", key="no_such_key")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["matches"], 0)

    def test_get_missing_main_file_is_info_no_rows(self):
        # The adoption guide's state table promises "no rows to read"
        # for an absent design/tunables*.md; the read actions degrade
        # to INFO. (This test previously pinned a FAIL, contradicting
        # the guide — round-13 audit F5.)
        bare = Path(tempfile.mkdtemp())
        found = build_tunable(bare, "get", {"key": "x"})
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["matches"], 0)
        self.assertIn("no tunables rows to read", found.lines[0])

    def test_list_and_diff_missing_main_file_are_info_no_rows(self):
        # Round-13 audit F5: list and diff are read actions too —
        # same guide-promised degradation as get.
        bare = Path(tempfile.mkdtemp())
        listed = build_tunable(bare, "list", {})
        self.assertEqual(listed.status, "INFO")
        self.assertEqual(listed.fields["rows"], 0)
        self.assertIn("no tunables rows to read", listed.lines[0])
        diffed = build_tunable(bare, "diff", {})
        self.assertEqual(diffed.status, "INFO")
        self.assertIn("no tunables rows to read", diffed.lines[0])

    def test_set_missing_main_file_still_refuses(self):
        # Control: the write actions keep refusing on an absent
        # tunables file — only reads degrade.
        bare = Path(tempfile.mkdtemp())
        found = build_tunable(bare, "set", {"key": "x", "set": "1"})
        self.assertEqual(found.status, "FAIL")

    def test_set_changes_one_cell(self):
        found = self.tunable("set", key="CAM_PITCH", set="-60")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("| `CAM_PITCH` | -60 | pitch |", self.read("design/tunables.md").decode())

    def test_set_same_value_skips(self):
        found = self.tunable("set", key="CAM_PITCH", set="-58")
        self.assertEqual(found.fields["changed"], 0)

    def test_set_ambiguous_refuses_and_writes_nothing(self):
        # "ZOOM" substring-matches the combined row's aliases only once;
        # add a true duplicate in combat to make a key ambiguous.
        self.write("design/tunables-combat.md", TUNABLES_COMBAT + "\n## Copy\n\n| Key | Live | Note |\n|-----|------|------|\n| `CAM_PITCH` | -50 | copy |\n")
        before = self.read("design/tunables.md")
        found = self.tunable("set", key="CAM_PITCH", set="0")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("exactly one row", found.lines[0])
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_set_preserves_bom_and_crlf(self):
        self.write("design/tunables.md", TUNABLES.replace("\n", "\r\n"), bom=True)
        self.tunable("set", key="CAM_PITCH", set="-60")
        data = self.read("design/tunables.md")
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"| -60 | pitch |\r\n", data)

    def test_set_dry_run_writes_nothing(self):
        before = self.read("design/tunables.md")
        found = self.tunable("set", key="CAM_PITCH", set="-60", dry_run=True)
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_add_inserts_row_after_anchor(self):
        found = self.tunable("add", key="CAM_ROLL", after="CAM_PITCH", set="0.1")
        self.assertEqual(found.fields["changed"], 1)
        text = self.read("design/tunables.md").decode()
        row = "| `CAM_ROLL` | 0.1 | - |"
        self.assertIn(row, text)
        self.assertLess(text.index("CAM_PITCH"), text.index("CAM_ROLL"))
        self.assertLess(text.index("CAM_ROLL"), text.index("ZOOM_MIN"))

    def test_add_existing_key_skips(self):
        found = self.tunable("add", key="CAM_PITCH", after="move_speed", set="1")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)

    def test_add_unknown_anchor_refuses(self):
        found = self.tunable("add", key="NEW", after="ghost", set="1")
        self.assertEqual(found.status, "FAIL")

    def test_list_counts_and_filters(self):
        found = self.tunable("list")
        self.assertEqual(found.fields["total"], 4)
        filtered = self.tunable("list", key="zoom")
        self.assertEqual(filtered.fields["rows"], 1)
        combat = self.tunable("list", system="combat")
        self.assertEqual(combat.fields["total"], 1)

    def test_diff_clean(self):
        found = self.tunable("diff")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["conflicts"], 0)

    def test_diff_flags_conflicting_duplicate(self):
        self.write("design/tunables-combat.md", TUNABLES_COMBAT + "\n## Copy\n\n| Key | Live | Note |\n|-----|------|------|\n| `move_speed` | 9.9 | drifted |\n")
        found = self.tunable("diff")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("drift", found.lines[1])
        # Same value twice is a consistent duplicate, not drift.
        self.write("design/tunables-combat.md", TUNABLES_COMBAT + "\n## Copy\n\n| Key | Live | Note |\n|-----|------|------|\n| `move_speed` | 4.2 | same |\n")
        self.assertEqual(self.tunable("diff").status, "PASS")


def _one_row_doc(title: str, key: str, live: str) -> str:
    return (
        f"# {title}\n\n## Rows\n\n"
        "| Key | Live | Note |\n|-----|------|------|\n"
        f"| `{key}` | {live} | note |\n"
    )


class DiscoveredTunableTests(TunableCase):
    """Issue #202: the tunables file set is the tree's own, discovered
    by filename — design/tunables.md is 'main', every
    design/tunables-<system>.md declares <system>. A fifth file is
    read like any other; the demo's four keep their exact behaviour
    and merged-read order."""

    def test_fifth_file_is_discovered_and_read(self):
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        listed = self.tunable("list")
        self.assertEqual(listed.fields["total"], 5)
        self.assertIn("ai_aggression", "\n".join(listed.lines))
        found = self.tunable("get", key="ai_aggression")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["matches"], 1)

    def test_system_names_the_trees_own_file(self):
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        scoped = self.tunable("list", system="ai")
        self.assertEqual(scoped.fields["total"], 1)
        self.assertIn("design/tunables-ai.md", scoped.lines[1])
        main = self.tunable("list", system="main")
        self.assertEqual(main.fields["total"], 3)

    def test_set_scoped_to_a_discovered_system_writes_only_its_file(self):
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        before = self.read("design/tunables.md")
        found = self.tunable("set", key="ai_aggression", set="0.9", system="ai")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("0.9", self.read("design/tunables-ai.md").decode())
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_merged_order_demo_systems_then_alphabetical(self):
        # The demo's systems keep their shipped order (combat, world,
        # economy — NOT alphabetical); further declared systems sort
        # after them, suffix-alphabetical.
        self.write("design/tunables-world.md", _one_row_doc("World", "world_gravity", "9.8"))
        self.write("design/tunables-economy.md", _one_row_doc("Economy", "shop_tax", "0.1"))
        self.write("design/tunables-zoo.md", _one_row_doc("Zoo", "zoo_capacity", "40"))
        self.write("design/tunables-ai.md", _one_row_doc("AI", "ai_aggression", "0.7"))
        listed = self.tunable("list")
        files = [
            line.split(":")[0]
            for line in listed.lines
            if line.startswith("design/")
        ]
        self.assertEqual(
            files,
            ["design/tunables.md"] * 3
            + [
                "design/tunables-combat.md",
                "design/tunables-world.md",
                "design/tunables-economy.md",
                "design/tunables-ai.md",
                "design/tunables-zoo.md",
            ],
        )

    def test_unknown_system_refuses_naming_the_declared_ones(self):
        for action, opts in (
            ("list", {}),
            ("get", {"key": "x"}),
            ("set", {"key": "x", "set": "1"}),
        ):
            found = self.tunable(action, system="nope", **opts)
            self.assertEqual(found.status, "FAIL", action)
            text = "\n".join(found.lines)
            self.assertIn("'nope'", text)
            self.assertIn("main (design/tunables.md)", text)
            self.assertIn("combat (design/tunables-combat.md)", text)

    def test_unknown_system_on_a_treeless_tree_refuses_not_degrades(self):
        # Naming a system is a claim about the tree; a tree with no
        # tunables files at all gets the refusal, not the absent
        # layer's INFO — never a silent empty read (#64).
        bare = Path(tempfile.mkdtemp())
        found = build_tunable(bare, "list", {"system": "combat"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("declares no tunables systems", found.lines[0])

    def test_a_tree_with_only_a_fifth_file_has_a_layer(self):
        bare = Path(tempfile.mkdtemp())
        (bare / "design").mkdir()
        (bare / "design" / "tunables-ai.md").write_text(
            _one_row_doc("AI", "ai_aggression", "0.7"), encoding="utf-8"
        )
        listed = build_tunable(bare, "list", {})
        self.assertEqual(listed.status, "PASS")
        self.assertEqual(listed.fields["total"], 1)


class NonUtf8TunableTests(TunableCase):
    """Round-19 audit F1: a tunables file that exists but is not
    readable UTF-8 was silently read as an empty table — list
    PASSed rows=0 over a valid table and diff reported "no drift"
    over data it never read. Present-but-unreadable now FAILs
    naming the file (the code-map posture); absent keeps the
    guide's INFO, and an empty file honestly reads as zero rows."""

    def corrupt_main(self) -> bytes:
        data = self.read("design/tunables.md") + b"caf\xe9\n"
        (self.root / "design/tunables.md").write_bytes(data)
        return data

    def test_list_non_utf8_main_fails_naming_the_file(self):
        self.corrupt_main()
        found = self.tunable("list")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")
        self.assertIn("design/tunables.md", found.lines[0])
        self.assertIn("not readable UTF-8 text", found.lines[0])

    def test_diff_non_utf8_main_fails_instead_of_no_drift(self):
        self.corrupt_main()
        found = self.tunable("diff")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")

    def test_get_non_utf8_main_fails(self):
        self.corrupt_main()
        found = self.tunable("get", key="CAM_PITCH")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")

    def test_set_non_utf8_main_refuses_and_writes_nothing(self):
        before = self.corrupt_main()
        found = self.tunable("set", key="CAM_PITCH", set="0")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(self.read("design/tunables.md"), before)

    def test_corrupt_secondary_file_fails_list(self):
        (self.root / "design/tunables-combat.md").write_bytes(b"\xff\xfe")
        scoped = self.tunable("list", system="combat")
        self.assertEqual(scoped.status, "FAIL")
        self.assertIn("design/tunables-combat.md", scoped.lines[0])
        whole = self.tunable("list")
        self.assertEqual(whole.status, "FAIL")
        self.assertEqual(whole.fields["error"], "unreadable-tunables")

    def test_folder_at_tunables_path_fails_not_absent(self):
        (self.root / "design/tunables-combat.md").unlink()
        (self.root / "design/tunables-combat.md").mkdir()
        found = self.tunable("list", system="combat")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unreadable-tunables")

    def test_empty_file_is_honestly_zero_rows(self):
        (self.root / "design/tunables.md").write_bytes(b"")
        found = self.tunable("list", system="main")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["rows"], 0)

    def test_readable_files_still_read(self):
        # Happy-path control: the refusal never fires on real rows.
        found = self.tunable("list")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["total"], 4)
        self.assertEqual(self.tunable("diff").status, "PASS")


class CliDispatchTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root / "_logs")
        return code, stream.getvalue()

    def test_patch_via_cli(self):
        self.write("design/a.md", DOC)
        code, out = self.run_cli(
            ["doc", "patch", "replace", "--root", str(self.root),
             "--file", "design/a.md", "--old", "hello world", "--new", "hello WDB"]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_task_via_cli(self):
        self.write("design/tasks/README.md", TASKS_README)
        code, out = self.run_cli(
            ["doc", "task", "new", "--root", str(self.root), "--id", "cli-task",
             "--owner", "bot", "--title", "CLI", "--done-when", "done", "--resume", "read it"]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_task_check_via_cli_on_a_tree_without_tasks(self):
        # Issue #160 at the CLI surface: this case's root has no
        # design/tasks/ at all, and check exits 0 with RESULT INFO.
        code, out = self.run_cli(
            ["doc", "task", "check", "--root", str(self.root)]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT INFO", out)
        self.assertIn("not adopted", out)

    def test_task_via_cli_with_a_projects_own_owner(self):
        # Issue #163 at the surface the adopter hit: argparse itself
        # refused --owner library before the handler ever ran.
        self.write("design/tasks/README.md", TASKS_README)
        code, out = self.run_cli(
            ["doc", "task", "new", "--root", str(self.root), "--id", "typing-doc",
             "--owner", "library", "--title", "CLI", "--done-when", "done", "--resume", "read it"]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_tunable_via_cli_and_failure_exit(self):
        self.write("design/tunables.md", TUNABLES)
        code, out = self.run_cli(["doc", "tunable", "get", "--root", str(self.root), "--key", "CAM_PITCH"])
        self.assertEqual(code, 0)
        code, out = self.run_cli(["doc", "tunable", "get", "--root", str(self.root), "--key", "ghost"])
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", out)


if __name__ == "__main__":
    unittest.main()
