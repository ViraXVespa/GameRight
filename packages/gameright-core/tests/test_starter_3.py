from starterkit import *  # noqa: F401,F403
import tempfile
from pathlib import Path
from gameright.core.starter import build_starter, classify_tree


class LayDown_part3:
    def test_create_once_files_survive_an_edited_rerun(self):
        build_starter(self.root)
        notes = self.root / "SETUP_NOTES.md"
        record = self.root / "changelog/README.md"
        # The adopter's edit is surgical — prose appended to
        # the standing files, the machine-kept blocks left
        # standing: a wholesale replacement that dropped the
        # blocks would be a re-stated form of the tree, a
        # different act than the edit this test states
        # (issue #946's W1 witness).
        edited_notes = (
            notes.read_text(encoding="utf-8") + "\nEdited by the adopter.\n"
        )
        notes.write_text(edited_notes, encoding="utf-8", newline="\n")
        edited_record = (
            record.read_text(encoding="utf-8") + "\nThe anchor moved: 0.2.0.\n"
        )
        record.write_text(edited_record, encoding="utf-8", newline="\n")
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)
        self.assertEqual(found.fields["create_once_written"], 0)
        self.assertEqual(found.fields["create_once_present"], 2)
        self.assertEqual(notes.read_text(encoding="utf-8"), edited_notes)
        self.assertEqual(record.read_text(encoding="utf-8"), edited_record)
        for rel in ("changelog/README.md", "SETUP_NOTES.md"):
            self.assertTrue(
                any(
                    line.startswith(f"create-once: {rel} already exists")
                    for line in found.lines
                ),
                found.lines,
            )

    def test_create_once_files_survive_a_forced_rerun(self):
        build_starter(self.root)
        notes = self.root / "SETUP_NOTES.md"
        notes.write_text("# Edited notes\n", encoding="utf-8")
        managed = self.root / "documentation/design/overview.md"
        managed.write_text("# My own overview\n", encoding="utf-8")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        # --force replaced the managed file, as it promises...
        self.assertIn("Status: current plan", managed.read_text(encoding="utf-8"))
        # ...and never reached the create-once file.
        self.assertEqual(notes.read_text(encoding="utf-8"), "# Edited notes\n")
        self.assertEqual(found.fields["create_once_written"], 0)
        self.assertEqual(found.fields["create_once_present"], 2)

    def test_create_once_missing_one_is_recreated_alone(self):
        build_starter(self.root)
        notes = self.root / "SETUP_NOTES.md"
        edited_notes = (
            notes.read_text(encoding="utf-8") + "\nEdited by the adopter.\n"
        )
        notes.write_text(edited_notes, encoding="utf-8", newline="\n")
        (self.root / "changelog/README.md").unlink()
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["create_once_written"], 1)
        self.assertEqual(found.fields["create_once_present"], 1)
        self.assertIn("**0.1.0**", (self.root / "changelog/README.md").read_text(encoding="utf-8"))
        self.assertEqual(notes.read_text(encoding="utf-8"), edited_notes)

    def test_absent_modules_leave_no_trace(self):
        build_starter(self.root)
        for rel in (
            "documentation/protocol/load-graph.md", "documentation/protocol/worker.md",
            "documentation/protocol/session-default.md", "documentation/protocol/refactor.md",
            "documentation/design/tools-code-map.md", "documentation/design/archives.md",
        ):
            self.assertFalse((self.root / rel).exists(), rel)
        routes = (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        self.assertNotIn("load-graph", routes)
        index = (self.root / "documentation/protocol/README.md").read_text(encoding="utf-8")
        self.assertNotIn("session-", index)

    def test_each_module_lays_down_and_passes(self):
        cases = {
            "graph": ({}, ["documentation/protocol/load-graph.md"]),
            "sessions": ({}, ["documentation/protocol/session-default.md"]),
            "phases": ({}, [
                "documentation/protocol/session-default.md",
                "documentation/protocol/session-default-discuss.md",
                "documentation/protocol/session-default-plan.md",
                "documentation/protocol/session-default-implement.md",
                "documentation/protocol/session-default-verify.md",
            ]),
            "worker": ({}, ["documentation/protocol/worker.md", "documentation/protocol/worker-jobs/README.md"]),
            "language": ({"languages": ["python"]}, ["documentation/protocol/language-python.md"]),
            "refactor": ({}, ["documentation/protocol/refactor.md"]),
            "tools-code-map": ({}, ["documentation/design/tools-code-map.md"]),
            "tool-catalogues": ({"tool_areas": ["build"]}, ["documentation/protocol/tools-build.md"]),
            "machine": ({"machines": ["laptop"]}, ["documentation/protocol/machine-laptop.md"]),
            "media": ({}, ["documentation/protocol/media-generation.md"]),
            "coverage": ({}, ["documentation/protocol/coverage.md"]),
            "freeze": ({}, ["documentation/protocol/freeze.md"]),
            "archives": ({}, ["documentation/design/archives.md"]),
            "automation": ({}, ["documentation/protocol/automation.md"]),
            "skills": ({}, ["documentation/protocol/skills.md"]),
        }
        for module, (kwargs, files) in cases.items():
            with self.subTest(module=module):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    found = build_starter(root, modules=[module], **kwargs)
                    self.assertEqual(found.status, "PASS", found.lines)
                    for rel in files:
                        self.assertTrue((root / rel).is_file(), rel)

    def test_all_modules_together(self):
        found = build_starter(
            self.root,
            topic="navigation",
            surfaces=["build", "web"],
            code_roots=["src"],
            modules=[
                "graph", "phases", "worker", "language", "refactor",
                "tools-code-map", "tool-catalogues", "machine", "media",
                "coverage", "freeze", "archives", "automation", "skills",
            ],
            languages=["python", "gdscript"],
            machines=["laptop"],
            tool_areas=["build"],
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "documentation/design/navigation.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/session-web-verify.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/language-gdscript.md").is_file())
        routes = (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        self.assertIn("code_roots: [src]", routes)

    def test_phases_implies_sessions(self):
        found = build_starter(self.root, modules=["phases"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("includes the sessions module" in line for line in found.lines))
        self.assertTrue((self.root / "documentation/protocol/session-default.md").is_file())
