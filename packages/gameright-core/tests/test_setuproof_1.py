from setuproofkit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import (
    __version__, definitions, scenarioprofile, setupproof, starter,
)
from gameright.core.registry import (
    GROUP_NAMES, Arg, Command, Context, Registry, load_registry,
)
from setuproofkit import BASE_FILES, call_proof, dummy_registry, make_tree, record_all, requires_full_surface, states_by_step


class FingerprintTests(unittest.TestCase):
    def test_deterministic_and_step_local(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        first, _ = setupproof.fingerprint(root, "changelog", registry)
        again, _ = setupproof.fingerprint(root, "changelog", registry)
        self.assertEqual(first, again)
        load_before, _ = setupproof.fingerprint(root, "load-graph", registry)
        (root / "CHANGELOG.md").write_text("# Changelog\n\nMore.\n")
        changed, _ = setupproof.fingerprint(root, "changelog", registry)
        load_after, _ = setupproof.fingerprint(root, "load-graph", registry)
        self.assertNotEqual(first, changed)
        self.assertEqual(load_before, load_after)

    def test_stale_names_the_changed_group(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        record = record_all(root, registry)
        (root / "CHANGELOG.md").write_text("# Changelog\n\nEdited.\n")
        state = states_by_step(root, registry, record)["doc changelog next"]
        self.assertEqual(state["state"], "STALE")
        self.assertEqual(state["changed"], ["CHANGELOG.md"])

    def test_version_change_invalidates_everything(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        record = record_all(root, registry)
        record["version"] = "0.0.0"
        for state in states_by_step(root, registry, record).values():
            self.assertEqual(state["state"], "STALE")
            self.assertIn("gameright version", state["changed"][0])

    def test_failed_verdict_is_never_proved(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        record = record_all(root, registry)
        record["steps"]["prove load-graph"]["verdict"] = (
            "RESULT FAIL (exit 1) @ 2026-12-14T00:00:00+00:00"
        )
        state = states_by_step(root, registry, record)["prove load-graph"]
        self.assertEqual(state["state"], "FAILED")

    def test_absent_when_the_install_lacks_the_command(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)  # core only
        states = states_by_step(root, registry, None)
        # Core carries the changelog step itself; the other
        # steps belong to other toolsets and are ABSENT on
        # a core-only install.
        for step_id, argv, _key in setupproof.STEPS:
            expected = "ABSENT" if argv[0] != "doc" or argv[1] != "changelog" \
                else "UNRECORDED"
            self.assertEqual(states[step_id]["state"], expected, step_id)


class BlockTests(unittest.TestCase):
    def test_round_trip_preserves_the_surrounding_file(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        notes = root / "SETUP_NOTES.md"
        setupproof.write_block(notes, record_all(root, registry))
        text = notes.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Setup notes\n\nThe record.\n"))
        parsed = setupproof.parse_block(text)
        self.assertEqual(parsed["version"], __version__)
        self.assertIn("prove contracts", parsed["steps"])
        self.assertIn("excluded", parsed["steps"]["prove deps"])
        # A second write replaces the block, not the file.
        setupproof.write_block(notes, record_all(root, registry))
        text2 = notes.read_text(encoding="utf-8")
        self.assertEqual(text2.count(setupproof.MARK_START), 1)
        self.assertTrue(text2.startswith("# Setup notes\n\nThe record.\n"))

    @requires_full_surface
    def test_the_starter_frame_parses_as_unrecorded(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        code, _lines = starter._run_cli(
            ["setup", "starter", "--root", str(root)]
        )
        self.assertEqual(code, 0)
        text = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        self.assertIn(setupproof.MARK_START, text)
        parsed = setupproof.parse_block(text)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["steps"], {})


class HandlerTests(unittest.TestCase):
    def registry(self) -> Registry:
        # Core's own definitions first (they carry setup
        # proof and the changelog step), then dummies for
        # the steps other toolsets own.
        registry = Registry()
        definitions.register(registry)
        for _step_id, argv, _key in setupproof.STEPS:
            if (argv[0], argv[1]) == ("doc", "changelog"):
                continue
            registry.register(Command(
                name=argv[1], group=argv[0], help="dummy",
                handler="gameright.core.setupproof:proof", args=(),
            ))
        return registry

    def test_check_without_a_record_is_info_and_names_exclusions(self):
        tmp, root = make_tree({"CHANGELOG.md": "# Changelog\n"})
        self.addCleanup(tmp.cleanup)
        status, _fields, text = call_proof(root, self.registry())
        self.assertEqual(status, "INFO")
        self.assertIn("UNRECORDED", text)
        self.assertIn("prove deps: EXCLUDED", text)
        self.assertIn("look xref: EXCLUDED", text)

    def test_check_and_record_refuse_together(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        status, fields, _text = call_proof(
            root, self.registry(), check=True, record=True
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "check-and-record")

    def test_record_runs_only_the_owed_steps(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = self.registry()
        calls: list[list[str]] = []

        def fake_run_cli(argv, prefix="gameright-starter-"):
            calls.append(list(argv))
            return 0, ["RESULT PASS judged"]

        with mock.patch.object(starter, "_run_cli", fake_run_cli):
            status, fields, _ = call_proof(root, registry, record=True)
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["ran"], len(setupproof.STEPS))
            first_calls = [tuple(c[:2]) for c in calls]
            # Nothing owed now: a second record runs nothing.
            calls.clear()
            status, fields, text = call_proof(root, registry, record=True)
            self.assertEqual(status, "PASS")
            self.assertEqual(fields["ran"], 0)
            self.assertEqual(calls, [])
            # One input changes: exactly its steps re-run.
            (root / "CHANGELOG.md").write_text("# Changelog\n\nEdited.\n")
            calls.clear()
            status, fields, _ = call_proof(root, registry, record=True)
            self.assertEqual(fields["ran"], 1)
            self.assertEqual(calls[0][:3], ["doc", "changelog", "next"])
        self.assertEqual(len(first_calls), len(setupproof.STEPS))

    def test_record_never_skips_a_failure(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = self.registry()

        def failing_run_cli(argv, prefix="gameright-starter-"):
            return 1, ["RESULT FAIL judged"]

        with mock.patch.object(starter, "_run_cli", failing_run_cli):
            status, fields, _ = call_proof(root, registry, record=True)
            self.assertEqual(status, "INFO")
            status, fields, text = call_proof(root, registry)
            self.assertEqual(status, "INFO")
            self.assertIn("FAILED", text)
