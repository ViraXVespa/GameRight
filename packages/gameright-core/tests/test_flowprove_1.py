from flowprovekit import *  # noqa: F401,F403
import hashlib
import unittest
from pathlib import Path
from gameright.core.flowprove import _diff_change_set, execute_prove
from gameright.core.flowrun import execute_gather
from gameright.core.registry import Context, Registry, load_registry
from gameright.prove import caseledger
from flowprovekit import CASES, CASES_PASSING, IMPLEMENT_OFF, NOW, PROVE_OFF, TASK, UMBRELLA, entry_of, fake_builder, git, make_tree, run_chain, run_prove, verdicts_of, write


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
