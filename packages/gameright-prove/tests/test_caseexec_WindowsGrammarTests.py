import unittest
from unittest import mock
from gameright.core import platformfact
from gameright.prove.prove import execute_cases, prove_cases, read_ledger
from test_caserunner import FAKE_JUDGE, PY, make_tree, parse, run, write


class QuotedCommandTests(unittest.TestCase):
    """Issue #925: a case whose run carries a quoted
    argument, declared the YAML-canonical way — a
    double-quoted scalar with escaped quotes — executes
    as written, and a command whose quoting does not
    close is refused at declaration, by name."""

    def test_escaped_double_quoted_run_executes_as_written(self):
        # The declaration text as it stands in the file:
        # run: "PY -c \"print('12 cases')\"" — the reader
        # decodes the escapes, the executor's shell split
        # then keeps the code one argument.
        # The declaration is double-quoted, so the reader
        # decodes its escapes: the interpreter path stands
        # in it with its backslashes doubled, or the
        # decoding eats them — on a Windows host the path
        # is backslashes all the way down.
        written_py = PY.replace("\\", "\\\\")
        decl = (
            "cases:\n  inline:\n    covers: [boot]\n"
            f'    run: "{written_py} -c \\"print(\'12 cases\')\\""\n'
            "    judge: expect\n"
            '    expect_present: ["12 cases"]\n'
        )
        root = make_tree(decl)
        case = parse(root)["inline"]
        self.assertEqual(case.run, f"{PY} -c \"print('12 cases')\"")
        outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")

    def test_single_quoted_run_executes_as_written(self):
        decl = (
            "cases:\n  inline:\n    covers: [boot]\n"
            f"    run: '{PY} -c \"print(12)\"'\n"
            "    judge: expect\n"
            '    expect_present: ["12"]\n'
        )
        root = make_tree(decl)
        outcomes, problem = run(root, [parse(root)["inline"]])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")

    def test_unbalanced_quote_refused_at_declaration(self):
        root = make_tree(
            "cases:\n  bad:\n    covers: [boot]\n"
            '    run: python3 -c "print(1)\n'
            "    judge: exit\n"
        )
        cases, problem = prove_cases(root)
        self.assertIsNone(cases)
        self.assertIn("'bad'", problem)
        self.assertIn("quoting does not close", problem)


class WindowsGrammarTests(unittest.TestCase):
    """Issue #946: the case runner's split follows the
    platform's grammar (platformfact.split_command). Under
    the Windows grammar a backslash is a path character:
    a declared Windows path reaches its command intact,
    where the POSIX split eats the backslashes; the
    declaration refusal names the grammar it judged by."""

    def windows(self):
        return mock.patch.object(
            platformfact, "detect_platform", lambda: "windows")

    def test_a_backslash_argument_arrives_intact(self):
        # The interpreter path stands in the double-quoted
        # declaration with its backslashes doubled, as in
        # the quoted-command witness above: the reader's
        # decoding would otherwise eat them.
        written_py = PY.replace("\\", "\\\\")
        decl = (
            "cases:\n  inline:\n    covers: [boot]\n"
            f'    run: "{written_py} -c \\"import sys; print(sys.argv[1])\\" '
            '\\"C:\\\\games\\\\wdb\\\\check.py\\""\n'
            "    judge: expect\n"
            '    expect_present: ["C:\\games\\wdb\\check.py"]\n'
        )
        root = make_tree(decl)
        with self.windows():
            case = parse(root)["inline"]
            outcomes, problem = run(root, [case])
        self.assertEqual(problem, "")
        self.assertEqual(outcomes[0].verdict, "PASS")

    def test_a_bare_windows_path_is_a_command_form(self):
        decl = (
            "cases:\n  tool:\n    covers: [boot]\n"
            '    run: "C:\\\\tools\\\\check"\n'
            "    judge: exit\n"
        )
        root = make_tree(decl)
        with self.windows():
            case = parse(root)["tool"]
        self.assertEqual(case.run, "C:\\tools\\check")
        self.assertEqual(case.run_kind, "command")

    def test_the_refusal_names_the_windows_grammar(self):
        root = make_tree(
            "cases:\n  bad:\n    covers: [boot]\n"
            '    run: python3 -c "print(1)\n'
            "    judge: exit\n"
        )
        with self.windows():
            cases, problem = prove_cases(root)
        self.assertIsNone(cases)
        self.assertIn("quoting does not close", problem)
        self.assertIn("Windows quoting", problem)

    def test_the_refusal_names_the_posix_grammar_off_windows(self):
        root = make_tree(
            "cases:\n  bad:\n    covers: [boot]\n"
            '    run: python3 -c "print(1)\n'
            "    judge: exit\n"
        )
        with mock.patch.object(
                platformfact, "detect_platform", lambda: "linux"):
            cases, problem = prove_cases(root)
        self.assertIsNone(cases)
        self.assertIn("POSIX quoting", problem)
