"""The done-before-open gate (issue #538): the parse
(a declaration's shape problems are named in plain
words and run nothing), the run (every declared entry
runs; exit 0 passes, a non-zero exit is a MISS with
the entry's fix printed verbatim, an entry that
cannot run is unrunnable — its own class, never
skipped, never a pass), the verdict classes (clear /
missed / defective / unverified, and no declaration
anywhere is a refusal, never a vacuous pass), the
handler's path resolution (--config direct, the
landing: key, the design/landing.yaml default), the
boundary-2 answer (a declared test-suite run is
treated as what it is declared as — the protocol
detects no intent — with the doctrine on the
verdict's face), and the MCP posture (classified
write, refused outright through the server).

Fixture checks are small Python scripts written into
temporary trees and run for real; no test touches a
live declaration.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock

from gameright.core import definitions, mcp, platformfact, statuslanding
from gameright.core.ciworkflow import render_workflow
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry, load_registry
from gameright.core.statuslanding import parse_declaration, run_landing_check

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)
PY = sys.executable

SCRIPTS = {
    "ok.py": "import sys\nsys.exit(0)\n",
    "bad.py": (
        "import sys\n"
        "print('the changelog has no entry for this change')\n"
        "sys.exit(3)\n"
    ),
    "loud.py": (
        "import sys\n"
        "for i in range(25):\n"
        "    print(f'line {i}')\n"
        "sys.exit(1)\n"
    ),
    "slow.py": "import time\ntime.sleep(5)\n",
    "marker.py": (
        "import pathlib, sys\n"
        "pathlib.Path(sys.argv[1]).write_text('ran', encoding='utf-8')\n"
    ),
}


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    write_files(root, files)
    return tmp, root


def declaration(entries: list[tuple[str, str, str, int | None]]) -> str:
    lines = ["checks:"]
    for name, run, fix, timeout in entries:
        lines.append(f"  {name}:")
        lines.append(f"    run: {run}")
        lines.append(f"    fix: {fix}")
        if timeout is not None:
            lines.append(f"    timeout: {timeout}")
    return "\n".join(lines) + "\n"


def script_run(root: Path, script: str, extra: str = "") -> str:
    return f"{PY} {root / script}{extra}"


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


class CoverageTests(unittest.TestCase):
    """The coverage read over fixture trees: the workflow
    files are text fixtures in the generated shape (via
    ciworkflow.render_workflow) or hand shapes; only the
    declared checks run."""

    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, text: str, files: dict[str, str] | None = None):
        write_files(self.root, files or {})
        self.config.write_text(text, encoding="utf-8")
        return run_landing_check(self.config, self.root, now=NOW)

    def declared(self, *names: str) -> str:
        return declaration(
            [(name, script_run(self.root, "ok.py"), f"Fix {name}.", None) for name in names]
        )

    def test_an_uncovered_ci_check_is_printed_and_the_verdict_stands(self):
        workflow = render_workflow(["changelog", "code-map", "prove"], "0.3.2")
        found, detail = self.run_gate(
            self.declared("changelog", "prove"),
            {".github/workflows/gameright.yml": workflow},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["ci_checks"], 3)
        self.assertEqual(found.fields["uncovered"], 1)
        self.assertEqual(found.fields["coverage"], "read")
        text = "\n".join(found.lines)
        self.assertIn("coverage: uncovered — CI runs code-map", text)
        self.assertIn("neither declares it nor names it direct", text)
        self.assertEqual(detail["coverage"]["uncovered"], ["code-map"])

    def test_naming_the_check_direct_empties_the_uncovered_set(self):
        workflow = render_workflow(["changelog", "code-map", "prove"], "0.3.2")
        text_decl = self.declared("changelog", "prove") + (
            "direct:\n  code-map: runs as its own CI job\n"
        )
        found, _detail = self.run_gate(
            text_decl, {".github/workflows/gameright.yml": workflow}
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["uncovered"], 0)
        text = "\n".join(found.lines)
        self.assertIn("every check CI runs is declared or named direct", text)
        self.assertIn("the uncovered set is empty", text)

    def test_no_direct_section_still_prints_the_uncovered_set(self):
        # Acceptance: a declaration with no direct section
        # at all reads the section as empty, not as an
        # error — and its uncovered set prints.
        workflow = render_workflow(["code-map"], "0.3.2")
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {".github/workflows/gameright.yml": workflow},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["uncovered"], 1)
        self.assertIn("code-map", "\n".join(found.lines))

    def test_no_workflows_names_the_absent_read(self):
        found, _detail = self.run_gate(self.declared("changelog"))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["coverage"], "absent")
        self.assertEqual(found.fields["ci_checks"], 0)
        self.assertIn(
            "no CI workflow stands under", "\n".join(found.lines)
        )

    def test_a_drifted_workflow_is_named_unread_never_guessed(self):
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {".github/workflows/gameright.yml": "name: Hand-kept\non:\n  push:\n"},
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["coverage"], "unread")
        text = "\n".join(found.lines)
        self.assertIn(".github/workflows/gameright.yml could not be read", text)
        self.assertIn("no jobs: section", text)
        self.assertIn("nothing is guessed from it", text)

    def test_a_partial_read_still_names_the_uncovered_set(self):
        workflow = render_workflow(["code-map"], "0.3.2")
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {
                ".github/workflows/gameright.yml": workflow,
                ".github/workflows/extra.yml": "name: Drifted\n",
            },
        )
        self.assertEqual(found.fields["coverage"], "partial")
        self.assertEqual(found.fields["uncovered"], 1)
        text = "\n".join(found.lines)
        self.assertIn("extra.yml could not be read", text)
        self.assertIn("coverage: uncovered — CI runs code-map", text)

    def test_jobs_that_are_not_harness_checks_are_not_the_gate_universe(self):
        workflow = (
            "name: Hand CI\non:\n  push:\njobs:\n"
            "  tests:\n    runs-on: ubuntu-latest\n"
            "  code-map:\n    runs-on: ubuntu-latest\n"
        )
        found, _detail = self.run_gate(
            self.declared("changelog"),
            {".github/workflows/ci.yml": workflow},
        )
        self.assertEqual(found.fields["ci_checks"], 1)
        self.assertEqual(found.fields["uncovered"], 1)
        self.assertIn("CI runs code-map", "\n".join(found.lines))

    def test_a_miss_still_carries_the_coverage_line(self):
        workflow = render_workflow(["code-map"], "0.3.2")
        found, _detail = self.run_gate(
            declaration(
                [("bad", script_run(self.root, "bad.py"), "Fix it.", None)]
            ),
            {".github/workflows/gameright.yml": workflow},
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertIn("coverage: uncovered", "\n".join(found.lines))


ROADMAP = """mode: pillars

