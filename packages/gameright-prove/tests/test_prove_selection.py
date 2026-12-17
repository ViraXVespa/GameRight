"""Prove selection discipline tests (issue #747): the
always-run set denominated per tree, the reached set
derived from the code map, one identical rerun of a
failure with a pass recorded as flaky on the row, and
reds that stand at the base carried rather than taxed.

The discipline is Atlas ADE's test-stage shape rebuilt
over this tree's own derivations; the fixtures are the
case family's (test_caserunner), reused.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.prove import (
    code_map_coverage,
    execute_cases,
    plan_cases,
    prove_diff,
    prove_ruleset,
    read_ledger,
    reached_areas,
    reached_cases,
)
from test_caserunner import (
    FAKE_JUDGE,
    PY,
    git,
    git_tree,
    make_tree,
    parse,
    run,
    write,
)


class CoverageReadTests(unittest.TestCase):
    MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/main.gd`, `helper.gd` |
| loose — the unanchored | `notes.txt`, `src/loose/` |
| mixed — both forms | `pkg/mod.py` + `pkg/other.py` |
"""

    def _root(self, text: str | None) -> Path:
        root = Path(tempfile.mkdtemp())
        if text is not None:
            write(root, "design/code-map.md", text)
        return root

    def test_absent_map_reads_none_and_not_present(self):
        coverage, present = code_map_coverage(self._root(None))
        self.assertIsNone(coverage)
        self.assertFalse(present)

    def test_map_without_a_table_reads_none_but_present(self):
        coverage, present = code_map_coverage(self._root("# Just prose\n"))
        self.assertIsNone(coverage)
        self.assertTrue(present)

    def test_folder_file_and_inherited_ticks_claim_their_paths(self):
        coverage, present = code_map_coverage(self._root(self.MAP))
        assert coverage is not None and present
        self.assertEqual(list(coverage), ["combat", "boot", "loose", "mixed"])
        # combat: a folder tick claims everything under it, no files.
        files, folders = coverage["combat"]
        self.assertEqual(files, frozenset())
        self.assertEqual(folders, ("src/combat/",))
        # boot: the full tick, and the bare tick inheriting its folder.
        files, folders = coverage["boot"]
        self.assertEqual(
            files, frozenset({"src/boot/main.gd", "src/boot/helper.gd"})
        )
        self.assertEqual(folders, ())
        # mixed: two full ticks in one cell, joined with prose.
        files, _folders = coverage["mixed"]
        self.assertEqual(files, frozenset({"pkg/mod.py", "pkg/other.py"}))

    def test_a_tick_with_no_checkable_suffix_claims_no_file(self):
        coverage, _present = code_map_coverage(self._root(self.MAP))
        assert coverage is not None
        files, folders = coverage["loose"]
        # notes.txt carries no suffix the map's coverage
        # claims files by; the folder tick still stands.
        self.assertEqual(files, frozenset())
        self.assertEqual(folders, ("src/loose/",))

    def test_reached_areas_by_listed_path_and_by_folder(self):
        coverage, _present = code_map_coverage(self._root(self.MAP))
        assert coverage is not None
        self.assertEqual(
            reached_areas(coverage, ["src/boot/helper.gd"]), ["boot"]
        )
        self.assertEqual(
            reached_areas(coverage, ["src/combat/deep/x.gd"]), ["combat"]
        )
        self.assertEqual(reached_areas(coverage, ["elsewhere/y.py"]), [])
        # A path that exists nowhere still names its area:
        # coverage is by path, so a deletion reaches its
        # area exactly as an edit does.
        self.assertEqual(
            reached_areas(coverage, ["src/loose/gone.py"]), ["loose"]
        )


REACH_DECL = """cases:
  guard:
    covers: [combat]
    when: ["elsewhere/*"]
    run: catalogs
    judge: exit
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: catalogs
    judge: exit
  later:
    covers: [boot]
    when: ["elsewhere/*"]
    run: catalogs
    judge: exit
    skip: "the boot fixture is not built yet"
"""


