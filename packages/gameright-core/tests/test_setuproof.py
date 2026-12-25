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

from gameright.core.doclayout import tree_path
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import (
    __version__, definitions, scenarioprofile, setupproof, starter,
)
from gameright.core.contract import Reporter
from gameright.core.registry import (
    GROUP_NAMES, Arg, Command, Context, Registry, load_registry,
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
    "documentation/design/routes.yaml": "code_roots: [src]\n",
    "documentation/design/code-map.md": "# Code map\n",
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


def run_registry(with_look: bool = True) -> Registry:
    # Core's own definitions (setup proof itself, prove
    # deps, the changelog step, the status coordination
    # steps), then dummies for the steps other toolsets
    # own — the proof machinery is what is exercised;
    # _run_cli is faked, so no dummy's handler ever runs.
    registry = Registry()
    definitions.register(registry)
    for _step_id, argv, _key in setupproof.STEPS:
        if (argv[0], argv[1]) == ("doc", "changelog"):
            continue
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    if with_look:
        registry.register(Command(
            name="xref", group="look", help="dummy",
            handler="gameright.core.setupproof:proof",
            args=(Arg("pattern", kind="positional"), Arg("root")),
        ))
        registry.register(Command(
            name="context", group="look", help="dummy",
            handler="gameright.core.setupproof:proof",
            args=(Arg("target", kind="positional"), Arg("root")),
        ))
    return registry


def bare_registry() -> Registry:
    # Only setup proof itself, the changelog step and the
    # recorded steps' dummies: prove deps and the lookups
    # are absent from this install.
    full = Registry()
    definitions.register(full)
    registry = Registry()
    registry.register(full.get("setup", "proof"))
    registry.register(full.get("doc", "changelog"))
    for _step_id, argv, _key in setupproof.STEPS:
        if (argv[0], argv[1]) == ("doc", "changelog"):
            continue
        registry.register(Command(
            name=argv[1], group=argv[0], help="dummy",
            handler="gameright.core.setupproof:proof", args=(),
        ))
    return registry


def call_run(root: Path, registry, **flags):
    command = registry.get("setup", "proof")
    values = {"root": str(root), "check": False, "record": False,
              "run": False, "name": None, "keyword": None}
    values.update(flags)
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(**values), out, registry)
    status, fields = setupproof.proof(ctx)
    return status, fields, "\n".join(out.buffered)


def fake_runner(calls: list, failures=()):
    def fake_run_cli(argv, prefix="gameright-starter-"):
        calls.append(list(argv))
        if " ".join(argv[:2]) in failures:
            return 1, ["RESULT FAIL judged"]
        return 0, ["RESULT PASS judged"]
    return fake_run_cli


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


class WriteFormTests(unittest.TestCase):
    """Issue #1093: the block writer carries the stated
    write form (docs/setup.md: the files the setup writes
    carry \\n endings on every platform; the write form
    names them). The byte read is the pin the issue names;
    the recorded kwargs follow the house's standing
    write-form pin — a byte read alone
    cannot see the platform text mode's translation on a
    platform whose text mode does not translate, so the
    form itself is pinned beside the bytes."""

    def test_block_writes_carry_lf_bytes(self):
        tmp, root = make_tree(BASE_FILES)
        self.addCleanup(tmp.cleanup)
        registry = dummy_registry()
        notes = root / "SETUP_NOTES.md"
        seen: list[dict] = []
        real_write_text = Path.write_text

        def recording(self, data, *args, **kwargs):
            seen.append(kwargs)
            return real_write_text(self, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", recording):
            # create beside the standing prose, then replace
            # between the markers: both of the writer's paths.
            setupproof.write_block(notes, record_all(root, registry))
            setupproof.write_block(notes, record_all(root, registry))
        self.assertTrue(seen)
        for kwargs in seen:
            self.assertEqual(kwargs.get("newline"), "\n")
            self.assertEqual(kwargs.get("encoding"), "utf-8")
        data = notes.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"\n", data)


if __name__ == "__main__":
    unittest.main()