pillars:
  P1: The harness

items:
  - id: alpha-build
    title: Alpha build
    pillar: P1
    issue: 41
    status: in-progress
    want: >-
      Build the alpha.
  - id: beta-build
    title: "Beta build: the second phase"
    pillar: P1
    issue: 42, 43
    status: planned
    want: >-
      Build the beta. It also cites #44
      and #45 in its second phase.
  - id: gamma-notes
    title: Gamma notes
    pillar: P1
    manual: >-
      certified by hand, not by an issue
    status: done
    want: >-
      Notes that carry #99 as a bare mention.
  - id: delta-build
    title: Delta build
    pillar: P1
    status: in-progress
    want: >-
      Build the delta. It also cites #46.
"""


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


class IssueCoverageTests(unittest.TestCase):
    """The issue-coverage read (issue #722) over fixture
    trees: the roadmap is a text fixture in the written
    block style; only the declared checks run."""

    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, roadmap: str | None, issue: int | None):
        files = {}
        if roadmap is not None:
            files["design/roadmap.yaml"] = roadmap
        write_files(self.root, files)
        self.config.write_text(
            declaration(
                [("one", script_run(self.root, "ok.py"), "Fix one.", None)]
            ),
            encoding="utf-8",
        )
        return run_landing_check(
            self.config, self.root, now=NOW, issue=issue
        )

    def test_a_field_cited_issue_is_covered_and_the_verdict_stands(self):
        found, detail = self.run_gate(ROADMAP, 41)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue"], 41)
        self.assertEqual(found.fields["issue_coverage"], "covered")
        text = "\n".join(found.lines)
        self.assertIn(
            "issue coverage: covered — roadmap item alpha-build "
            "cites issue #41 in its issue: field with stored "
            "status in-progress",
            text,
        )
        self.assertEqual(detail["issue_coverage"]["via"], "field")

    def test_a_prose_cited_issue_is_covered(self):
        found, detail = self.run_gate(ROADMAP, 46)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "covered")
        self.assertEqual(detail["issue_coverage"]["item"], "delta-build")
        self.assertEqual(detail["issue_coverage"]["via"], "prose")
        self.assertIn(
            "an also-cites clause in its prose",
            "\n".join(found.lines),
        )

    def test_a_planned_citation_disagrees_with_a_landing_build(self):
        found, _detail = self.run_gate(ROADMAP, 42)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["issue_coverage"], "disagreeing")
        text = "\n".join(found.lines)
        self.assertIn(
            "roadmap item beta-build cites issue #42 with "
            "stored status planned",
            text,
        )
        self.assertIn("gameright doc roadmap set", text)

    def test_a_planned_prose_citation_also_disagrees(self):
        # beta-build also-cites #44 in its want and stands
        # planned: the derivation reads prose citations
        # into an item's state, so the disagreement rule
        # reads them too.
        found, detail = self.run_gate(ROADMAP, 44)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "disagreeing")
        self.assertEqual(detail["issue_coverage"]["item"], "beta-build")
        self.assertEqual(detail["issue_coverage"]["via"], "prose")

    def test_an_uncited_issue_is_uncovered_with_its_remedy(self):
        found, detail = self.run_gate(ROADMAP, 99)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "uncovered")
        self.assertEqual(detail["issue_coverage"]["items"], 4)
        text = "\n".join(found.lines)
        self.assertIn(
            "issue coverage: uncovered — issue #99 is cited "
            "by no item",
            text,
        )
        self.assertIn("cannot see an absence from both", text)
        self.assertIn("gameright doc roadmap add", text)
        self.assertIn("record the exemption", text)

    def test_no_roadmap_names_the_absent_read(self):
        found, _detail = self.run_gate(None, 41)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "absent")
        self.assertIn(
            "no roadmap stands at design/roadmap.yaml",
            "\n".join(found.lines),
        )

    def test_a_drifted_roadmap_is_named_unread_never_guessed(self):
        found, _detail = self.run_gate("items:\n  just-a-scalar\n", 41)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "unread")
        text = "\n".join(found.lines)
        self.assertIn("design/roadmap.yaml could not be read", text)
        self.assertIn("not an item entry", text)
        self.assertIn("nothing is guessed from it", text)

    def test_no_issue_named_runs_no_issue_read(self):
        found, detail = self.run_gate(ROADMAP, None)
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("issue_coverage", found.fields)
        self.assertNotIn("issue coverage", "\n".join(found.lines))
        self.assertIsNone(detail["issue_coverage"])

    def test_the_field_citation_is_the_tie_over_a_prose_citation(self):
        roadmap = (
            "items:\n"
            "  - id: prose-first\n"
            "    title: Prose first\n"
            "    status: in-progress\n"
            "    want: >-\n"
            "      It also cites #50 in passing.\n"
            "  - id: field-second\n"
            "    title: Field second\n"
            "    issue: 50\n"
            "    status: planned\n"
        )
        found, detail = self.run_gate(roadmap, 50)
        self.assertEqual(found.fields["issue_coverage"], "disagreeing")
        self.assertEqual(detail["issue_coverage"]["item"], "field-second")
        self.assertEqual(detail["issue_coverage"]["via"], "field")

    def test_a_miss_still_carries_the_issue_coverage_line(self):
        write_files(self.root, {"design/roadmap.yaml": ROADMAP})
        self.config.write_text(
            declaration(
                [("bad", script_run(self.root, "bad.py"), "Fix it.", None)]
            ),
            encoding="utf-8",
        )
        found, _detail = run_landing_check(
            self.config, self.root, now=NOW, issue=99
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertIn(
            "issue coverage: uncovered", "\n".join(found.lines)
        )


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, entries):
        self.config.write_text(declaration(entries), encoding="utf-8")
        return run_landing_check(self.config, self.root, now=NOW)

    def test_all_passing_is_a_pass_with_every_entry_named(self):
        found, _detail = self.run_gate(
            [
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
                ("two", script_run(self.root, "ok.py"), "Fix two.", None),
            ]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["passed"], 2)
        text = "\n".join(found.lines)
        self.assertIn("ok one", text)
        self.assertIn("ok two", text)
        self.assertIn("landing check: PASS", text)

    def test_a_miss_prints_the_fix_verbatim_and_names_the_passes(self):
        fix = "Add the entry this change owes under changelog/unreleased/, in the pool's shape."
        found, _detail = self.run_gate(
            [
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
                ("changelog", script_run(self.root, "bad.py"), fix, None),
            ]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertEqual(found.fields["missed"], 1)
        text = "\n".join(found.lines)
        self.assertIn("ok one", text)
        self.assertIn("MISS changelog — exit 3", text)
        self.assertIn(f"Fix: {fix}", text)
        self.assertIn("the changelog has no entry for this change", text)

    def test_the_output_tail_is_bounded_and_labelled(self):
        found, _detail = self.run_gate(
            [("loud", script_run(self.root, "loud.py"), "Quiet it.", None)]
        )
        text = "\n".join(found.lines)
        self.assertIn("output (last 10 of 25 line(s)):", text)
        self.assertIn("line 24", text)
        self.assertNotIn("line 14", text)

    def test_a_missing_command_is_unrunnable_never_skipped(self):
        found, _detail = self.run_gate(
            [
                ("gone", "gameright-no-such-executable-538 check", "Fix the path.", None),
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
            ]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "defective")
        self.assertEqual(found.fields["unrunnable"], 1)
        self.assertEqual(found.fields["passed"], 1)
        text = "\n".join(found.lines)
        self.assertIn("UNRUNNABLE gone", text)
        self.assertIn("could not be run", text)

    def test_a_timeout_is_unrunnable_not_a_miss(self):
        found, _detail = self.run_gate(
            [("slow", script_run(self.root, "slow.py"), "Speed it up.", 1)]
        )
        self.assertEqual(found.fields["state"], "defective")
        self.assertEqual(found.fields["unrunnable"], 1)
        self.assertEqual(found.fields["missed"], 0)
        self.assertIn("timed out after 1s", "\n".join(found.lines))

    def test_a_malformed_declaration_runs_nothing(self):
        marker = self.root / "marker.txt"
        self.config.write_text(
            declaration(
                [
                    ("writer", script_run(self.root, "marker.py", f" {marker}"), "Fix.", None),
                    ("broken", script_run(self.root, "ok.py"), "", None),
                ]
            ).replace("    fix: \n", ""),
            encoding="utf-8",
        )
        found, _detail = run_landing_check(self.config, self.root, now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "malformed-declaration")
        self.assertFalse(marker.exists())

    def test_an_unreadable_declaration_is_unverified(self):
        found, _detail = run_landing_check(
            self.root / "absent.yaml", self.root, now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")

    def test_a_declared_test_suite_is_a_check_like_any_other(self):
        # Boundary 2, as designed: the protocol detects no
        # intent. A declaration that names a test-suite run
        # gets a MISS when it fails — and the doctrine
        # excluding tests stands on the verdict's face.
        tmp, tree = make_tree(
            {
                "tests/test_failing.py": (
                    "import unittest\n\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_it(self):\n"
                    "        self.assertEqual(1, 2)\n"
                ),
                "landing.yaml": declaration(
                    [
                        (
                            "suite",
                            f"{PY} -m unittest discover -s tests",
                            "Make the suite green.",
                            None,
                        )
                    ]
                ),
            }
        )
        self.addCleanup(tmp.cleanup)
        found, _detail = run_landing_check(tree / "landing.yaml", tree, now=NOW)
        self.assertEqual(found.fields["state"], "missed")
        text = "\n".join(found.lines)
        self.assertIn("MISS suite", text)
        self.assertIn("Test suites are not landing checks", text)


class HandlerTests(unittest.TestCase):
    def call(self, root: Path, **overrides):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        values = {"root": str(root), "requester": "", "config": ""}
        values.update(overrides)
        args = SimpleNamespace(**values)
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        status, fields = statuslanding.landing_check(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_no_declaration_anywhere_refuses(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-declaration")
        self.assertIn("no landing checks are declared", text)

    def test_the_default_declaration_runs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/landing.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")

    def test_the_configured_landing_path_runs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": "landing: custom/checks.yaml\n",
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["checks"], 1)

    def test_a_profile_declared_path_runs_under_its_requester(self):
        # Issue #727: the requester is the one input the
        # gate cannot derive — a profile may carry the
        # tree's landing: path, and the run under that
        # profile judges the profile's declaration. The
        # reduced run-landing-check skill names this as
        # its residue; these fixtures are the deciding
        # steps it rests on.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": (
                    "requesters:\n"
                    "  hub:\n"
                    "    landing: custom/checks.yaml\n"
                ),
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root, requester="hub")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")
        self.assertEqual(
            fields["config"], str((root / "custom" / "checks.yaml").resolve())
        )

    def test_the_default_requester_does_not_see_a_profile_declaration(self):
        # The other half of #727's deciding step: the same
        # tree under the default requester declares
        # nothing — the profile's declaration is not the
        # default profile's to judge, and the refusal is
        # the honest absence, never a pass borrowed from
        # another profile's declaration.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": (
                    "requesters:\n"
                    "  hub:\n"
                    "    landing: custom/checks.yaml\n"
                ),
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-declaration")

    def test_the_default_requester_judges_the_default_declaration(self):
        # And where both stand, each requester judges its
        # own: the default requester reads the default
        # path (and its miss stands), the profile reads
        # its declared path — the wrong-profile run is a
        # verdict over a different declaration, which is
        # why the skill's step names the profile as the
        # run's own input, checked on the provenance line.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": (
                    "requesters:\n"
                    "  hub:\n"
                    "    landing: custom/checks.yaml\n"
                ),
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
                "design/landing.yaml": declaration(
                    [("bad", script_run(root, "bad.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "missed")
        self.assertEqual(
            fields["config"], str((root / "design" / "landing.yaml").resolve())
        )
        status, fields, _text = self.call(root, requester="hub")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")
        self.assertEqual(
            fields["config"], str((root / "custom" / "checks.yaml").resolve())
        )

    def test_config_direct_skips_a_broken_status_config(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": "bogus-key: 1\n",
                "elsewhere.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(
            root, config=str(root / "elsewhere.yaml")
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")


class RegistrationAndMcpTests(unittest.TestCase):
    def test_the_command_and_its_arguments(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        self.assertEqual(
            [arg.name for arg in command.args],
            ["root", "requester", "config", "issue"],
        )

    def test_access_classifies_the_gate_as_writing(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        self.assertEqual(mcp.ACCESS["status landing-check"], "write")
        self.assertTrue(mcp.command_writes(command, {}))

    def test_mcp_dispatch_refuses_the_gate_outright(self):
        registry = load_registry()
        server = mcp.Server(registry, write=True)
        line = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "gameright_status",
                    "arguments": {"op": "landing-check"},
                },
            }
        )
        reply = json.loads(server.handle(line))
        result = reply["result"]
        self.assertTrue(result["isError"])
        text = result["content"][0]["text"]
        self.assertIn("local CLI surface", text)
        self.assertIn("cannot be called through the server", text)


class EntrySplitPlatformTests(unittest.TestCase):
    """Issue #946: a landing entry's declared run is split
    with the platform's grammar — under the Windows
    grammar a backslash path argument arrives intact."""

    def test_a_backslash_argument_arrives_intact_on_windows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = root / "echo_arg.py"
            script.write_text(
                "import sys\nprint(sys.argv[1])\n", encoding="utf-8")
            entry = {
                "name": "echo",
                "run": f'{sys.executable} {script} "C:\\landing\\check.py"',
                "fix": "",
                "timeout": 30,
            }
            with mock.patch.object(
                    platformfact, "detect_platform", lambda: "windows"):
                outcome = statuslanding._run_entry(entry, root)
            self.assertEqual(outcome["outcome"], "passed")
            self.assertIn("C:\\landing\\check.py", outcome["tail"])


if __name__ == "__main__":
    unittest.main()
