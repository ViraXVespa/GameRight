"""Scenario profiles (issue #556): the guided scenario setup.

The pins: each named profile renders its carries/omits set
— the shared profile lays its coordination modules by
default and records itself as data in SETUP_NOTES.md, the
solo profile lays the lean core and pre-fills the
coordination layer's deliberate skips; a run that names no
scenario on a tree that records none renders exactly the
starter's plain shape (no scenario block, no profile
fields beyond ``none``); scenario and routes compose and
neither implies the other; an unknown profile refuses in
plain words naming the known ones, before anything is
written; a recorded profile supplies later runs' defaults
and naming another rewrites only the block; ``setup
proof``'s closing set follows the recorded profile (the
shared set adds the coordination steps as EXCLUDED, a solo
set never carries them, and a profile change leaves the
fingerprinted steps' verdicts standing); and ``setup ci``
wires the coordination jobs only for a shared tree that
declares its coordination config.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, scenarioprofile, setupproof
from gameright.core.cisetup import build_ci, detect_surfaces
from gameright.core.contract import Reporter
from gameright.core.registry import (
    GROUP_NAMES, Command, Context, Registry, load_registry,
)
from gameright.core.starter import build_starter


def _full_surface() -> bool:
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def notes_with_scenario(name: str) -> str:
    return (
        "# Setup notes\n\nThe record.\n\n## Scenario\n\n"
        + scenarioprofile.render_block(name, "2026-12-14")
        + "\n"
    )


class RecordBlockTests(unittest.TestCase):
    def test_parse_round_trip(self):
        text = notes_with_scenario("shared")
        self.assertEqual(scenarioprofile.parse_scenario(text), "shared")

    def test_no_block_is_no_profile(self):
        self.assertIsNone(scenarioprofile.parse_scenario("# Notes\n"))
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        self.assertEqual(scenarioprofile.recorded_scenario(root), (None, None))

    def test_unknown_recorded_value_is_a_plain_problem(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("bogus"),
        })
        self.addCleanup(tmp.cleanup)
        name, problem = scenarioprofile.recorded_scenario(root)
        self.assertIsNone(name)
        self.assertIn("not a scenario profile", problem)
        self.assertIn("shared", problem)
        self.assertIn("solo", problem)

    def test_write_block_replaces_only_the_block(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": (
                "# Setup notes\n\nAdopter prose.\n\n## Scenario\n\n"
                + scenarioprofile.render_block("shared", "2026-12-14")
                + "\n\n## Proof record\n\nAdopter tail.\n"
            ),
        })
        self.addCleanup(tmp.cleanup)
        path = root / "SETUP_NOTES.md"
        scenarioprofile.write_block(path, "solo", "2026-12-15")
        text = path.read_text(encoding="utf-8")
        self.assertEqual(scenarioprofile.parse_scenario(text), "solo")
        self.assertIn("Adopter prose.", text)
        self.assertIn("Adopter tail.", text)
        self.assertEqual(text.count("gameright-scenario:start"), 1)

    def test_write_block_appends_to_a_blockless_file(self):
        tmp, root = make_tree({"SETUP_NOTES.md": "# Setup notes\n\nProse.\n"})
        self.addCleanup(tmp.cleanup)
        path = root / "SETUP_NOTES.md"
        scenarioprofile.write_block(path, "shared", "2026-12-14")
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Setup notes\n\nProse.\n"))
        self.assertEqual(scenarioprofile.parse_scenario(text), "shared")


@requires_full_surface
class StarterProfileTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def notes(self) -> str:
        return (self.root / "SETUP_NOTES.md").read_text(encoding="utf-8")

    def test_shared_lays_the_coordination_modules_and_records_itself(self):
        found = build_starter(self.root, scenario="shared")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "shared")
        for module in ("sessions", "worker", "automation"):
            self.assertIn(module, found.fields["modules"])
        # The modules' files stand in the tree.
        self.assertTrue((self.root / "documentation/protocol/work-cycle.md").is_file())
        self.assertTrue(any(
            line.startswith("scenario: the shared profile is recorded")
            for line in found.lines
        ) is False)  # a fresh frame carries the block; no rewrite line
        text = self.notes()
        self.assertEqual(scenarioprofile.parse_scenario(text), "shared")
        self.assertIn("- Scenario: the `shared` profile", text)
        self.assertIn("## Scenario", text)

    def test_solo_lays_the_lean_core_and_prefills_the_skips(self):
        found = build_starter(self.root, scenario="solo")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "solo")
        self.assertEqual(found.fields["modules"], "none")
        text = self.notes()
        self.assertEqual(scenarioprofile.parse_scenario(text), "solo")
        self.assertIn("The coordination layer, by the solo profile's shape", text)
        self.assertIn("deliberate", text)
        self.assertNotIn("<A surface the project has no use for yet", text)

    def test_no_scenario_is_the_plain_shape(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "none")
        text = self.notes()
        self.assertNotIn("gameright-scenario", text)
        self.assertNotIn("## Scenario", text)
        self.assertIn("<A surface the project has no use for yet", text)

    def test_unknown_profile_refuses_in_plain_words_and_writes_nothing(self):
        found = build_starter(self.root, scenario="team")
        self.assertEqual(found.status, "FAIL")
        problem = "\n".join(found.lines)
        self.assertIn("not a scenario profile", problem)
        self.assertIn("shared", problem)
        self.assertIn("solo", problem)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_recorded_profile_supplies_the_next_runs_defaults(self):
        first = build_starter(self.root, scenario="shared")
        self.assertEqual(first.status, "PASS", first.lines)
        again = build_starter(self.root)
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual(again.fields["scenario"], "shared")
        for module in ("sessions", "worker", "automation"):
            self.assertIn(module, again.fields["modules"])

    def test_changing_the_profile_rewrites_only_the_block(self):
        first = build_starter(self.root, scenario="shared")
        self.assertEqual(first.status, "PASS", first.lines)
        before = self.notes()
        # A profile change changes the module set, so the run
        # takes the deliberate-change path every set change
        # takes: refused over the differing files without
        # --force, and nothing — the block included — is
        # written by the refused run.
        refused = build_starter(self.root, scenario="solo")
        self.assertEqual(refused.status, "FAIL")
        self.assertTrue(any(
            "changes the recorded scenario from shared to solo"
            in line for line in refused.lines
        ), refused.lines)
        self.assertEqual(self.notes(), before)
        changed = build_starter(self.root, scenario="solo", force=True)
        self.assertEqual(changed.status, "PASS", changed.lines)
        self.assertTrue(any(
            line.startswith("scenario: changed from shared to solo")
            for line in changed.lines
        ), changed.lines)
        # The old profile's module docs are not removed: they
        # stand, named as left standing in the run's output
        # and in the protocol index — so the changed tree
        # still passes its own routing check (the run's PASS
        # above is the finishing checks' verdict on it).
        self.assertEqual(changed.fields["left_standing"], 3)
        named = "\n".join(changed.lines)
        for rel in ("documentation/protocol/automation.md", "documentation/protocol/session-default.md",
                    "documentation/protocol/worker.md"):
            self.assertIn(f"left standing: {rel}", named)
            self.assertTrue((self.root / rel).is_file(), rel)
        index = (self.root / "documentation/protocol/README.md").read_text(encoding="utf-8")
        self.assertIn("documentation/protocol/worker.md", index)
        self.assertIn("left standing", index)
        after = self.notes()
        self.assertEqual(scenarioprofile.parse_scenario(after), "solo")
        # Everything outside the markers is byte-identical:
        # the create-once discipline holds around the block.
        head_b, rest_b = before.split(scenarioprofile.MARK_START)
        _b, tail_b = rest_b.split(scenarioprofile.MARK_END)
        head_a, rest_a = after.split(scenarioprofile.MARK_START)
        _a, tail_a = rest_a.split(scenarioprofile.MARK_END)
        self.assertEqual(head_b, head_a)
        self.assertEqual(tail_b, tail_a)

    def test_scenario_and_routes_compose(self):
        found = build_starter(
            self.root, scenario="solo", routes=("local",),
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "solo")
        self.assertEqual(found.fields["routes"], "local")
        self.assertTrue((self.root / "documentation/protocol/route-local.md").is_file())
        self.assertEqual(
            scenarioprofile.parse_scenario(self.notes()), "solo",
        )

    def test_a_route_alone_records_no_scenario(self):
        found = build_starter(self.root, routes=("local",))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["scenario"], "none")
        self.assertNotIn("gameright-scenario", self.notes())


def proof_registry() -> Registry:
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


def call_proof(root: Path, registry) -> tuple[str, dict, str]:
    command = registry.get("setup", "proof")
    values = {"root": str(root), "check": False, "record": False}
    out = Reporter(io.StringIO())
    ctx = Context(command, SimpleNamespace(**values), out, registry)
    status, fields = setupproof.proof(ctx)
    return status, fields, "\n".join(out.buffered)


class ProofProfileTests(unittest.TestCase):
    def test_closing_excluded_follows_the_profile(self):
        base = setupproof.EXCLUDED
        self.assertEqual(setupproof.closing_excluded(None), base)
        self.assertEqual(setupproof.closing_excluded("solo"), base)
        shared = setupproof.closing_excluded("shared")
        self.assertEqual(shared[: len(base)], base)
        self.assertEqual(
            [step for step, _reason in shared[len(base):]],
            ["status claims-check", "status decisions-check",
             "status gates-check"],
        )

    def test_shared_tree_renders_the_coordination_steps_excluded(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("shared"),
            "CHANGELOG.md": "# Changelog\n",
        })
        self.addCleanup(tmp.cleanup)
        status, fields, text = call_proof(root, proof_registry())
        self.assertEqual(fields["scenario"], "shared")
        self.assertIn("Scenario: the shared profile", text)
        for step in ("status claims-check", "status decisions-check",
                     "status gates-check"):
            self.assertIn(f"- {step}: EXCLUDED", text)

    def test_solo_tree_never_carries_the_coordination_steps(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("solo"),
            "CHANGELOG.md": "# Changelog\n",
        })
        self.addCleanup(tmp.cleanup)
        status, fields, text = call_proof(root, proof_registry())
        self.assertEqual(fields["scenario"], "solo")
        self.assertNotIn("claims-check", text)
        self.assertNotIn("gates-check", text)

    def test_no_scenario_renders_exactly_the_standing_set(self):
        tmp, root = make_tree({"CHANGELOG.md": "# Changelog\n"})
        self.addCleanup(tmp.cleanup)
        status, fields, text = call_proof(root, proof_registry())
        self.assertEqual(fields["scenario"], "none")
        self.assertNotIn("Scenario:", text)
        self.assertIn("prove deps: EXCLUDED", text)
        self.assertNotIn("claims-check", text)

    def test_an_unreadable_scenario_block_refuses_plainly(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("bogus"),
            "CHANGELOG.md": "# Changelog\n",
        })
        self.addCleanup(tmp.cleanup)
        status, fields, _text = call_proof(root, proof_registry())
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "scenario-unreadable")


class CiProfileTests(unittest.TestCase):
    def test_shared_with_the_declaration_wires_the_coordination_jobs(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("shared"),
            "documentation/design/status.yaml": "requesters: {}\n",
        })
        self.addCleanup(tmp.cleanup)
        surfaces, problems = detect_surfaces(root)
        self.assertEqual(problems, [])
        for surface in ("claims", "decisions", "gates"):
            self.assertIn(surface, surfaces)
        found = build_ci(root)
        self.assertEqual(found.status, "PASS", found.lines)
        workflow = (root / ".github/workflows/gameright.yml").read_text(
            encoding="utf-8",
        )
        for command in ("claims-check", "decisions-check", "gates-check"):
            self.assertIn(f"gameright status {command} --root .", workflow)

    def test_shared_without_the_declaration_wires_no_coordination_job(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("shared"),
        })
        self.addCleanup(tmp.cleanup)
        surfaces, problems = detect_surfaces(root)
        self.assertEqual(problems, [])
        for surface in ("claims", "decisions", "gates"):
            self.assertNotIn(surface, surfaces)

    def test_solo_with_the_declaration_wires_no_coordination_job(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("solo"),
            "documentation/design/status.yaml": "requesters: {}\n",
        })
        self.addCleanup(tmp.cleanup)
        surfaces, problems = detect_surfaces(root)
        self.assertEqual(problems, [])
        for surface in ("claims", "decisions", "gates"):
            self.assertNotIn(surface, surfaces)

    def test_an_unreadable_scenario_block_is_a_problem(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_scenario("bogus"),
            "documentation/design/status.yaml": "requesters: {}\n",
        })
        self.addCleanup(tmp.cleanup)
        _surfaces, problems = detect_surfaces(root)
        self.assertTrue(any("not a scenario profile" in p for p in problems))


def notes_with_posture(posture: scenarioprofile.Posture) -> str:
    return (
        "# Setup notes\n\nThe record.\n\n## Scenario\n\n"
        + scenarioprofile.render_block(
            "shared", "2026-12-17", posture)
        + "\n"
    )


class PostureTests(unittest.TestCase):
    """The posture keys (issue #944): one block carries the
    profile and the posture; defaults are the standing
    shape; a malformed value refuses in plain words."""

    def test_posture_round_trip(self):
        posture = scenarioprofile.Posture("local-git", True)
        text = notes_with_posture(posture)
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed, posture)

    def test_absent_keys_are_the_defaults(self):
        text = notes_with_scenario("solo")
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed, scenarioprofile.DEFAULT_POSTURE)

    def test_no_block_is_the_default_posture(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertEqual(posture, scenarioprofile.DEFAULT_POSTURE)

    def test_a_posture_only_block_reads_back(self):
        text = (
            "# Setup notes\n\n"
            + scenarioprofile.render_block(
                None, "2026-12-17",
                scenarioprofile.Posture("none", False))
            + "\n"
        )
        self.assertIsNone(scenarioprofile.parse_scenario(text))
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed.source_control, "none")

    def test_a_malformed_source_control_refuses_plainly(self):
        text = notes_with_posture(
            scenarioprofile.Posture("shared", False))
        text = text.replace(
            "- source_control: shared", "- source_control: bogus")
        _parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNotNone(problem)
        self.assertIn("bogus", problem)
        self.assertIn("github, local-git, none", problem)

    def test_a_malformed_read_only_refuses_plainly(self):
        text = notes_with_posture(
            scenarioprofile.Posture("github", False))
        text = text.replace("- read_only: false", "- read_only: yes")
        _parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNotNone(problem)
        self.assertIn("yes", problem)

    @requires_full_surface
    def test_starter_records_and_changes_the_posture(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, source_control="none")
        self.assertEqual(found.fields["source_control"], "none")
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertEqual(posture.source_control, "none")
        found = build_starter(root, source_control="github")
        self.assertEqual(found.fields["source_control"], "github")
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertEqual(posture.source_control, "github")
        self.assertTrue(
            any("posture:" in line for line in found.lines))

    def test_starter_refuses_a_malformed_posture_value(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(root, source_control="bogus")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("bogus" in line for line in found.lines))

    def test_the_default_render_is_byte_identical(self):
        plain = scenarioprofile.render_block("shared", "2026-12-14")
        self.assertNotIn("source_control", plain)
        self.assertNotIn("read_only", plain)

    def test_the_web_search_setting_round_trips(self):
        posture = scenarioprofile.Posture(
            "github", False, understand_web_search=True)
        text = notes_with_posture(posture)
        self.assertIn("- understand_web_search: true", text)
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertEqual(parsed, posture)

    def test_an_absent_web_search_key_is_the_default(self):
        text = notes_with_posture(
            scenarioprofile.Posture("github", False))
        text = text.replace(
            "- understand_web_search: false\n", "")
        parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNone(problem)
        self.assertFalse(parsed.understand_web_search)

    def test_a_malformed_web_search_value_refuses_plainly(self):
        text = notes_with_posture(scenarioprofile.Posture(
            "github", False, understand_web_search=True))
        text = text.replace(
            "- understand_web_search: true",
            "- understand_web_search: sometimes")
        _parsed, problem = scenarioprofile.parse_posture(text)
        self.assertIsNotNone(problem)
        self.assertIn("sometimes", problem)
        self.assertIn("neither true nor false", problem)

    def test_recorded_settings_name_value_and_source(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": notes_with_posture(
                scenarioprofile.Posture(
                    "github", False,
                    understand_web_search=True)),
        })
        self.addCleanup(tmp.cleanup)
        reads, problem = scenarioprofile.setting_reads(root)
        self.assertIsNone(problem)
        self.assertEqual(
            reads, {"understand_web_search": (True, True)})
        values, problem = scenarioprofile.recorded_settings(root)
        self.assertIsNone(problem)
        self.assertEqual(values, {"understand_web_search": True})
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        reads, problem = scenarioprofile.setting_reads(root)
        self.assertIsNone(problem)
        self.assertEqual(
            reads, {"understand_web_search": (False, False)})

    @requires_full_surface
    def test_starter_records_and_changes_the_setting(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(
            root, understand_web_search="true")
        self.assertEqual(found.status, "PASS")
        self.assertIs(found.fields["understand_web_search"], True)
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertTrue(posture.understand_web_search)
        found = build_starter(
            root, understand_web_search="false")
        self.assertIs(found.fields["understand_web_search"], False)
        posture, problem = scenarioprofile.recorded_posture(root)
        self.assertIsNone(problem)
        self.assertFalse(posture.understand_web_search)

    def test_starter_refuses_a_malformed_setting_value(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        found = build_starter(
            root, understand_web_search="sometimes")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("sometimes" in line for line in found.lines))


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

    def _writes(self, notes):
        raise NotImplementedError

    def test_block_writes_carry_lf_bytes(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        notes = root / "SETUP_NOTES.md"
        seen: list[dict] = []
        real_write_text = Path.write_text

        def recording(self, data, *args, **kwargs):
            seen.append(kwargs)
            return real_write_text(self, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", recording):
            self._writes(notes)
        self.assertTrue(seen)
        for kwargs in seen:
            self.assertEqual(kwargs.get("newline"), "\n")
            self.assertEqual(kwargs.get("encoding"), "utf-8")
        data = notes.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"\n", data)

    def _writes(self, notes):
        scenarioprofile.write_block(notes, "shared", "2026-12-17")
        notes.write_text(
            notes.read_text(encoding="utf-8") + "\nProse.\n",
            encoding="utf-8", newline="\n",
        )
        scenarioprofile.write_block(notes, "solo", "2026-12-18")


if __name__ == "__main__":
    unittest.main()
