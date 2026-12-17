"""Prove case runner tests (issue #545, slice S2): routing
selection, --case single-run and the umbrella integration.
The slice's shared fixture helpers live here; the ledger
and execution suites (test_caseledger, test_caseexec)
import them."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.judge import Judge
from gameright.prove import caserunner
from gameright.prove.prove import (
    case_fingerprint,
    changed_statuses,
    execute_cases,
    plan_cases,
    prove_cases,
    prove_coverage,
    prove_diff,
    read_ledger,
    run_one_case,
)


FAKE_JUDGE = Judge("gameright-prove", "9.9.9-test", "installed", Path("/fake"))
PY = sys.executable

CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
"""

SCRIPTS = {
    "tools/pass_result.py": "print('RESULT PASS')\n",
    "tools/fail_result.py": "import sys\nprint('RESULT FAIL the thing broke')\nsys.exit(1)\n",
    "tools/skip_result.py": "print('RESULT SKIP not today')\n",
    "tools/no_verdict.py": "print('just noise')\n",
    "tools/disagree.py": "import sys\nprint('RESULT PASS')\nsys.exit(1)\n",
    "tools/exit_ok.py": "print('booting clean')\n",
    "tools/exit_bad.py": "import sys\nsys.exit(3)\n",
    "tools/sleeper.py": "import time\ntime.sleep(5)\n",
}


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_tree(declaration: str) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "design/code-map.md", CODE_MAP)
    write(root, "design/prove_cases.yaml", declaration)
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    for rel, text in SCRIPTS.items():
        write(root, rel, text)
    return root


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *argv],
        check=True, capture_output=True, text=True,
    )


def git_tree(declaration: str) -> Path:
    root = make_tree(declaration)
    git(root, "init", "-q", ".")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "baseline")
    return root


def parse(root: Path):
    cases, problem = prove_cases(root)
    assert problem == "", problem
    assert cases is not None
    return {case.id: case for case in cases}


def run(root: Path, cases, **kwargs):
    kwargs.setdefault("judge", FAKE_JUDGE)
    return execute_cases(root, cases, [], **kwargs)


class SelectionTests(unittest.TestCase):
    DECL = """cases:
  zeta:
    covers: [combat]
    when: ["src/combat/*"]
    run: catalogs
    judge: exit
    exclusive: true
  alpha:
    covers: [combat]
    when: ["src/combat/*"]
    run: catalogs
    judge: exit
  beta:
    covers: [boot]
    when: ["src/boot/*"]
    run: catalogs
    judge: exit
  stale-refs:
    covers: [combat]
    when_status: [D]
    run: catalogs
    judge: exit
  later:
    covers: [boot]
    when: ["src/boot/*"]
    run: catalogs
    judge: exit
    skip: "the boot fixture is not built yet"
"""

    def test_route_fires_on_matching_paths_only(self):
        cases = list(parse(make_tree(self.DECL)).values())
        to_run, to_record = plan_cases(cases, ["src/combat/guard.gd"], set())
        self.assertEqual([c.id for c in to_run], ["alpha", "zeta"])
        self.assertEqual(to_record, [])

    def test_exclusive_cases_run_last_in_declaration_order(self):
        cases = list(parse(make_tree(self.DECL)).values())
        to_run, _ = plan_cases(cases, ["src/combat/guard.gd"], set())
        self.assertEqual(to_run[-1].id, "zeta")
        self.assertTrue(to_run[-1].exclusive)

    def test_status_trigger_fires_without_a_path_match(self):
        cases = list(parse(make_tree(self.DECL)).values())
        to_run, _ = plan_cases(cases, ["unrelated.txt"], {"D"})
        self.assertEqual([c.id for c in to_run], ["stale-refs"])
        to_run, _ = plan_cases(cases, ["unrelated.txt"], set())
        self.assertEqual(to_run, [])

    def test_skipped_case_with_a_firing_route_is_recorded_not_run(self):
        cases = list(parse(make_tree(self.DECL)).values())
        to_run, to_record = plan_cases(cases, ["src/boot/main.gd"], set())
        self.assertEqual([c.id for c in to_run], ["beta"])
        self.assertEqual([c.id for c in to_record], ["later"])


class ChangedStatusTests(unittest.TestCase):
    def test_deletion_and_rename_carry_their_letters(self):
        root = git_tree(SelectionTests.DECL)
        (root / "src/boot/main.gd").unlink()
        self.assertIn("D", changed_statuses(root, None))
        git(root, "checkout", "--", "src/boot/main.gd")
        git(root, "mv", "src/boot/main.gd", "src/boot/start.gd")
        self.assertIn("R", changed_statuses(root, None))


