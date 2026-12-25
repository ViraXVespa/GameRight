from caseskit import *  # noqa: F401,F403
import unittest
from gameright.prove.cases import _case_entry
from gameright.prove.prove import cases_listing, prove_cases, prove_coverage
from caseskit import make_tree


class DeclarationTests(unittest.TestCase):
    def test_valid_declaration_parses(self):
        cases, problem = prove_cases(make_tree())
        self.assertEqual(problem, "")
        self.assertIsNotNone(cases)
        assert cases is not None
        self.assertEqual(
            [case.id for case in cases],
            ["guard-action-lands", "boot-clean", "stale-refs"],
        )
        guard, boot, stale = cases
        self.assertEqual(guard.covers, ("combat",))
        self.assertEqual(guard.run_kind, "command")
        self.assertEqual(guard.judge, "result")
        self.assertEqual(boot.expect_absent, ("SCRIPT ERROR",))
        self.assertEqual(stale.run, "catalogs")
        self.assertEqual(stale.run_kind, "check")
        self.assertEqual(stale.when_status, ("D", "R"))
        self.assertEqual(stale.classes, ("stale",))
        self.assertEqual(stale.state, "live")

    def test_declaration_round_trips_through_the_listing(self):
        found = cases_listing(make_tree())
        self.assertEqual(found.status, "PASS")
        body = "\n".join(found.lines)
        for text in (
            "guard-action-lands",
            "covers [combat]",
            "when src/combat/*",
            "judge result",
            "command python3 tools/check_guard.py",
            "on status D, R",
            "check catalogs",
            "the guard action's wiring is registered and loads",
        ):
            self.assertIn(text, body)

    def test_no_file_is_none_not_a_problem(self):
        cases, problem = prove_cases(make_tree(case_text=None))
        self.assertIsNone(cases)
        self.assertEqual(problem, "")

    def test_shot_case_needs_no_run(self):
        text = """cases:
  camp-marks:
    covers: [ui]
    when: ["src/ui/*"]
    judge: shot
    flow: camp-mark-matrix
"""
        cases, problem = prove_cases(make_tree(case_text=text))
        self.assertEqual(problem, "")
        assert cases is not None
        self.assertEqual(cases[0].run_kind, "shot")
        self.assertEqual(cases[0].flow, "camp-mark-matrix")

    def assert_refused(self, text: str, *fragments: str) -> None:
        cases, problem = prove_cases(make_tree(case_text=text))
        self.assertIsNone(cases)
        self.assertNotEqual(problem, "")
        for fragment in fragments:
            self.assertIn(fragment, problem)

    def test_unknown_judge_kind_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: vibes
""",
            "judge", "vibes", "exit",
        )

    def test_skip_without_reason_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    skip:
""",
            "skip", "reason",
        )
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    skip: ""
""",
            "skip", "reason",
        )

    def test_run_bare_word_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalog
    judge: exit
""",
            "neither a registered prove check", "command line",
        )

    def test_run_missing_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    judge: exit
""",
            "declares no run",
        )

    def test_covers_missing_refused(self):
        self.assert_refused(
            """cases:
  x:
    when: ["*"]
    run: catalogs
    judge: exit
""",
            "covers",
        )

    def test_unknown_top_level_key_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
checks:
  y: 1
""",
            "top level", "checks",
        )

    def test_unknown_case_key_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    retries: 3
""",
            "retries", "not a prove-case setting",
        )

    def test_cases_not_a_mapping_refused(self):
        self.assert_refused("cases: [a, b]\n", "'cases'", "not a mapping")

    def test_case_not_a_mapping_refused(self):
        self.assert_refused("cases:\n  x: soon\n", "not a mapping of settings")

    def test_colon_name_key_refused_with_the_hyphen_grammar(self):
        # Issue #588's input: a kind:name written as a key
        # arrives as the name's tail (the parser splits on
        # the first colon) — the refusal names the real cause,
        # never "not a mapping of settings".
        text = "cases:\n  shot:pause:\n    covers: [ui]\n"
        cases, problem = prove_cases(make_tree(case_text=text))
        self.assertIsNone(cases)
        self.assertIn("one word", problem)
        self.assertIn("shot-pause", problem)
        self.assertNotIn("not a mapping of settings", problem)

    def test_colon_bearing_id_refused_by_the_name_check(self):
        # The name check itself refuses a colon-bearing id,
        # wherever it arrives from.
        case, problem = _case_entry("shot:pause", {"covers": ["ui"]})
        self.assertIsNone(case)
        self.assertIn("one word", problem)
        self.assertIn("shot-pause", problem)
        self.assertNotIn("kind:name", problem)

    def test_expect_judge_without_lines_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: expect
""",
            "expect", "names no lines",
        )

    def test_expect_lines_on_other_judge_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    expect_absent: ["ERROR"]
""",
            "only an expect judge reads them",
        )

    def test_shot_without_flow_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [ui]
    when: ["*"]
    judge: shot
""",
            "shot", "flow",
        )

    def test_flow_on_non_shot_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [ui]
    when: ["*"]
    run: catalogs
    judge: exit
    flow: camp
""",
            "only a shot-judged case carries one",
        )

    def test_unknown_failure_class_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    classes: [oops]
""",
            "failure class", "oops",
        )

    def test_unknown_status_trigger_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when_status: [M]
    run: catalogs
    judge: exit
""",
            "status trigger", "M",
        )

    def test_enabled_not_boolean_refused(self):
        self.assert_refused(
            """cases:
  x:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    enabled: maybe
""",
            "enabled", "true or false",
        )

    def test_unreadable_subset_text_refused(self):
        self.assert_refused(
            "cases:\n  this line is not an entry\n",
            "not readable prove cases",
        )
