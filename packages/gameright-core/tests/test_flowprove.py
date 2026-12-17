"""The runnable Prove step (issue #552, S5) and its
per-step test rig (design §8): the P binding to #545's
prove-cases machinery — selection by the change read out
of the run's diff artefact, the selected cases run through
the shipped runner, and the verdicts artefact read back
from the verdict ledger (verdict fidelity: the record's
outcome equals the ledger's standing rows, stamps and
all); the baseline capture when the diff stands as a
recorded absence; the no-setup tree reading UNPROVED, a
verdict rather than a crash; a failing case reading FAIL
with its failure classes; the interim prove-umbrella
binding over the working tree; the recorded skip (the run
ends unproved on its face); the refusals (no prove step, a
step form with no runner, an input not standing, a
terminal prove re-run); the diff change-set reader
(deletions and renames carry their status letters); and
the surfaces (the handler, the MCP write classification).

Fixture trees are temporary directories carrying a written
declaration and a written case universe; the upstream
steps run through their own runners (the gather with a
stub packet builder, understand/implement by deposit), and
the case runner is stamped by a fake judging install, as
#545's own suites stamp it.
"""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src")
)

from gameright.core import definitions, flowprove, flowrun, flowsteps, mcp
from gameright.core.contract import Reporter
from gameright.core.flowprove import _diff_change_set, execute_prove
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from gameright.core.judge import Judge
from gameright.core.registry import Context, Registry, load_registry
from gameright.prove import caseledger

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)
TASK = "Fix the guard's patrol timing"
PY = sys.executable
FAKE_JUDGE = Judge("gameright-prove", "9.9.9-test", "installed", Path("/fake"))

DECLARATION = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
"""

UMBRELLA = DECLARATION.replace("impl: prove-cases", "impl: prove-umbrella")

IMPLEMENT_OFF = DECLARATION.replace(
    "  implement:\n    kind: agent\n",
    "  implement:\n    enabled: false\n"
    "    why: the baseline capture arm\n"
    "    kind: agent\n",
)

PROVE_OFF = DECLARATION.replace(
    "  prove:\n    kind: harness\n",
    "  prove:\n    enabled: false\n"
    "    why: the no-prove control arm\n"
    "    kind: harness\n",
)

NO_PROVE = DECLARATION.replace(
    "  prove:\n    kind: harness\n    impl: prove-cases\n"
    "    language: flow-prove\n",
    "",
)

PROVE_AGENT = DECLARATION.replace(
    "  prove:\n    kind: harness\n    impl: prove-cases\n"
    "    language: flow-prove\n",
    "  prove:\n    kind: agent\n    language: flow-prove\n"
    "    needs: [diff]\n    produces: [verdicts]\n",
)

CODE_MAP = """\
# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
"""

CASES = f"""\
cases:
  guard-holds:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  guard-broken:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/fail_result.py'
    judge: result
    classes: [drift]
  boot-clean:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""

CASES_PASSING = f"""\
cases:
  guard-holds:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot-clean:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""

SCRIPTS = {
    "tools/pass_result.py": "print('RESULT PASS')\n",
    "tools/fail_result.py": (
        "import sys\nprint('RESULT FAIL the patrol broke')\nsys.exit(1)\n"
    ),
    "tools/exit_ok.py": "print('booting clean')\n",
}

APPROACH = "The patrol's timing is the outcome; instrument, then fix.\n"

DIFF_COMBAT = (
    "diff --git a/src/combat/guard.gd b/src/combat/guard.gd\n"
    "--- a/src/combat/guard.gd\n"
    "+++ b/src/combat/guard.gd\n"
    "@@ -1 +1 @@\n"
    "-extends Node\n"
    "+extends Node  # patrol timer fixed\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def make_tree(
    declaration: str = DECLARATION, cases: str | None = CASES_PASSING
) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "design/flow.yaml", declaration)
    write(root, "design/code-map.md", CODE_MAP)
    if cases is not None:
        write(root, "design/prove_cases.yaml", cases)
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    for rel, text in SCRIPTS.items():
        write(root, rel, text)
    return root


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@t",
         "-c", "user.name=t", *argv],
        check=True, capture_output=True, text=True,
    )


class FakePacket:
    def __init__(self, lines, missing=()):
        self.lines = lines
        self.missing = list(missing)


def fake_builder(root, target, registry):
    return FakePacket([f"# Context packet: {target}", "body"])


def deposit(text: str):
    def run(assignment):
        assignment["artefact_path"].write_text(text, encoding="utf-8", newline="\n")
    return run


def run_chain(root: Path, diff: str = DIFF_COMBAT) -> None:
    """Gather (assembly, stub builder) → understand →
    implement, leaving the run's diff standing sealed."""
    status, _l, _f, _r = execute_gather(
        root, root / "design" / "flow.yaml", task=TASK,
        run_id="run1", moment=NOW, packet_builder=fake_builder,
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, root / "design" / "flow.yaml", step_name="understand",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(APPROACH),
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, root / "design" / "flow.yaml", step_name="implement",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(diff),
    )
    assert status == "PASS", status


