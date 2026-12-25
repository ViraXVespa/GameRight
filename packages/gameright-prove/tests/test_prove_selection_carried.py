from proveselectionkit import *  # noqa: F401,F403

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
