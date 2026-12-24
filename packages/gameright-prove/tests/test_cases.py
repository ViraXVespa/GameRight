"""Prove cases tests (issue #545, slices S1–S2): the
declaration grammar and its plain-words refusals, the cases
listing, and the coverage read over fixture trees —
including, since S2, the unproved count the verdict ledger
feeds it. The runner's own tests live in test_caserunner."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.prove.cases import _case_entry
from gameright.prove.prove import cases_listing, prove_cases, prove_coverage


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
| ui — the screens | `src/ui/` |
"""

FULL_DECLARATION = """cases:
  guard-action-lands:
    covers: [combat]
    when: ["src/combat/*"]
    run: "python3 tools/check_guard.py"
    judge: result
    why: "the guard action's wiring is registered and loads"
  boot-clean:
    covers: [boot]
    when: ["*"]
    run: "python3 tools/boot_probe.py"
    judge: expect
    expect_absent: ["SCRIPT ERROR"]
  stale-refs:
    covers: [ui, combat]
    when: ["*.md"]
    when_status: [D, R]
    run: catalogs
    judge: exit
    classes: [stale]
"""


def make_tree(case_text: str | None = FULL_DECLARATION, code_map: str | None = CODE_MAP) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    write(root, "src/ui/panel.gd", "extends Node\n")
    write(root, "README.md", "# fixture\n")
    if code_map is not None:
        write(root, "design/code-map.md", code_map)
    if case_text is not None:
        write(root, "design/prove_cases.yaml", case_text)
    return root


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


class CoverageTests(unittest.TestCase):
    def test_cm_codemap_vocabulary_is_read(self):
        # Issue #1473: a tree carrying its map in the CM-
        # grammar (design/codemap.md, no design/code-map.md)
        # reads its coverage vocabulary from the CM table's
        # row IDs — the areas a case can stand for.
        cm_map = """# Codemap

| ID | Area | Design doc | Code | Status |
|---|---|---|---|---|
| CM-systems | systems | design/systems/ | — | planned |
| CM-systems-progression | systems | design/systems/progression.md | game/services/progression.gd | active |
"""
        text = """cases:
  progression-covered:
    covers: [cm-systems-progression]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        root = make_tree(case_text=text, code_map=None)
        write(root, "design/codemap.md", cm_map)
        found = prove_coverage(root)
        body = "\n".join(found.lines)
        self.assertIn("cm-systems-progression: 1 live", body)
        self.assertIn("cm-systems: 0 live", body)
        self.assertEqual(found.fields["areas"], 2)

    def test_covers_unknown_area_refused(self):
        text = """cases:
  x:
    covers: [dungeon]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        body = "\n".join(found.lines)
        self.assertIn("dungeon", body)
        self.assertIn("does not declare", body)

    def test_full_declaration_covers_every_area(self):
        found = prove_coverage(make_tree())
        body = "\n".join(found.lines)
        self.assertIn("ui: 1 live", body)  # stale-refs covers ui
        self.assertIn("combat: 2 live", body)  # guard + stale-refs
        self.assertEqual(found.fields["uncovered"], 0)

    def test_uncovered_area_named_when_missing(self):
        text = """cases:
  only-combat:
    covers: [combat]
    when: ["src/combat/*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["uncovered"], 2)
        body = "\n".join(found.lines)
        self.assertIn("boot: 0 live", body)
        self.assertIn("UNCOVERED", body)
        self.assertIn("uncovered areas: boot, ui", body)

    def test_skipped_case_counts_as_skipped_not_covered(self):
        text = """cases:
  boot-later:
    covers: [boot]
    when: ["*"]
    run: catalogs
    judge: exit
    skip: "the boot fixture is not built yet"
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["skipped"], 1)
        self.assertEqual(found.fields["live"], 0)
        body = "\n".join(found.lines)
        self.assertIn("boot: 0 live, 1 skipped", body)
        self.assertIn("the boot fixture is not built yet", body)
        # boot's only case is skipped, so boot counts uncovered —
        # as do combat and ui, which no case names at all.
        self.assertEqual(found.fields["uncovered"], 3)
        self.assertIn("uncovered areas: combat, boot, ui", body)

    def test_unrouted_case_named(self):
        text = """cases:
  ghost:
    covers: [combat]
    when: ["src/nowhere/*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["unrouted"], 1)
        self.assertIn("ghost", "\n".join(found.lines))

    def test_case_with_no_route_is_unrouted(self):
        text = """cases:
  routeless:
    covers: [combat]
    run: catalogs
    judge: result
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["unrouted"], 1)

    def test_status_trigger_case_is_routed(self):
        text = """cases:
  stale-refs:
    covers: [combat]
    when_status: [D]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["unrouted"], 0)

    def test_no_declaration_is_info_unverified(self):
        found = prove_coverage(make_tree(case_text=None))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["unverified"], "no-declaration")
        self.assertIn("unverified", "\n".join(found.lines))

    def test_no_code_map_is_info_unverified(self):
        found = prove_coverage(make_tree(code_map=None))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["unverified"], "no-code-map")

    def test_unproved_counts_every_live_case_without_a_ledger(self):
        # S2: the unproved zero is counted from the verdict
        # ledger; a tree that never recorded a run has every
        # live case unproved (never run), named with its
        # reason. S3: the shot-state zero is counted too —
        # this fixture declares no shot cases and no shot
        # states, so the count stands at zero declared, said
        # on the face, not rendered as not-counted.
        found = prove_coverage(make_tree())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["uncovered"], 0)
        self.assertEqual(found.fields["unrouted"], 0)
        self.assertEqual(found.fields["unproved"], 3)
        self.assertEqual(found.fields["shot_states"], 0)
        self.assertEqual(found.fields["shot_unreached"], 0)
        body = "\n".join(found.lines)
        self.assertIn("unproved cases: 3", body)
        self.assertIn("guard-action-lands (never run)", body)
        self.assertIn("shot states: none declared", body)
        self.assertNotIn("not counted", body)
        self.assertNotIn("not-counted", body)

    def test_disabled_case_is_not_live(self):
        text = """cases:
  off:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    enabled: false
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertEqual(found.fields["live"], 0)
        self.assertEqual(found.fields["disabled"], 1)
        self.assertIn("combat: 0 live, 0 skipped, 1 disabled", "\n".join(found.lines))

    def test_all_exit_judges_named_as_no_evidence_grade(self):
        text = """cases:
  a:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
  b:
    covers: [boot]
    when: ["*"]
    run: catalogs
    judge: exit
  c:
    covers: [ui]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        found = prove_coverage(make_tree(case_text=text))
        self.assertIn(
            "no evidence-grade judging", "\n".join(found.lines)
        )
        # The three cases never ran, so the read fails on the
        # unproved zero — the evidence-grade line is a report,
        # not the verdict.
        self.assertEqual(found.fields["unproved"], 3)
        self.assertEqual(found.status, "FAIL")

    def test_malformed_declaration_refuses_coverage(self):
        found = prove_coverage(make_tree(case_text="cases:\n  x: soon\n"))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "prove-cases-unusable")


class ListingTests(unittest.TestCase):
    def test_listing_states_and_order(self):
        text = """cases:
  first:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    skip: "waiting on the fixture"
  second:
    covers: [boot]
    when: ["src/boot/*"]
    run: "python3 tools/boot.py"
    judge: result
    enabled: false