class ReachedSelectionTests(unittest.TestCase):
    def test_a_case_covering_a_touched_area_is_reached(self):
        root = make_tree(REACH_DECL)
        cases = list(parse(root).values())
        coverage, _present = code_map_coverage(root)
        assert coverage is not None
        reached, areas = reached_cases(cases, coverage, ["src/combat/guard.gd"])
        self.assertEqual([case.id for case in reached], ["guard"])
        self.assertEqual(areas, ["combat"])

    def test_plan_selects_the_reached_beside_the_routed(self):
        root = make_tree(REACH_DECL)
        cases = list(parse(root).values())
        coverage, _present = code_map_coverage(root)
        assert coverage is not None
        reached, _areas = reached_cases(cases, coverage, ["src/combat/guard.gd"])
        to_run, to_record = plan_cases(
            cases, ["src/combat/guard.gd"], set(),
            reached={case.id for case in reached},
        )
        # guard's own route (elsewhere/*) does not fire;
        # the map reaches it. Nothing else is selected.
        self.assertEqual([case.id for case in to_run], ["guard"])
        self.assertEqual(to_record, [])

    def test_a_reached_skipped_case_is_recorded_not_run(self):
        root = make_tree(REACH_DECL)
        cases = list(parse(root).values())
        coverage, _present = code_map_coverage(root)
        assert coverage is not None
        reached, _areas = reached_cases(cases, coverage, ["src/boot/main.gd"])
        to_run, to_record = plan_cases(
            cases, ["src/boot/main.gd"], set(),
            reached={case.id for case in reached},
        )
        self.assertEqual([case.id for case in to_run], ["boot"])
        self.assertEqual([case.id for case in to_record], ["later"])

    def test_the_always_class_fires_on_an_empty_change_set(self):
        root = make_tree(
            "cases:\n  standing:\n    covers: [combat]\n"
            '    when: ["*"]\n    run: catalogs\n    judge: exit\n'
        )
        cases = list(parse(root).values())
        to_run, to_record = plan_cases(cases, [], set())
        self.assertEqual([case.id for case in to_run], ["standing"])
        self.assertEqual(to_record, [])


class RulesetAlwaysTests(unittest.TestCase):
    def _rules(self, root: Path, text: str) -> None:
        write(root, "design/prove_rules.yaml", text)

    def test_always_parses_and_defaults_false(self):
        root = Path(tempfile.mkdtemp())
        self._rules(root, "checks:\n  file-cap:\n    always: true\n")
        rules, problem = prove_ruleset(root)
        self.assertEqual(problem, "")
        assert rules is not None
        self.assertTrue(rules["file-cap"]["always"])
        self.assertFalse(rules["catalogs"]["always"])

    def test_always_refuses_a_non_boolean_in_words(self):
        root = Path(tempfile.mkdtemp())
        self._rules(root, "checks:\n  file-cap:\n    always: sometimes\n")
        rules, problem = prove_ruleset(root)
        self.assertIsNone(rules)
        self.assertIn("sets always to 'sometimes'", problem)
        self.assertIn("write true or false", problem)


ALWAYS_RULES = """checks:
  file-cap:
    always: true
  gd-load:
    always: true
"""


def rules_tree(rules_text: str | None) -> Path:
    root = Path(tempfile.mkdtemp())
    # Under a default code root, so file-cap has a file
    # to judge and answers PASS rather than INFO.
    write(root, "scripts/a.py", "x = 1\n")
    if rules_text is not None:
        write(root, "design/prove_rules.yaml", rules_text)
    git(root, "init", "-q", ".")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "baseline")
    return root


