"""The one-corrective-edit / implement re-entry loop
(issue #611): a flow run whose prove step stands done
with a FAIL verdict over a diff that stood gets ONE
corrective edit — the implement step's attempt 2 under
the same run — with the edit and the re-attempt
first-class in the run record, the loop bounded (a
second failure is terminal), and the discipline's
counting read from the records.

The rig is #552 S5's: fixture trees with a written
declaration and case universe, the upstream steps run
through their own runners, the case runner stamped by a
fake judging install. The failing case's verdict comes
from its script, so a "correction" here is a corrected
diff whose selection no longer reaches the failing
case — the loop's record shape is what is on trial.
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src")
)

from gameright.core.flowprove import execute_prove
from gameright.core.flowrun import count_corrections, execute_gather
from gameright.core.flowsteps import execute_step
from gameright.core.judge import Judge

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

# Attempt 1's diff: the combat change the failing case
# judges, plus a notes file no case selects.
DIFF_FAIL = (
    "diff --git a/src/combat/guard.gd b/src/combat/guard.gd\n"
    "--- a/src/combat/guard.gd\n"
    "+++ b/src/combat/guard.gd\n"
    "@@ -1 +1 @@\n"
    "-extends Node\n"
    "+extends Node  # patrol timer fixed\n"
    "diff --git a/src/notes.txt b/src/notes.txt\n"
    "--- a/src/notes.txt\n"
    "+++ b/src/notes.txt\n"
    "@@ -1 +1 @@\n"
    "-draft\n"
    "+draft v2\n"
)

# The corrected diff: the combat change is dropped, the
# boot change is added, the notes change is kept — its
# selection reaches only the passing boot case.
DIFF_FIXED = (
    "diff --git a/src/boot/main.gd b/src/boot/main.gd\n"
    "--- a/src/boot/main.gd\n"
    "+++ b/src/boot/main.gd\n"
    "@@ -1 +1 @@\n"
    "-extends Node\n"
    "+extends Node  # boot order corrected\n"
    "diff --git a/src/notes.txt b/src/notes.txt\n"
    "--- a/src/notes.txt\n"
    "+++ b/src/notes.txt\n"
    "@@ -1 +1 @@\n"
    "-draft\n"
    "+draft v2\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def make_tree(cases: str | None = CASES) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "design/flow.yaml", DECLARATION)
    write(root, "design/code-map.md", CODE_MAP)
    if cases is not None:
        write(root, "design/prove_cases.yaml", cases)
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    for rel, text in SCRIPTS.items():
        write(root, rel, text)
    return root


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


def deposit_nothing(assignment):
    return None


def run_chain(root: Path, run_id: str = "run1", diff: str = DIFF_FAIL) -> None:
    """Gather → understand → implement attempt 1, leaving
    the run's diff standing sealed."""
    declaration = root / "design" / "flow.yaml"
    status, _l, _f, _r = execute_gather(
        root, declaration, task=TASK, run_id=run_id, moment=NOW,
        packet_builder=fake_builder,
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, declaration, step_name="understand", task=TASK,
        run_id=run_id, moment=NOW, agent_executor=deposit(APPROACH),
    )
    assert status == "PASS", status
    status, _l, _f, _r = execute_step(
        root, declaration, step_name="implement", task=TASK,
        run_id=run_id, moment=NOW, agent_executor=deposit(diff),
    )
    assert status == "PASS", status


def run_prove(root: Path, run_id: str = "run1"):
    return execute_prove(
        root, root / "design" / "flow.yaml", task=TASK,
        run_id=run_id, moment=NOW, judge=FAKE_JUDGE,
    )


def run_implement(root: Path, run_id: str = "run1", executor=None):
    return execute_step(
        root, root / "design" / "flow.yaml", step_name="implement",
        task=TASK, run_id=run_id, moment=NOW, agent_executor=executor,
    )


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def entries_of(root: Path, step_name: str, run_id: str = "run1") -> list:
    return [
        item for item in record_of(root, run_id)["steps"]
        if item["step"] == step_name
    ]


def failed_run(root: Path) -> None:
    """A run standing at prove attempt 1 = FAIL."""
    run_chain(root)
    status, _l, fields, _r = run_prove(root)
    assert status == "FAIL" and fields["outcome"] == "FAIL", fields


