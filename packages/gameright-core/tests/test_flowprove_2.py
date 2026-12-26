from flowprovekit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, flowprove, flowrun, flowsteps, mcp
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry, load_registry
from flowprovekit import IMPLEMENT_OFF, LANDING_MALFORMED, LANDING_MISSED, LANDING_PASSING, NO_PROVE, PROVE_AGENT, TASK, entry_of, git, make_tree, run_chain, run_prove, verdicts_of, write


@unittest.skipUnless(
    "prove prove" in {c.id for c in load_registry().commands()},
    "the prove toolset is not installed — the umbrella names its "
    "judging install from the installed distributions, so a "
    "core-only install honestly refuses it",
)
class UmbrellaLandingTests(unittest.TestCase):
    """The interim binding's landing half (issue #658,
    #552 §3's remainder): the gate at the finish of the
    umbrella, the verdict composing both halves, and the
    absence named when no declaration stands."""

    def git_tree(self, landing: str | None = None) -> Path:
        root = make_tree(declaration=IMPLEMENT_OFF.replace(
            "impl: prove-cases", "impl: prove-umbrella"))
        write(root, "design/routes.yaml", "stray_ok: [src]\n")
        write(root, "tools/exit_fail.py", "import sys\nsys.exit(1)\n")
        if landing is not None:
            write(root, "design/landing.yaml", landing)
        git(root, "init", "-q", ".")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "baseline")
        write(root, "src/combat/guard.gd", "extends Node  # changed\n")
        return root

    def test_a_missed_landing_check_fails_the_step_naming_the_half(self):
        root = self.git_tree(landing=LANDING_MISSED)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["outcome"], "FAIL")
        self.assertEqual(fields["cases_run"], 1)
        self.assertEqual(fields["landing_result"], "FAIL")
        self.assertEqual(fields["landing_state"], "missed")
        self.assertIn("the landing half failed the step", out)
        self.assertIn("the umbrella stands PASS", out)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["outcome"], "FAIL")
        self.assertEqual(entry["landing"]["state"], "missed")
        self.assertEqual(entry["landing"]["result"], "FAIL")
        self.assertEqual(entry["landing"]["checks"], 2)
        self.assertEqual(entry["landing"]["passed"], 1)
        self.assertEqual(entry["landing"]["missed"], 1)
        self.assertIn("the landing half failed the step", entry["detail"])
        text = verdicts_of(root)
        self.assertIn("landing check: MISS", text)
        self.assertIn("MISS patrol-standing", text)
        self.assertIn("outcome: FAIL", text)

    def test_a_passing_declaration_stands_both_halves_on_the_record(self):
        root = self.git_tree(landing=LANDING_PASSING)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["outcome"], "PASS")
        self.assertEqual(fields["landing_result"], "PASS")
        self.assertEqual(fields["landing_state"], "clear")
        entry = entry_of(root, "prove")
        self.assertEqual(entry["outcome"], "PASS")
        self.assertEqual(entry["landing"]["state"], "clear")
        self.assertEqual(entry["landing"]["result"], "PASS")
        self.assertEqual(entry["landing"]["checks"], 1)
        self.assertEqual(entry["landing"]["passed"], 1)
        text = verdicts_of(root)
        self.assertIn("landing check: PASS", text)
        self.assertIn("ok boot-clean", text)
        self.assertIn("outcome: PASS", text)

    def test_no_declaration_runs_the_umbrella_alone_naming_the_absence(self):
        root = self.git_tree()
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["outcome"], "PASS")
        self.assertEqual(fields["landing_state"], "absent")
        self.assertNotIn("landing_result", fields)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["landing"], {"state": "absent"})
        self.assertIn("none declared", entry["detail"])
        text = verdicts_of(root)
        self.assertIn("declares no landing checks", text)
        self.assertNotIn("landing check: PASS", text)
        self.assertIn("outcome: PASS", text)

    def test_a_malformed_declaration_is_the_landing_half_failing(self):
        root = self.git_tree(landing=LANDING_MALFORMED)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["outcome"], "FAIL")
        self.assertEqual(fields["landing_result"], "FAIL")
        self.assertEqual(fields["landing_state"], "defective")
        entry = entry_of(root, "prove")
        self.assertEqual(entry["landing"]["state"], "defective")
        self.assertIn("malformed", verdicts_of(root))


class RefusalTests(unittest.TestCase):
    def test_no_prove_step_refuses(self):
        root = make_tree(declaration=NO_PROVE)
        status, lines, fields, _r = run_prove(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-prove-step")
        self.assertIn("no step named 'prove'", "\n".join(lines))

    def test_an_agent_prove_has_no_runner(self):
        root = make_tree(declaration=PROVE_AGENT)
        status, lines, fields, _r = run_prove(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-runner-for-form")
        self.assertIn("not a form the binding runs", "\n".join(lines))

    def test_an_unrun_implement_refuses_in_plain_words(self):
        root = make_tree()
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "input-not-standing")
        self.assertIn("has not run", out)

    def test_a_terminal_prove_is_not_rerun_under_the_same_run(self):
        root = make_tree()
        run_chain(root)
        run_prove(root)
        status, lines, fields, _r = run_prove(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("terminal", "\n".join(lines))

    def test_a_vanished_diff_is_a_failed_step(self):
        root = make_tree()
        run_chain(root)
        (root / "flow-runs" / "run1" / "diff.patch").unlink()
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["state"], "failed")
        self.assertEqual(entry_of(root, "prove")["state"], "failed")
        self.assertIn("does not stand in the tree", out)


class SurfaceTests(unittest.TestCase):
    def run_handler(self, root: Path, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root), config="", experiment="", task=TASK,
            task_file="", run="run1", timeout=120,
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        ctx = Context(registry.get("flow", "prove"), args, out, registry)
        status, fields = flowprove.flow_prove(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_runs_the_step(self):
        root = make_tree(declaration=IMPLEMENT_OFF, cases=None)
        status, fields, out = self.run_handler(root)
        self.assertEqual(status, "INFO", out)
        self.assertEqual(fields["state"], "done")
        self.assertEqual(fields["outcome"], "UNPROVED")

    def test_the_handler_refuses_with_no_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, out = self.run_handler(Path(tmp))
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-declaration")

    def test_flow_prove_is_an_mcp_write(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("flow", "prove")
        self.assertTrue(mcp.command_writes(command, {}))
        self.assertEqual(mcp.ACCESS["flow prove"], "write")


if __name__ == "__main__":
    unittest.main()