class AlwaysRunCheckTests(unittest.TestCase):
    def test_an_always_check_runs_on_a_change_set_that_triggers_nothing(self):
        root = rules_tree(ALWAYS_RULES)
        write(root, "notes.txt", "a change no trigger claims\n")
        found = prove_diff(root)
        body = "\n".join(found.lines)
        self.assertIn("check file-cap: PASS", body)
        self.assertIn("always-run: file-cap", body)

    def test_an_always_check_runs_on_the_empty_change_set(self):
        root = rules_tree(ALWAYS_RULES)
        found = prove_diff(root)
        self.assertEqual(found.fields["checks"], 1)
        self.assertIn("check file-cap: PASS", "\n".join(found.lines))

    def test_always_does_not_switch_on_the_runtime_gate(self):
        # gd-load keeps the umbrella's --gates switch on top
        # of every denomination: always is a selection
        # denomination, not the operator's say-so.
        root = rules_tree(ALWAYS_RULES)
        found = prove_diff(root)
        self.assertNotIn("check gd-load", "\n".join(found.lines))

    def test_without_always_the_same_change_set_selects_no_cap(self):
        root = rules_tree("checks:\n  file-cap:\n")
        write(root, "notes.txt", "a change no trigger claims\n")
        found = prove_diff(root)
        self.assertNotIn("check file-cap", "\n".join(found.lines))
        self.assertNotIn("always-run:", "\n".join(found.lines))


FLAKY_SCRIPT = (
    "import pathlib, sys\n"
    "p = pathlib.Path('tools/counter.txt')\n"
    "n = int(p.read_text()) if p.exists() else 0\n"
    "p.write_text(str(n + 1))\n"
    "if n == 0:\n"
    "    print('RESULT FAIL the first attempt')\n"
    "    sys.exit(1)\n"
    "print('RESULT PASS')\n"
)

COUNTED_FAIL_SCRIPT = (
    "import pathlib, sys\n"
    "p = pathlib.Path('tools/counter.txt')\n"
    "n = int(p.read_text()) if p.exists() else 0\n"
    "p.write_text(str(n + 1))\n"
    "print('RESULT FAIL always')\n"
    "sys.exit(1)\n"
)


FLAKY_DECL = (
    "cases:\n  flaky-guard:\n    covers: [combat]\n"
    '    when: ["src/combat/*"]\n'
    f'    run: \'{PY} tools/flaky.py\'\n    judge: result\n'
)


class RerunDisciplineTests(unittest.TestCase):
    def test_a_pass_on_the_identical_rerun_is_recorded_flaky(self):
        root = make_tree(FLAKY_DECL)
        write(root, "tools/flaky.py", FLAKY_SCRIPT)
        case = parse(root)["flaky-guard"]
        outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(len(outcomes), 1)
        outcome = outcomes[0]
        self.assertEqual(outcome.verdict, "PASS")
        self.assertEqual(outcome.mark, "flaky")
        # Exactly one rerun: the counter stands at two.
        self.assertEqual((root / "tools/counter.txt").read_text(), "2")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 1
        self.assertEqual(rows[0].verdict, "PASS")
        self.assertEqual(rows[0].mark, "flaky")

    def test_a_standing_failure_is_rerun_once_and_no_more(self):
        root = make_tree(FLAKY_DECL)
        write(root, "tools/flaky.py", COUNTED_FAIL_SCRIPT)
        case = parse(root)["flaky-guard"]
        outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        outcome = outcomes[0]
        self.assertEqual(outcome.verdict, "FAIL")
        self.assertEqual(outcome.mark, "")
        self.assertEqual((root / "tools/counter.txt").read_text(), "2")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 1
        self.assertEqual(rows[0].mark, "")

    def test_an_unrunnable_case_stands_unmarked(self):
        # The discipline reruns failures; a run that cannot
        # start is UNRUNNABLE, its own verdict class, and
        # stands exactly as it did before the discipline.
        root = make_tree(
            "cases:\n  missing:\n    covers: [combat]\n"
            '    when: ["src/combat/*"]\n'
            '    run: "no-such-program-747 --check"\n    judge: exit\n'
        )
        case = parse(root)["missing"]
        outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "UNRUNNABLE")
        self.assertEqual(outcomes[0].mark, "")


