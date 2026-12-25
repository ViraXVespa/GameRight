from proveselectionkit import *  # noqa: F401,F403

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
        # of every stated form: always is a selection
        # stated form, not the operator's say-so.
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
