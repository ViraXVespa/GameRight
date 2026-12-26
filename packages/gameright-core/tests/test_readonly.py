"""The read-only posture's classification (issue #1123): the
whole registry classified, the two classifications agreeing, and
each class's behaviour witnessed on a specimen tree.

Issue #944 landed the posture with its surfaces wired by hand;
this build classified every acting surface and wired the rest
through the dispatch gate (``readonly.gate``, consulted by
``judge.dispatch`` — the layer both doors pass through). The
pins here are the classification's own: completeness against
the live registry (an unclassified acting command is a named
failure, the guard the MCP classification's own completeness
pin carries, in the same shape), agreement with the MCP
classification where the two overlap, and the face's
witnesses — a read running untouched, a read form running as
its form and saying so, a stand-down naming the posture, the
completeness read failing on a planted unclassified command.
"""
from __future__ import annotations

import argparse
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli, mcp, readonly, scenarioprofile
from gameright.core.registry import GROUP_NAMES, load_registry


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def run_cli(root: Path, *argv: str) -> tuple[int, str]:
    """Run the CLI with ``root`` as the working directory."""
    import os

    previous = Path.cwd()
    os.chdir(root)
    try:
        stream = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(err):
            code = cli.main(list(argv))
        return code, stream.getvalue() + err.getvalue()
    finally:
        os.chdir(previous)


def write_notes(root: Path, posture: scenarioprofile.Posture) -> None:
    (root / "SETUP_NOTES.md").write_text(
        "# Notes\n\n"
        + scenarioprofile.render_block("shared", "2026-12-17", posture),
        encoding="utf-8",
    )