def run_prove(root: Path, **kwargs):
    kwargs.setdefault("moment", NOW)
    kwargs.setdefault("run_id", "run1")
    kwargs.setdefault("judge", FAKE_JUDGE)
    return execute_prove(
        root, root / "design" / "flow.yaml", task=TASK, **kwargs
    )


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entry_of(root: Path, step_name: str, run_id: str = "run1") -> dict:
    for item in record_of(root, run_id)["steps"]:
        if item["step"] == step_name:
            return item
    raise AssertionError(f"no {step_name} entry in the record")


def verdicts_of(root: Path, run_id: str = "run1") -> str:
    path = root / "flow-runs" / run_id / "verdicts.md"
    return path.read_text(encoding="utf-8")


class CasesBindingTests(unittest.TestCase):
    def test_a_failing_case_reads_fail_with_its_classes(self):
        root = make_tree(cases=CASES)
        run_chain(root)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["outcome"], "FAIL")
        self.assertEqual(fields["failed_classes"], ["drift"])
        self.assertEqual(fields["cases_run"], 2)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["state"], "done")
        self.assertEqual(entry["arm"], "prove-cases")
        self.assertEqual(entry["outcome"], "FAIL")
        self.assertEqual(entry["failed_classes"], ["drift"])
        text = verdicts_of(root)
        self.assertIn("case guard-broken: FAIL (drift)", text)
        self.assertIn("case guard-holds: PASS", text)
        self.assertNotIn("boot-clean", text)
        self.assertIn("outcome: FAIL", text)

    def test_verdict_fidelity_against_the_ledger(self):
        root = make_tree(cases=CASES)
        run_chain(root)
        run_prove(root)
        rows, problem = caseledger.read_ledger(root)
        self.assertEqual(problem, "")
        assert rows is not None
        latest = caseledger.latest_by_case(rows)
        text = verdicts_of(root)
        for case_id in ("guard-holds", "guard-broken"):
            row = latest[case_id]
            self.assertIn(f"case {case_id}: {row.verdict}", text)
            self.assertIn(
                f"judged by {row.judged_by} {row.judge_version}", text
            )
        self.assertEqual(latest["guard-broken"].classes, "drift")
        self.assertEqual(latest["guard-holds"].judged_by, "gameright-prove")
        self.assertEqual(latest["guard-holds"].judge_version, "9.9.9-test")
        # The artefact is sealed: the record's digest is the
        # file's own sha256.
        entry = entry_of(root, "prove")
        sealed = entry["artefacts"]["verdicts"]
        data = (root / sealed["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), sealed["sha256"])
        self.assertEqual(len(data), sealed["bytes"])

    def test_a_clean_change_reads_pass_and_coverage_zeros_stand(self):
        root = make_tree(cases=CASES_PASSING)
        run_chain(root)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["outcome"], "PASS")
        self.assertEqual(fields["cases_run"], 1)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["coverage"]["unproved"], 1)
        self.assertEqual(entry["coverage"]["uncovered"], 0)
        text = verdicts_of(root)
        self.assertIn("unproved cases 1", text)

    def test_a_change_selecting_nothing_reads_unproved(self):
        root = make_tree(cases=CASES_PASSING)
        docs_diff = (
            "diff --git a/README.md b/README.md\n"
            "--- a/README.md\n+++ b/README.md\n@@ -1 +1 @@\n-a\n+b\n"
        )
        run_chain(root, diff=docs_diff)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "INFO", out)
        self.assertEqual(fields["outcome"], "UNPROVED")
        self.assertEqual(fields["cases_run"], 0)
        self.assertIn("none selected", verdicts_of(root))


