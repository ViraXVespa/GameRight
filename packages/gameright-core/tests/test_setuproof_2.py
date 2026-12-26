from setuproofkit import *  # noqa: F401,F403
import tempfile
import unittest
from gameright.core.doclayout import tree_path
from pathlib import Path
from unittest import mock
from gameright.core import (
    __version__, definitions, scenarioprofile, setupproof, starter,
)
from gameright.core.registry import (
    GROUP_NAMES, Arg, Command, Context, Registry, load_registry,
)
from setuproofkit import BASE_FILES, bare_registry, call_proof, call_run, fake_runner, make_tree, requires_full_surface, run_registry


class RunTests(unittest.TestCase):
    def test_excluded_argv_carries_the_sessions_choices(self):
        choices = {"name": "app", "keyword": "routing"}
        self.assertEqual(
            setupproof.excluded_argv("look xref", choices),
            ["look", "xref", "app"],
        )
        self.assertEqual(
            setupproof.excluded_argv("look context", choices),
            ["look", "context", "routing"],
        )
        self.assertEqual(
            setupproof.excluded_argv("prove deps", choices),
            ["prove", "deps"],
        )
        self.assertEqual(
            setupproof.excluded_argv("status claims-check", choices),
            ["status", "claims-check"],
        )

    def test_run_closes_the_set_on_a_first_adoption(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        calls: list = []
        with mock.patch.object(starter, "_run_cli", fake_runner(calls)):
            status, fields, text = call_run(
                root, run_registry(), run=True,
                name="app", keyword="routing",
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["ran"], len(setupproof.STEPS))
        self.assertEqual(fields["excluded_ran"], 3)
        heads = [tuple(c[:2]) for c in calls]
        for _step_id, argv, _key in setupproof.STEPS:
            self.assertIn((argv[0], argv[1]), heads)
        self.assertIn(("prove", "deps"), heads)
        # The lookups run on the session's named choices,
        # with --root appended (their commands declare one);
        # deps declares one too (issue #856: the tree's carried
        # manifest is judged), and takes the tree's.
        self.assertIn(
            ["look", "xref", "app", "--root", str(root.resolve())], calls)
        self.assertIn(
            ["look", "context", "routing", "--root", str(root.resolve())],
            calls)
        self.assertIn(
            ["prove", "deps", "--root", str(root.resolve())], calls)
        self.assertIn("reads proved", text)
        parsed = setupproof.parse_block(
            (root / "SETUP_NOTES.md").read_text(encoding="utf-8"))
        self.assertEqual(len(parsed["steps"]), len(setupproof.STEPS) + 3)

    def test_run_stands_on_proved_and_reruns_only_the_never_skipped(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = run_registry()
        calls: list = []
        with mock.patch.object(starter, "_run_cli", fake_runner(calls)):
            status, _fields, _text = call_run(root, registry, record=True)
            self.assertEqual(status, "PASS")
            calls.clear()
            status, fields, text = call_run(
                root, registry, run=True, name="app", keyword="routing",
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["ran"], 0)
        self.assertEqual(fields["excluded_ran"], 3)
        heads = [tuple(c[:2]) for c in calls]
        self.assertEqual(
            heads, [("prove", "deps"), ("look", "xref"), ("look", "context")])
        self.assertIn("stands PROVED", text)

    def test_run_names_a_failing_never_skipped_step(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        calls: list = []
        with mock.patch.object(
            starter, "_run_cli", fake_runner(calls, failures={"prove deps"})
        ):
            status, fields, text = call_run(
                root, run_registry(), run=True,
                name="app", keyword="routing",
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["failed"], "prove deps")
        self.assertIn("does not read proved", text)
        self.assertIn("prove deps", text)

    def test_run_names_a_failing_recorded_step(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        calls: list = []
        with mock.patch.object(
            starter, "_run_cli",
            fake_runner(calls, failures={"doc changelog"}),
        ):
            status, fields, text = call_run(
                root, run_registry(), run=True,
                name="app", keyword="routing",
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["failed"], "doc changelog next")
        self.assertIn("does not read proved", text)

    def test_run_refuses_without_the_lookup_choices(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        before = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        calls: list = []
        with mock.patch.object(starter, "_run_cli", fake_runner(calls)):
            status, fields, text = call_run(root, run_registry(), run=True)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "run-arguments")
        self.assertEqual(calls, [])
        self.assertIn("Nothing ran", text)
        self.assertEqual(
            (root / "SETUP_NOTES.md").read_text(encoding="utf-8"), before)

    def test_run_refuses_combined_modes(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        calls: list = []
        with mock.patch.object(starter, "_run_cli", fake_runner(calls)):
            status, fields, _text = call_run(
                root, run_registry(), run=True, check=True,
                name="app", keyword="routing",
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "run-combines")
        self.assertEqual(calls, [])

    def test_run_absent_lookups_take_no_part_and_need_no_choices(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = bare_registry()
        calls: list = []
        with mock.patch.object(starter, "_run_cli", fake_runner(calls)):
            status, fields, text = call_run(root, registry, run=True)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["excluded_ran"], 0)
        self.assertIn("look xref: ABSENT", text)
        self.assertIn("look context: ABSENT", text)
        self.assertIn("prove deps: ABSENT", text)

    def test_run_shared_tree_runs_the_coordination_steps(self):
        files = dict(BASE_FILES)
        files["SETUP_NOTES.md"] = (
            "# Setup notes\n\nThe record.\n\n"
            + scenarioprofile.render_block(
                "shared", "2026-12-15T00:00:00+00:00")
            + "\n"
        )
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        calls: list = []
        with mock.patch.object(starter, "_run_cli", fake_runner(calls)):
            status, fields, text = call_run(
                root, run_registry(), run=True,
                name="app", keyword="routing",
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["excluded_ran"], 6)
        heads = [tuple(c[:2]) for c in calls]
        for name in ("claims-check", "decisions-check", "gates-check"):
            self.assertIn(("status", name), heads)
        self.assertIn("the shared profile", text)


class IntegrationTests(unittest.TestCase):
    @requires_full_surface
    def test_a_starter_tree_records_skips_and_reruns_one(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        code, _ = starter._run_cli(["setup", "starter", "--root", str(root)])
        self.assertEqual(code, 0)
        registry = load_registry()
        status, fields, text = call_proof(root, registry, record=True)
        self.assertEqual(fields["ran"], len(setupproof.STEPS))
        # The starter tree's changelog step FAILs "no base
        # version" — the documented pre-release state — and
        # a failure is recorded, never skipped.
        self.assertEqual(status, "INFO")
        status, fields, text = call_proof(root, registry)
        proved = text.count("PROVED")
        self.assertEqual(proved, len(setupproof.STEPS) - 1)
        self.assertIn("doc changelog next: FAILED", text)
        # Change one input: the code map. Exactly the steps
        # reading it go stale (code-map check; load-graph
        # reads the design docs too).
        map_path = tree_path(root, "design/code-map.md")
        map_path.write_text(
            map_path.read_text(encoding="utf-8") + "\nEdited.\n",
            encoding="utf-8",
        )
        status, fields, text = call_proof(root, registry)
        self.assertIn("doc code-map check: STALE", text)
        self.assertIn("design/code-map.md", text)
