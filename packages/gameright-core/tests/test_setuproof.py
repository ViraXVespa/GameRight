"""``gameright setup proof`` (issue #539): the proof
record that lets a returning session skip closing checks
whose inputs have not changed.

The pins: the fingerprint is deterministic and changes
when — and only when — an input of that step changes;
the STALE render names the changed input group; a
recorded failure is never skipped; a gameright version
change invalidates every step; the record block rewrites
between its markers and leaves the rest of SETUP_NOTES.md
alone; ``--record`` runs exactly the owed steps and never
a PROVED one (the run seam is the starter's ``_run_cli``,
faked here); the starter lays the block's empty frame;
and a full integration pass over a starter-laid tree
records, skips, and re-runs exactly one step after one
input changes.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, definitions, setupproof, starter
from gameright.core.contract import Reporter
from gameright.core.registry import (
    GROUP_NAMES, Command, Context, Registry, load_registry,
)


def _full_surface() -> bool:
    """Every built-in toolset installed (test_generate's
    idiom): the starter's own run generates surfaces through
    the doc toolset's commands, so the tests that run it end
    to end skip on a single-package install."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def dummy_registry() -> Registry:
    # One dummy per closing step, derived from the step
    # table itself (the ids are data here, not references
    # to the real commands — this suite exercises the proof
    # machinery, not the steps' own handlers).
    registry = Registry()
    for _step_id, argv, _key in setupproof.STEPS:
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    return registry


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


BASE_FILES = {
    "SETUP_NOTES.md": "# Setup notes\n\nThe record.\n",
    "CHANGELOG.md": "# Changelog\n",
    "design/routes.yaml": "code_roots: [src]\n",
    "design/code-map.md": "# Code map\n",
    "src/app.py": "x = 1\n",
}


def record_all(root: Path, registry) -> dict:
    """A record as --record would write it: every step at
    its current fingerprint, with a healthy verdict."""
    steps = {}
    for step_id, _argv, key in setupproof.STEPS:
        digest, groups = setupproof.fingerprint(root, key, registry)
        steps[step_id] = {
            "verdict": "RESULT PASS (exit 0) @ 2026-12-14T00:00:00+00:00",
            "fingerprint": digest,
            "inputs": setupproof._inputs_text(groups),
        }
    return {"version": __version__, "recorded": "2026-12-14T00:00:00+00:00",
            "steps": steps}


def states_by_step(root, registry, record):
    return {s["step"]: s for s in setupproof.step_states(root, registry, record)}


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


def call_proof(root: Path, registry, **flags):
    command = registry.get("setup", "proof")
    values = {"root": str(root), "check": False, "record": False}
    values.update(flags)
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(**values), out, registry)
    status, fields = setupproof.proof(ctx)
    return status, fields, "\n".join(out.buffered)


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
        map_path = root / "design" / "code-map.md"
        map_path.write_text(
            map_path.read_text(encoding="utf-8") + "\nEdited.\n",
            encoding="utf-8",
        )
        status, fields, text = call_proof(root, registry)
        self.assertIn("doc code-map check: STALE", text)
        self.assertIn("design/code-map.md", text)


if __name__ == "__main__":
    unittest.main()