"""
        found = cases_listing(make_tree(case_text=text))
        self.assertEqual(found.status, "PASS")
        body = found.lines
        self.assertLess(
            next(i for i, line in enumerate(body) if line.startswith("first:")),
            next(i for i, line in enumerate(body) if line.startswith("second:")),
        )
        joined = "\n".join(body)
        self.assertIn("SKIPPED: waiting on the fixture", joined)
        self.assertIn("DISABLED", joined)

    def test_listing_no_declaration_is_info(self):
        found = cases_listing(make_tree(case_text=None))
        self.assertEqual(found.status, "INFO")
        self.assertIn("no routing table", "\n".join(found.lines))

    def test_listing_unknown_area_refused(self):
        text = """cases:
  x:
    covers: [dungeon]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        found = cases_listing(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        self.assertIn("dungeon", "\n".join(found.lines))


class DispatchTests(unittest.TestCase):
    """The two commands dispatch through the CLI: the listing
    renders the fixture's declaration, and coverage renders
    its verdict — the same surfaces the shell sees."""

    def run_cli(self, argv, root: Path):
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=Path(log_root))
        return code, stream.getvalue().splitlines()

    def test_cases_dispatches(self):
        root = make_tree()
        code, lines = self.run_cli(["prove", "cases", "--root", str(root)], root)
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))
        self.assertIn("guard-action-lands", "\n".join(lines))

    def test_coverage_dispatches(self):
        root = make_tree()
        code, lines = self.run_cli(["prove", "coverage", "--root", str(root)], root)
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))
        self.assertIn("unproved=3", lines[-1])


if __name__ == "__main__":
    unittest.main()
