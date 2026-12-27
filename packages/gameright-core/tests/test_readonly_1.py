from __future__ import annotations
from readonlykit import *  # noqa: F401,F403
import argparse
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import cli, mcp, readonly, scenarioprofile
from gameright.core.registry import GROUP_NAMES, NO_SAVE, SAVE_FORM, load_registry, read_form
from readonlykit import GATE_SPECIMENS, _Out, gate_call, requires_full_surface, write_notes


@requires_full_surface
class CompletenessTests(unittest.TestCase):
    """The mechanical read: the classification covers the
    registry as it stands, in both directions."""

    def test_every_command_classified(self) -> None:
        registry = load_registry()
        self.assertEqual(readonly.missing_classifications(registry), [])
        for command in registry.commands():
            self.assertIsNotNone(
                readonly.classify(command.id), command.id
            )

    def test_no_stale_entries(self) -> None:
        registry = load_registry()
        self.assertEqual(readonly.stale_entries(registry), [])

    def test_planted_unclassified_command_is_named(self) -> None:
        # The completeness read derives from the definitions
        # themselves (issue #2237): the planted pair carries its
        # declarations as attributes, as a Command does — one
        # declared, one not.
        class Stub:
            def commands(self):
                return [
                    SimpleNamespace(
                        id="prove file-cap",
                        access="write",
                        posture=read_form(NO_SAVE, SAVE_FORM),
                    ),
                    SimpleNamespace(
                        id="zz future-writer", access=None, posture=None
                    ),
                ]

        self.assertEqual(
            readonly.missing_classifications(Stub()),
            ["zz future-writer"],
        )


@requires_full_surface
class AgreementTests(unittest.TestCase):
    """The two classifications agree where they overlap: reads
    are ACCESS's own set, and an ACCESS writer is never
    classified a read."""

    def test_reads_are_the_access_reads(self) -> None:
        registry = load_registry()
        for command in registry.commands():
            if mcp.ACCESS.get(command.id) == "read":
                self.assertNotIn(command.id, readonly.CLASS)
                self.assertEqual(
                    readonly.classify(command.id), readonly.READ
                )

    def test_writers_are_never_reads(self) -> None:
        registry = load_registry()
        for command in registry.commands():
            if mcp.ACCESS.get(command.id) == "write":
                entry = readonly.entry_for(command.id)
                self.assertIsNotNone(entry, command.id)
                self.assertIn(
                    entry.kind,
                    (readonly.READ_FORM, readonly.STAND_DOWN),
                )

    def test_flag_shaped_predicate_arguments(self) -> None:
        # prove baselines' --save and board-reconcile's --apply
        # are flags: through the MCP door they arrive as JSON
        # booleans, and a predicate reading them as option
        # values never fires — the save/apply call would pass
        # a read-only server as a read. Pinned as flags.
        registry = load_registry()
        baselines = registry.get("prove", "baselines")
        self.assertTrue(mcp.command_writes(baselines, {"save": True}))
        self.assertFalse(mcp.command_writes(baselines, {"save": False}))
        reconcile = registry.get("signal", "board-reconcile")
        self.assertTrue(
            mcp.command_writes(reconcile, {"apply": True})
        )
        self.assertFalse(
            mcp.command_writes(reconcile, {"apply": False})
        )

    def test_predicates_cover_the_writing_actions(self) -> None:
        # Two writing forms the predicates missed, found by
        # this build's agreement sweep: the changelog's land
        # action (it renames the entry files — the landing
        # assignment — and honours --dry-run like assemble)
        # and the roadmap's diagnose --fix (diagnose reads;
        # its fix form applies the render remedies).
        registry = load_registry()
        changelog = registry.get("doc", "changelog")
        self.assertTrue(
            mcp.command_writes(changelog, {"action": "land"})
        )
        self.assertTrue(
            mcp.command_writes(changelog, {"action": "assemble"})
        )
        self.assertFalse(
            mcp.command_writes(
                changelog, {"action": "land", "dry_run": True}
            )
        )
        roadmap = registry.get("doc", "roadmap")
        self.assertTrue(
            mcp.command_writes(
                roadmap, {"action": "diagnose", "fix": True}
            )
        )
        self.assertFalse(
            mcp.command_writes(roadmap, {"action": "diagnose"})
        )


@requires_full_surface
class GateSpecimenTests(unittest.TestCase):
    """The agreement at the call level: for every argument-
    decided command the gate governs, a call ACCESS rules
    writing never runs untouched (it takes its read form —
    after which the call reads — or stands down), and a call
    ACCESS rules reading runs exactly as called."""

    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "design").mkdir()
        write_notes(
            self.root, scenarioprofile.Posture("github", True)
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_specimens_cover_the_governed_predicates(self) -> None:
        governed = {
            command_id
            for command_id, entry in readonly.CLASS.items()
            if entry.locus == readonly.GATE
            and not isinstance(mcp.ACCESS.get(command_id), str)
        }
        self.assertEqual(set(GATE_SPECIMENS), governed)

    def test_writing_calls_never_run_untouched(self) -> None:
        registry = load_registry()
        for command_id, (writing, _reading) in GATE_SPECIMENS.items():
            group, name = command_id.split(" ", 1)
            command = registry.get(group, name)
            self.assertTrue(
                mcp.command_writes(command, writing),
                f"{command_id} writing specimen must write",
            )
            found, args, _out = gate_call(self.root, command_id, writing)
            if found is not None:
                self.assertTrue(found.fields.get("stood_down"), command_id)
            else:
                # The read form ran: the transformed call reads.
                self.assertFalse(
                    mcp.command_writes(command, dict(vars(args))),
                    command_id,
                )

    def test_reading_calls_run_as_called(self) -> None:
        registry = load_registry()
        for command_id, (_writing, reading) in GATE_SPECIMENS.items():
            group, name = command_id.split(" ", 1)
            command = registry.get(group, name)
            self.assertFalse(
                mcp.command_writes(command, reading),
                f"{command_id} reading specimen must read",
            )
            before = dict(reading)
            found, args, out = gate_call(self.root, command_id, reading)
            self.assertIsNone(found, command_id)
            self.assertEqual(dict(vars(args)), {"root": str(self.root), **before})
            self.assertEqual(out.lines, [], command_id)

    def test_textsize_capture_form_stands_down(self) -> None:
        # The transform clears --out; a capture-form call (no
        # --from-dir) still writes after it, so the gate's
        # re-judgement stands the call down instead.
        found, _args, _out = gate_call(
            self.root, "shot textsize", {"out": "o"}
        )
        self.assertIsNotNone(found)
        self.assertTrue(found.fields.get("stood_down"))

    def test_unclassified_command_stands_down(self) -> None:
        command = SimpleNamespace(id="zz future-writer")
        args = argparse.Namespace(root=str(self.root))
        ctx = SimpleNamespace(args=args, out=_Out())
        found = readonly.gate(command, ctx)
        self.assertIsNotNone(found)
        self.assertTrue(found.fields.get("stood_down"))
        self.assertTrue(found.fields.get("unclassified"))