class BaselineTests(unittest.TestCase):
    def test_implement_off_is_a_baseline_capture(self):
        root = make_tree(declaration=IMPLEMENT_OFF, cases=CASES_PASSING)
        status, _l, _f, _r = execute_gather(
            root, root / "design" / "flow.yaml", task=TASK,
            run_id="run1", moment=NOW, packet_builder=fake_builder,
        )
        self.assertEqual(status, "PASS")
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["cases_run"], 2)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["inputs"]["diff"]["state"], "none")
        self.assertIn("baseline capture", verdicts_of(root))


class NoSetupTests(unittest.TestCase):
    def test_a_tree_with_no_prove_setup_reads_unproved(self):
        root = make_tree(cases=None)
        run_chain(root)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "INFO", out)
        self.assertEqual(fields["outcome"], "UNPROVED")
        entry = entry_of(root, "prove")
        self.assertEqual(entry["state"], "done")
        self.assertIn("declares no prove cases", verdicts_of(root))


class SkippedTests(unittest.TestCase):
    def test_a_disabled_prove_is_recorded_and_the_run_reads_unproved(self):
        root = make_tree(declaration=PROVE_OFF)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["state"], "skipped")
        self.assertIn("ends unproved", out)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["state"], "skipped")
        self.assertIn("no-prove control arm", entry["detail"])


class UmbrellaTests(unittest.TestCase):
    def git_tree(self) -> Path:
        root = make_tree(declaration=IMPLEMENT_OFF.replace(
            "impl: prove-cases", "impl: prove-umbrella"))
        write(root, "design/routes.yaml", "stray_ok: [src]\n")
        git(root, "init", "-q", ".")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "baseline")
        write(root, "src/combat/guard.gd", "extends Node  # changed\n")
        return root

    @unittest.skipUnless(
        "prove prove" in {c.id for c in load_registry().commands()},
        "the prove toolset is not installed — the umbrella names its "
        "judging install from the installed distributions, so a "
        "core-only install honestly refuses it (the failed-step half "
        "of this class still runs)",
    )
    def test_the_interim_binding_runs_the_umbrella(self):
        root = self.git_tree()
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["binding"], "prove-umbrella")
        self.assertEqual(fields["cases_run"], 1)
        entry = entry_of(root, "prove")
        self.assertEqual(entry["arm"], "prove-umbrella")
        self.assertIn("interim binding", verdicts_of(root))

    def test_the_interim_binding_fails_the_step_outside_git(self):
        root = make_tree(declaration=UMBRELLA)
        run_chain(root)
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["state"], "failed")
        self.assertEqual(entry_of(root, "prove")["state"], "failed")
        self.assertIn("not a git working tree", out)


LANDING_PASSING = f"""\
checks:
  boot-clean:
    run: {PY} tools/exit_ok.py
    fix: The boot check must pass before this change lands.
"""

LANDING_MISSED = f"""\
checks:
  boot-clean:
    run: {PY} tools/exit_ok.py
    fix: The boot check must pass before this change lands.
  patrol-standing:
    run: {PY} tools/exit_fail.py
    fix: Restore the patrol before this change lands.
"""

LANDING_MALFORMED = f"""\
checks:
  boot-clean:
    run: {PY} tools/exit_ok.py
"""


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


class ChangeSetTests(unittest.TestCase):
    def test_paths_and_statuses_come_out_of_the_patch(self):
        text = (
            "diff --git a/src/old.py b/src/new.py\n"
            "similarity index 90%\n"
            "rename from src/old.py\n"
            "rename to src/new.py\n"
            "diff --git a/src/dead.py b/src/dead.py\n"
            "deleted file mode 100644\n"
            "--- a/src/dead.py\n"
            "+++ /dev/null\n"
            "diff --git a/src/live.py b/src/live.py\n"
            "--- a/src/live.py\n"
            "+++ b/src/live.py\n"
        )
        changed, statuses = _diff_change_set(text)
        self.assertEqual(
            changed, ["src/old.py", "src/new.py", "src/dead.py", "src/live.py"]
        )
        self.assertEqual(statuses, {"R", "D"})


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