class RunOneCaseTests(unittest.TestCase):
    DECL = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""

    def test_named_case_runs_alone(self):
        root = make_tree(self.DECL)
        found = run_one_case(root, "boot", judge=FAKE_JUDGE)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "PASS")
        rows, _ = read_ledger(root)
        assert rows is not None and len(rows) == 1
        self.assertEqual(rows[0].case, "boot")

    def test_unknown_case_fails_naming_the_declared(self):
        found = run_one_case(make_tree(self.DECL), "nope", judge=FAKE_JUDGE)
        self.assertEqual(found.status, "FAIL")
        body = "\n".join(found.lines)
        self.assertIn("no case named 'nope'", body)
        self.assertIn("guard", body)

    def test_no_declaration_fails_in_words(self):
        root = Path(tempfile.mkdtemp())
        found = run_one_case(root, "guard", judge=FAKE_JUDGE)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("declares no prove cases", "\n".join(found.lines))

    def test_skipped_named_case_records_and_reports_info(self):
        root = make_tree(
            "cases:\n  later:\n    covers: [boot]\n"
            '    when: ["*"]\n    run: catalogs\n    judge: exit\n'
            '    skip: "not built yet"\n'
        )
        found = run_one_case(root, "later", judge=FAKE_JUDGE)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["verdict"], "SKIPPED")
        rows, _ = read_ledger(root)
        assert rows is not None and rows[0].verdict == "SKIPPED"


class UmbrellaTests(unittest.TestCase):
    DECL = f"""cases:
  guard:
    covers: [combat]
    when: ["src/combat/*"]
    run: '{PY} tools/pass_result.py'
    judge: result
  boot:
    covers: [boot]
    when: ["src/boot/*"]
    run: '{PY} tools/exit_ok.py'
    judge: exit
  stale-refs:
    covers: [combat]
    when_status: [D]
    run: '{PY} tools/exit_ok.py'
    judge: exit
"""

    def test_change_set_selects_by_route(self):
        root = git_tree(self.DECL)
        write(root, "notes.txt", "a change no case routes on\n")
        found = prove_diff(root)
        self.assertEqual(found.fields.get("cases_run", 0), 0)
        write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
        found = prove_diff(root)
        # guard by its route; stale-refs beside it by the
        # reached set (issue #747): it covers combat, and
        # the change set carries a path inside that area —
        # before the reached set, its status route alone
        # could select it.
        self.assertEqual(found.fields["cases_run"], 2)
        self.assertEqual(found.fields["cases_failed"], 0)
        body = "\n".join(found.lines)
        self.assertIn("case guard: PASS", body)
        self.assertIn("case stale-refs: PASS", body)
        self.assertIn("reached through their areas (combat)", body)
        rows, _ = read_ledger(root)
        assert rows is not None
        self.assertEqual([row.case for row in rows], ["guard", "stale-refs"])

    def test_deletion_routes_the_status_case(self):
        root = git_tree(self.DECL)
        (root / "src/boot/main.gd").unlink()
        found = prove_diff(root)
        self.assertIn("case stale-refs: PASS", "\n".join(found.lines))

    def test_failing_case_fails_the_umbrella(self):
        # The change itself introduces the failure: the
        # committed script passes, the working tree's edit
        # breaks it. (A red that already stands at the base
        # is carried instead — the discipline's other half,
        # pinned in test_prove_selection.)
        root = git_tree(self.DECL)
        write(root, "src/combat/guard.gd", "extends Node\n# touched\n")
        write(
            root, "tools/pass_result.py",
            "import sys\nprint('RESULT FAIL the thing broke')\nsys.exit(1)\n",
        )
        found = prove_diff(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["cases_failed"], 1)
        self.assertIn("case guard: FAIL", "\n".join(found.lines))

    def test_no_declaration_keeps_the_standing_shape(self):
        root = Path(tempfile.mkdtemp())
        write(root, "design/code-map.md", CODE_MAP)
        write(root, "src/combat/guard.gd", "extends Node\n")
        git(root, "init", "-q", ".")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "baseline")
        write(root, "notes.txt", "change\n")
        found = prove_diff(root)
        self.assertNotIn("cases:", "\n".join(found.lines))
        self.assertNotIn("cases", found.fields)

    def test_case_flag_runs_the_named_case_on_a_clean_tree(self):
        root = git_tree(self.DECL)
        found = prove_diff(root, case_id="boot")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "PASS")
        rows, _ = read_ledger(root)
        assert rows is not None and [row.case for row in rows] == ["boot"]


if __name__ == "__main__":
    unittest.main()