CARRY_DECL = (
    "cases:\n  guard:\n    covers: [combat]\n"
    '    when: ["src/combat/*"]\n'
    f'    run: \'{PY} tools/guard.py\'\n    judge: result\n'
)

PASS_SCRIPT = "print('RESULT PASS')\n"
FAIL_SCRIPT = "import sys\nprint('RESULT FAIL the thing broke')\nsys.exit(1)\n"


def carry_tree(base_script: str, head_script: str) -> Path:
    """Baseline commits the case with base_script standing;
    a second commit touches the routed file and leaves
    head_script standing as the script's content."""
    root = make_tree(CARRY_DECL)
    write(root, "tools/guard.py", base_script)
    git(root, "init", "-q", ".")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "baseline")
    write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
    write(root, "tools/guard.py", head_script)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "the change")
    return root


class CarriedRedTests(unittest.TestCase):
    def test_a_red_standing_at_the_base_is_carried_not_taxed(self):
        root = carry_tree(FAIL_SCRIPT, FAIL_SCRIPT)
        found = prove_diff(root, range_spec="HEAD~1...HEAD")
        self.assertEqual(found.fields["cases_carried"], 1)
        # Not taxed: the case contributes nothing to the
        # run's failure tally. (The fixture's script-cap
        # STRAY finding is the tree's own standing state,
        # outside what this pin judges.)
        self.assertEqual(found.fields["cases_failed"], 0)
        body = "\n".join(found.lines)
        self.assertIn("case guard: FAIL", body)
        self.assertIn("red on main — carried, not taxed", body)
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 1
        # The row stands FAIL — the case is red — marked
        # with where the red lives.
        self.assertEqual(rows[0].verdict, "FAIL")
        self.assertEqual(rows[0].mark, "red-on-main")

    def test_a_red_the_change_introduces_is_taxed(self):
        root = carry_tree(PASS_SCRIPT, FAIL_SCRIPT)
        found = prove_diff(root, range_spec="HEAD~1...HEAD")
        self.assertEqual(found.fields.get("cases_carried", 0), 0)
        self.assertEqual(found.fields["cases_failed"], 1)
        self.assertEqual(found.status, "FAIL")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 1
        self.assertEqual(rows[0].mark, "")

    def test_no_base_tree_means_no_probe_and_no_carry(self):
        root = make_tree(CARRY_DECL)
        write(root, "tools/guard.py", FAIL_SCRIPT)
        case = parse(root)["guard"]
        outcomes, problem = execute_cases(
            root, [case], [], judge=FAKE_JUDGE
        )
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "FAIL")
        self.assertEqual(outcomes[0].mark, "")


class LedgerMarkTests(unittest.TestCase):
    def _row(self, **extra) -> str:
        row = {
            "case": "guard", "verdict": "PASS", "fingerprint": "abc",
            "judge": "exit", "judged_by": "gameright-prove",
            "judge_version": "0.3.2", "judge_via": "installed",
            "at": "2026-12-15T00:00:00Z", "detail": "exit 0",
        }
        row.update(extra)
        return json.dumps(row) + "\n"

    def test_a_marked_row_reads_back(self):
        root = Path(tempfile.mkdtemp())
        write(root, "design/prove-ledger.jsonl", self._row(mark="flaky"))
        rows, problem = read_ledger(root)
        self.assertEqual(problem, "")
        assert rows is not None
        self.assertEqual(rows[0].mark, "flaky")

    def test_a_mark_the_reader_cannot_use_refuses_the_ledger(self):
        root = Path(tempfile.mkdtemp())
        write(root, "design/prove-ledger.jsonl", self._row(mark="bogus"))
        rows, problem = read_ledger(root)
        self.assertIsNone(rows)
        self.assertIn("mark", problem)


if __name__ == "__main__":
    unittest.main()
