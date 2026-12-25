import tempfile
import unittest
from pathlib import Path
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
from test_caserunner_SelectionTests import CODE_MAP, PY, git, git_tree, write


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