class _Out:
    """The gate's reporter surface: lines, collected."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def line(self, text: str) -> None:
        self.lines.append(text)

    def extend(self, lines) -> None:
        self.lines.extend(lines)


def gate_call(root: Path, command_id: str, arguments: dict):
    """One dispatch-gate call over a specimen argument set.

    Returns (found, args, out): the gate's Found (None when the
    handler may run), the (possibly transformed) arguments, and
    the reporter's lines.
    """
    registry = load_registry()
    group, name = command_id.split(" ", 1)
    command = registry.get(group, name)
    args = argparse.Namespace(root=str(root), **arguments)
    out = _Out()
    ctx = SimpleNamespace(args=args, out=out)
    return readonly.gate(command, ctx), args, out


# Stated specimen arguments for every argument-decided
# (predicate) command the gate governs: a writing form and a
# reading form, read against mcp.command_writes' own predicates.
GATE_SPECIMENS: dict[str, tuple[dict, dict]] = {
    "img keytest": ({"make_truth": True}, {}),
    "prove unused": ({"plan_out": "plan.md"}, {}),
    "shot bake": ({}, {"list": True}),
    "prove chunk-finish": ({"plan_out": "plan.md"}, {}),
    "prove affected-tests": ({"emit_ci": "ci.yml"}, {}),
    "prove baselines": ({"save": True}, {}),
    "prove docs-size": ({"save_baseline": "b.json"}, {}),
    "prove file-cap": ({"save_baseline": "b.json"}, {}),
    "prove script-cap": ({"save_baseline": "b.json"}, {}),
    "prove warnscan": ({"save_baseline": "b.json"}, {}),
    "lint blanks": ({}, {"dry_run": True}),
    "lint move": ({}, {"dry_run": True}),
    "lint requal": ({}, {"check": True}),
    "lint split": ({"plan": "plan.json"}, {}),
    "lint pysplit": ({"plan": "plan.json"}, {"dry_run": True}),
    "shot campaign": ({"dry_run": False}, {"dry_run": True}),
    "shot diff": ({"out": "o.png"}, {}),
    "shot movie": ({}, {"dry_run": True}),
    "shot textsize": ({"from_dir": "d", "out": "o"}, {"from_dir": "d"}),
    "shot timeline": ({}, {"dry_run": True}),
    "shot tutorial": ({"run": True}, {}),
    "media clip": ({"op": "concat"}, {"op": "info"}),
    "media composite": ({}, {"verify": "still.png"}),
    "media sfx": ({}, {"dry_run": True}),
    "img compare": ({"heatmap": "h.png"}, {}),
    "ship mips": ({}, {"check": True}),
    "ship pages-hash": ({"out": "stamp.txt"}, {}),
    "doc changelog": ({"action": "assemble"}, {"action": "check"}),
    "doc code-map": ({"action": "sync"}, {"action": "check"}),
    "doc mcp-fresh": ({"refresh": True}, {}),
    "doc mcp-providers": ({"action": "enumerate"}, {"action": "list"}),
    "doc new": ({}, {"dry_run": True}),
    "doc patch": ({}, {"dry_run": True}),
    "doc prune": ({"apply": True}, {}),
    "doc task": ({"action": "new"}, {"action": "list"}),
    "doc tunable": ({"action": "set"}, {"action": "get"}),
    "setup ci": ({}, {"check": True}),
    "setup hooks": ({}, {"check": True}),
    "setup pretool": ({}, {"check": True}),
    "setup merge-driver": ({}, {"list": True}),
    "setup proof": ({"record": True}, {}),
    "status bot-status": ({}, {"dry_run": True}),
    "status friction-scrape": ({"record": "hit"}, {}),
    "status populate": ({}, {"dry_run": True}),
    "signal board-reconcile": ({"apply": True}, {}),
    "signal figcheck": ({"apply": True}, {}),
    "signal merge-regen": ({"apply": True}, {}),
    "signal token": ({"action": "issue"}, {"action": "list"}),
    "signal worktrees": ({"action": "assign"}, {"action": "list"}),
}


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
        class Stub:
            def commands(self):
                return [
                    SimpleNamespace(id="prove file-cap"),
                    SimpleNamespace(id="zz future-writer"),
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


class WitnessTests(unittest.TestCase):
    """The face's witnesses, on specimen trees through the CLI."""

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

    def test_read_runs_untouched(self) -> None:
        code, out = run_cli(self.root, "doc", "changelog", "check")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertNotIn("read-only posture is on", out)
        self.assertNotIn("stands down", out)

    def test_read_form_runs_and_says_so(self) -> None:
        # setup ci is core's own: its read form is the drift
        # check, so a lay-down call under the posture runs the
        # check, says so, and writes no workflow.
        code, out = run_cli(self.root, "setup", "ci")
        self.assertIn("takes its read form (the drift check)", out)
        self.assertFalse((self.root / ".github").exists())

    @requires_full_surface
    def test_read_form_dry_run_witness(self) -> None:
        target = self.root / "blanks.md"
        target.write_text("a\n\n\nb\n", encoding="utf-8")
        code, out = run_cli(
            self.root, "lint", "blanks", "--path", "blanks.md"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("takes its read form (a dry run)", out)
        self.assertIn("dry_run=True", out)
        self.assertEqual(target.read_text(encoding="utf-8"), "a\n\n\nb\n")

    def test_stand_down_names_the_posture(self) -> None:
        code, out = run_cli(
            self.root,
            "status",
            "record-append",
            "--file",
            "record.md",
            "--title",
            "T",
            "--entry",
            "x",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("stands down", out)
        self.assertIn("read_only: true", out)
        self.assertIn("stood_down=True", out)
        self.assertFalse((self.root / "record.md").exists())

    def test_handler_wired_surface_keeps_its_own_words(self) -> None:
        # The packet is wired in its handler (issue #944): its
        # own dry-run words stand, and the gate's read-form
        # line never appears — the gate defers.
        (self.root / "design" / "status.yaml").write_text(
            "requesters:\n  me:\n    read: checkout\n"
            "repos:\n  - acme/widgets\n"
            "checkouts:\n  acme/widgets: .\n",
            encoding="utf-8",
        )
        _code, out = run_cli(
            self.root, "status", "packet", "--requester", "me"
        )
        self.assertIn("this packet run is a dry run", out)
        self.assertNotIn("takes its read form", out)

    @requires_full_surface
    def test_roadmap_diagnose_fix_stands_down(self) -> None:
        # The roadmap's wiring stands in its handler: diagnose
        # is its read form, but the --fix form applies its
        # remedies, so under the posture it stands down by
        # name in the handler's own dispatch.
        code, out = run_cli(
            self.root, "doc", "roadmap", "diagnose", "--fix"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("The roadmap diagnose action stands down", out)
        self.assertIn("stood_down=True", out)

    def test_acting_tree_unaffected(self) -> None:
        write_notes(
            self.root, scenarioprofile.Posture("github", False)
        )
        code, out = run_cli(
            self.root,
            "status",
            "record-append",
            "--file",
            "record.md",
            "--title",
            "T",
            "--entry",
            "x",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertTrue((self.root / "record.md").exists())

    @requires_full_surface
    def test_acting_tree_dry_run_witness(self) -> None:
        write_notes(
            self.root, scenarioprofile.Posture("github", False)
        )
        target = self.root / "blanks.md"
        target.write_text("a\n\n\nb\n", encoding="utf-8")
        code, out = run_cli(
            self.root, "lint", "blanks", "--path", "blanks.md"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("dry_run=False", out)
        self.assertEqual(target.read_text(encoding="utf-8"), "a\n\nb\n")


class StarterTests(unittest.TestCase):
    """The starter's stated form: a lay-down stands down on a
    read-only tree; its classify form reads; a run naming a
    posture state is the change act and proceeds."""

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

    def test_lay_down_stands_down(self) -> None:
        before = sorted(
            p.relative_to(self.root)
            for p in self.root.rglob("*")
            if p.is_file()
        )
        code, out = run_cli(self.root, "setup", "starter")
        self.assertEqual(code, 0, out)
        self.assertIn("The starter stands down", out)
        self.assertIn("stood_down=True", out)
        after = sorted(
            p.relative_to(self.root)
            for p in self.root.rglob("*")
            if p.is_file()
        )
        self.assertEqual(before, after)

    def test_classify_reads(self) -> None:
        code, out = run_cli(self.root, "setup", "starter", "--classify")
        self.assertEqual(code, 0, out)
        self.assertNotIn("stands down", out)

    @requires_full_surface
    def test_posture_naming_run_is_the_change_act(self) -> None:
        code, out = run_cli(
            self.root, "setup", "starter", "--read-only", "false"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        posture, problem = scenarioprofile.recorded_posture(self.root)
        self.assertIsNone(problem)
        self.assertFalse(posture.read_only)


if __name__ == "__main__":
    unittest.main()