class ReentryLoopTests(unittest.TestCase):
    def test_the_full_loop_fail_correct_rerun_pass(self):
        root = make_tree()
        failed_run(root)
        first_diff = (root / "flow-runs/run1/diff.patch").read_bytes()
        first_verdicts = (root / "flow-runs/run1/verdicts.md").read_bytes()
        first_entries = {
            item["step"]: json.dumps(item, sort_keys=True)
            for item in record_of(root)["steps"]
        }

        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["attempt"], 2)
        self.assertIn("corrective", out)

        record = record_of(root)
        implements = entries_of(root, "implement")
        self.assertEqual([i["attempt"] for i in implements], [1, 2])
        # Attempt 1's entry and artefacts stand unmutated.
        self.assertEqual(
            json.dumps(implements[0], sort_keys=True),
            first_entries["implement"],
        )
        self.assertEqual(
            (root / "flow-runs/run1/diff.patch").read_bytes(), first_diff
        )
        second = implements[1]
        self.assertEqual(second["state"], "done")
        self.assertEqual(
            second["artefacts"]["diff"]["path"],
            "flow-runs/run1/diff.2.patch",
        )
        self.assertEqual(
            (root / "flow-runs/run1/diff.2.patch").read_text(
                encoding="utf-8"
            ),
            DIFF_FIXED,
        )
        self.assertEqual(
            second["reentry"]["answers"]["path"],
            "flow-runs/run1/verdicts.md",
        )
        self.assertEqual(second["inputs"]["verdicts"]["state"], "stands")

        corrections = record["corrections"]
        self.assertEqual(len(corrections), 1)
        correction = corrections[0]
        self.assertEqual(correction["act"], "corrective-edit")
        self.assertEqual(correction["implement_attempt"], 2)
        self.assertEqual(correction["state"], "sealed")
        self.assertEqual(correction["answers"]["outcome"], "FAIL")
        self.assertEqual(correction["answers"]["failed_classes"], ["drift"])
        self.assertEqual(
            correction["answers"]["verdicts"]["path"],
            "flow-runs/run1/verdicts.md",
        )
        self.assertEqual(
            correction["edited"],
            {
                "added": ["src/boot/main.gd"],
                "dropped": ["src/combat/guard.gd"],
                "kept": ["src/notes.txt"],
            },
        )

        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "PASS", out)
        self.assertEqual(fields["outcome"], "PASS")
        self.assertEqual(fields["attempt"], 2)
        proves = entries_of(root, "prove")
        self.assertEqual([p["attempt"] for p in proves], [1, 2])
        self.assertEqual(
            json.dumps(proves[0], sort_keys=True), first_entries["prove"]
        )
        self.assertEqual(
            (root / "flow-runs/run1/verdicts.md").read_bytes(),
            first_verdicts,
        )
        rerun = proves[1]
        self.assertEqual(rerun["outcome"], "PASS")
        self.assertEqual(
            rerun["artefacts"]["verdicts"]["path"],
            "flow-runs/run1/verdicts.2.md",
        )
        self.assertEqual(
            rerun["reentry"]["answers"]["path"],
            "flow-runs/run1/verdicts.md",
        )
        text2 = (root / "flow-runs/run1/verdicts.2.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("attempt: 2", text2)
        self.assertIn("outcome: PASS", text2)

        counts, unreadable = count_corrections(root)
        self.assertEqual(unreadable, [])
        self.assertEqual(counts["runs"], 1)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["unsealed"], 0)
        self.assertEqual(counts["rerun_passed"], 1)
        self.assertEqual(counts["rerun_failed"], 0)
        self.assertEqual(counts["rerun_not_run"], 0)

    def test_a_second_failure_is_terminal(self):
        root = make_tree()
        failed_run(root)
        status, _l, _f, _r = run_implement(
            root, executor=deposit(DIFF_FAIL)
        )
        self.assertEqual(status, "PASS")
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["outcome"], "FAIL")
        self.assertEqual(fields["attempt"], 2)
        self.assertIn("corrective edit is spent", out)

        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("one corrective edit", out)
        self.assertEqual(len(entries_of(root, "implement")), 2)

        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("terminal", out)
        self.assertEqual(len(entries_of(root, "prove")), 2)

        counts, _u = count_corrections(root)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["rerun_failed"], 1)

    def test_no_reentry_after_a_pass(self):
        root = make_tree(cases=CASES_PASSING)
        run_chain(root, diff=DIFF_FAIL)
        status, _l, fields, _r = run_prove(root)
        self.assertEqual(fields["outcome"], "PASS")
        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("stands PASS", out)
        self.assertNotIn("corrections", record_of(root))

    def test_no_reentry_after_unproved(self):
        root = make_tree(cases=None)
        run_chain(root)
        status, _l, fields, _r = run_prove(root)
        self.assertEqual(fields["outcome"], "UNPROVED")
        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("UNPROVED", out)
        self.assertNotIn("corrections", record_of(root))

    def test_implement_refuses_before_prove_has_run(self):
        root = make_tree()
        run_chain(root)
        status, lines, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("has not run", out)
        self.assertIn("run prove first", out)
        self.assertNotIn("corrections", record_of(root))

    def test_the_open_reentry_awaits_and_continues(self):
        root = make_tree()
        failed_run(root)
        status, lines, fields, _r = run_implement(root)
        out = "\n".join(lines)
        self.assertEqual(status, "INFO", out)
        self.assertEqual(fields["state"], "awaiting")
        self.assertIn("CORRECTIVE RE-ENTRY (attempt 2)", out)
        record = record_of(root)
        self.assertEqual(len(record["corrections"]), 1)
        self.assertEqual(record["corrections"][0]["state"], "open")
        implements = entries_of(root, "implement")
        self.assertEqual([i["attempt"] for i in implements], [1, 2])
        self.assertEqual(implements[1]["state"], "awaiting")

        # Prove refuses while the re-entered implement
        # stands awaiting: the rerun has no change to judge.
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "input-not-standing")
        self.assertIn("still awaiting", out)

        # A repeat call re-displays the assignment; the
        # correction does not open twice.
        status, lines, fields, _r = run_implement(root)
        self.assertEqual(status, "INFO")
        self.assertEqual(fields["state"], "awaiting")
        self.assertEqual(len(record_of(root)["corrections"]), 1)

        status, _l, fields, _r = run_implement(
            root, executor=deposit(DIFF_FIXED)
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["attempt"], 2)
        self.assertEqual(
            record_of(root)["corrections"][0]["state"], "sealed"
        )

    def test_an_empty_reentry_unseals_the_correction(self):
        root = make_tree()
        failed_run(root)
        status, lines, _f, _r = run_implement(
            root, executor=deposit_nothing
        )
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        implements = entries_of(root, "implement")
        self.assertEqual([i["attempt"] for i in implements], [1, 2])
        self.assertEqual(implements[1]["state"], "failed")
        correction = record_of(root)["corrections"][0]
        self.assertEqual(correction["state"], "unsealed")
        self.assertIn("detail", correction)

        # Prove refuses: the loop is over.
        status, lines, fields, _r = run_prove(root)
        out = "\n".join(lines)
        self.assertEqual(status, "FAIL", out)
        self.assertEqual(fields["error"], "already-recorded")
        self.assertIn("the loop is over", out)

        counts, _u = count_corrections(root)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["unsealed"], 1)
        self.assertEqual(counts["rerun_not_run"], 1)


class CorrectionCountingTests(unittest.TestCase):
    def test_counting_reads_the_records(self):
        root = make_tree()
        failed_run(root)
        run_implement(root, executor=deposit(DIFF_FIXED))
        run_prove(root)
        # A second, plain run in the same tree: no prove,
        # no correction.
        run_chain(root, run_id="run2")
        # A damaged record is named, never silently skipped.
        broken = root / "flow-runs" / "run3"
        broken.mkdir(parents=True)
        (broken / "record.json").write_text("{not json", encoding="utf-8")

        counts, unreadable = count_corrections(root)
        self.assertEqual(unreadable, ["run3"])
        self.assertEqual(counts["runs"], 2)
        self.assertEqual(counts["corrections"], 1)
        self.assertEqual(counts["unsealed"], 0)
        self.assertEqual(counts["rerun_passed"], 1)
        self.assertEqual(counts["rerun_failed"], 0)
        self.assertEqual(counts["rerun_not_run"], 0)


if __name__ == "__main__":
    unittest.main()
