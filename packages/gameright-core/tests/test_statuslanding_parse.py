from statuslandingkit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, mcp, platformfact, statuslanding
from gameright.core.ciworkflow import render_workflow
from gameright.core.statuslanding import parse_declaration, run_landing_check
from statuslandingkit import ROADMAP, declaration


class ParseTests(unittest.TestCase):
    def test_entries_parse_in_declaration_order_with_defaults(self):
        entries, _direct, problems = parse_declaration(
            declaration(
                [
                    ("changelog", "gameright doc changelog check", "Add the entry.", None),
                    ("caps", "gameright prove file-cap", "Cut the file.", 45),
                ]
            )
        )
        self.assertEqual(problems, [])
        self.assertEqual([e["name"] for e in entries], ["changelog", "caps"])
        self.assertEqual(entries[0]["timeout"], statuslanding.DEFAULT_TIMEOUT)
        self.assertEqual(entries[1]["timeout"], 45)

    def test_a_missing_fix_is_a_problem_and_parses_no_entries(self):
        entries, _direct, problems = parse_declaration(
            "checks:\n  changelog:\n    run: gameright doc changelog check\n"
        )
        self.assertEqual(entries, [])
        self.assertTrue(any("no fix:" in p for p in problems), problems)

    def test_a_missing_run_is_a_problem(self):
        _entries, _direct, problems = parse_declaration(
            "checks:\n  changelog:\n    fix: Add the entry.\n"
        )
        self.assertTrue(any("no run:" in p for p in problems), problems)

    def test_unknown_keys_at_either_level_are_problems(self):
        _e, _direct, problems = parse_declaration(
            "checks:\n  a:\n    run: x\n    fix: y\n    speedy: yes\nother: 1\n"
        )
        self.assertTrue(any("unknown key 'speedy'" in p for p in problems), problems)
        self.assertTrue(any("unknown key 'other'" in p for p in problems), problems)

    def test_a_bad_timeout_is_a_problem(self):
        for bad in ("soon", "0", "-3"):
            _e, _direct, problems = parse_declaration(
                f"checks:\n  a:\n    run: x\n    fix: y\n    timeout: {bad}\n"
            )
            self.assertTrue(
                any("positive whole number" in p for p in problems),
                (bad, problems),
            )

    def test_no_checks_declared_is_a_problem(self):
        for text in ("checks: {}\n", "checks:\n", ""):
            _e, _direct, problems = parse_declaration(text)
            self.assertTrue(problems, text)

    def test_the_docstring_example_parses_cleanly(self):
        # The module docstring's declaration example must be a
        # shape the parser takes (issue #597: it once wrapped
        # its fix: value, a form the parser refuses).
        lines = statuslanding.__doc__.splitlines()
        start = lines.index("    checks:")
        block = []
        for line in lines[start:]:
            if line.strip() and not line.startswith("    "):
                break
            block.append(line[4:])
            if not line.strip():
                break
        entries, _direct, problems = parse_declaration("\n".join(block) + "\n")
        self.assertEqual(problems, [])
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["name"], "changelog")
        self.assertEqual(entries[0]["run"], "gameright doc changelog check")
        self.assertEqual(
            entries[0]["fix"],
            "Add the entry this change owes under "
            "changelog/unreleased/, in the pool's shape.",
        )
        self.assertEqual(entries[0]["timeout"], 120)

    def test_a_wrapped_value_is_refused_with_the_single_line_remedy(self):
        entries, _direct, problems = parse_declaration(
            "checks:\n"
            "  changelog:\n"
            "    run: gameright doc changelog check\n"
            "    fix: Add the entry this change owes under\n"
            "      changelog/unreleased/, in the pool's shape.\n"
        )
        self.assertEqual(entries, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("line 5 is not a landing entry", problems[0])
        self.assertIn("has no 'key:' shape", problems[0])
        self.assertIn("values are single-line", problems[0])
        self.assertIn("the whole value belongs on its key's line", problems[0])


class DirectParseTests(unittest.TestCase):
    def test_direct_steps_parse_with_and_without_notes(self):
        _entries, direct, problems = parse_declaration(
            "checks:\n"
            "  changelog:\n"
            "    run: gameright doc changelog check\n"
            "    fix: Add the entry.\n"
            "direct:\n"
            "  code-map: runs as its own CI job; the gate does not repeat it\n"
            "  demo-freshness:\n"
        )
        self.assertEqual(problems, [])
        self.assertEqual(
            direct,
            [
                {
                    "name": "code-map",
                    "note": "runs as its own CI job; the gate does not repeat it",
                },
                {"name": "demo-freshness", "note": ""},
            ],
        )

    def test_an_absent_direct_section_is_empty_never_a_problem(self):
        _entries, direct, problems = parse_declaration(
            declaration([("one", "run it", "Fix it.", None)])
        )
        self.assertEqual(problems, [])
        self.assertEqual(direct, [])

    def test_a_direct_section_that_is_not_a_mapping_is_a_problem(self):
        _e, _d, problems = parse_declaration(
            "checks:\n  a:\n    run: x\n    fix: y\ndirect: [code-map]\n"
        )
        self.assertTrue(any("direct must be a mapping" in p for p in problems), problems)

    def test_a_direct_step_with_a_nested_mapping_is_a_problem(self):
        _e, _d, problems = parse_declaration(
            "checks:\n  a:\n    run: x\n    fix: y\n"
            "direct:\n  code-map:\n    why: nested\n"
        )
        self.assertTrue(
            any("single-line note or nothing" in p for p in problems), problems
        )

    def test_a_step_named_both_declared_and_direct_is_a_problem(self):
        entries, _d, problems = parse_declaration(
            "checks:\n  code-map:\n    run: x\n    fix: y\n"
            "direct:\n  code-map: runs in CI\n"
        )
        self.assertEqual(entries, [])
        self.assertTrue(any("both as a declared check" in p for p in problems), problems)

    def test_the_unknown_key_message_names_both_sections(self):
        _e, _d, problems = parse_declaration(
            "checks:\n  a:\n    run: x\n    fix: y\nother: 1\n"
        )
        self.assertTrue(
            any("declares only checks and direct" in p for p in problems), problems
        )


class WorkflowJobsTests(unittest.TestCase):
    def test_the_generated_workflow_yields_its_jobs_in_order(self):
        jobs, problem = statuslanding._workflow_jobs(
            render_workflow(["changelog", "code-map", "prove"], "0.3.2")
        )
        self.assertEqual(problem, "")
        self.assertEqual(jobs, ["changelog", "code-map", "prove"])

    def test_an_empty_jobs_section_reads_as_no_jobs(self):
        jobs, problem = statuslanding._workflow_jobs("name: X\njobs: {}\n")
        self.assertEqual((jobs, problem), ([], ""))

    def test_a_file_with_no_jobs_section_is_a_problem(self):
        jobs, problem = statuslanding._workflow_jobs("name: X\non:\n  push:\n")
        self.assertEqual(jobs, [])
        self.assertIn("no jobs: section", problem)

    def test_a_non_job_line_at_the_job_level_is_a_problem(self):
        _jobs, problem = statuslanding._workflow_jobs(
            "jobs:\n  - just-a-list-item\n"
        )
        self.assertIn("not a job entry", problem)


class RoadmapItemsTests(unittest.TestCase):
    def test_items_parse_with_folded_prose_joined(self):
        items, problem = statuslanding._roadmap_items(ROADMAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [item["id"] for item in items],
            ["alpha-build", "beta-build", "gamma-notes", "delta-build"],
        )
        beta = items[1]
        self.assertEqual(beta["title"], "Beta build: the second phase")
        self.assertEqual(beta["issue"], "42, 43")
        self.assertEqual(
            beta["want"],
            "Build the beta. It also cites #44 and #45 "
            "in its second phase.",
        )

    def test_a_file_with_no_items_section_is_a_problem(self):
        _items, problem = statuslanding._roadmap_items("mode: pillars\n")
        self.assertIn("no items: section", problem)

    def test_a_non_entry_line_under_items_is_a_problem(self):
        _items, problem = statuslanding._roadmap_items(
            "items:\n  just-a-scalar\n"
        )
        self.assertIn("not an item entry", problem)

    def test_an_empty_items_list_reads_as_no_items(self):
        items, problem = statuslanding._roadmap_items("items: []\n")
        self.assertEqual((items, problem), ([], ""))

    def test_the_citation_grammar(self):
        self.assertEqual(
            statuslanding._prose_citations(
                "It also cites #44 and #45 in phase two."
            ),
            [44, 45],
        )
        self.assertEqual(
            statuslanding._prose_citations("carries #99 as a mention"),
            [],
        )
        self.assertEqual(
            statuslanding._prose_citations("also cites the design thread"),
            [],
        )
        self.assertEqual(statuslanding._field_issues("42, 43"), [42, 43])
        self.assertEqual(statuslanding._field_issues(""), [])
