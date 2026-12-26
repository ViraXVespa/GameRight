from starterkit import *  # noqa: F401,F403
from gameright.core.starter import build_starter, classify_tree
from starterkit import run_cli


class LayDown_part4:
    def test_agents_md_merges_into_an_existing_file(self):
        (self.root / "AGENTS.md").write_text(
            "# Our agents file\n\nHouse rules live here.\n", encoding="utf-8"
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("House rules live here.", text)
        self.assertIn("<!-- gameright-starter:begin -->", text)
        build_starter(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("<!-- gameright-starter:begin -->"), 1)

    def test_readme_prose_survives_and_markers_are_added(self):
        (self.root / "README.md").write_text(
            "# My project\n\nIt does things.\n", encoding="utf-8"
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        text = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn("It does things.", text)
        self.assertIn("<!-- roadmap:begin -->", text)

    def test_differing_file_refused_then_forced(self):
        build_starter(self.root)
        target = self.root / "documentation/design/overview.md"
        target.write_text("# My own overview\n", encoding="utf-8")
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "files-differ")
        self.assertEqual(target.read_text(encoding="utf-8"), "# My own overview\n")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Status: current plan", target.read_text(encoding="utf-8"))

    def test_existing_corpus_refused(self):
        design = self.root / "design"
        design.mkdir()
        (design / "legacy.md").write_text("# Legacy\n\nStatus: current plan\n", encoding="utf-8")
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "existing-corpus")
        self.assertFalse((design / "routes.yaml").exists())

    def test_acceptance_flow(self):
        # Issue #139's acceptance, walked: the fresh fixture is
        # given a code-map row, a second task and a roadmap item
        # through the owning commands, and the checks still pass.
        build_starter(self.root)
        (self.root / "scripts").mkdir()
        (self.root / "scripts/main.py").write_text("print('hi')\n", encoding="utf-8")
        map_path = self.root / "documentation/design/code-map.md"
        map_path.write_text(
            map_path.read_text(encoding="utf-8") + "| Core loop | `scripts/main.py` |\n",
            encoding="utf-8",
        )
        code, lines = run_cli(["doc", "code-map", "check", "--root", str(self.root)])
        self.assertEqual(code, 0, lines)
        code, lines = run_cli([
            "doc", "task", "new", "--root", str(self.root),
            "--id", "second", "--owner", "build", "--title", "Second task",
            "--done-when", "it is done", "--resume", "start here",
        ])
        self.assertEqual(code, 0, lines)
        for argv in (
            ["doc", "roadmap", "milestone", "--id", "m1", "--title", "One"],
            ["doc", "roadmap", "add", "--milestone", "m1", "--id", "i1", "--title", "Item",
             "--manual", "fixture tree — no GitHub board"],
            ["doc", "roadmap", "render"],
        ):
            code, lines = run_cli(argv + ["--root", str(self.root)])
            self.assertEqual(code, 0, (argv, lines))
        for argv in (
            ["prove", "load-graph"],
            ["doc", "task", "check"],
            ["doc", "roadmap", "check"],
        ):
            code, lines = run_cli(argv + ["--root", str(self.root)])
            self.assertEqual(code, 0, (argv, lines))

    def test_handler_end_to_end(self):
        code, lines = run_cli(["setup", "starter", "--root", str(self.root)])
        self.assertEqual(code, 0, lines)
        self.assertTrue(any(line.startswith("RESULT PASS") for line in lines))
        code, lines = run_cli(["setup", "starter", "--classify", "--root", str(self.root)])
        self.assertEqual(code, 0, lines)
        self.assertTrue(any(line.startswith("RESULT INFO") for line in lines))
