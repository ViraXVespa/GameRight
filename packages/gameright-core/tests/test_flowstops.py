"""The flow declaration's stop-routing table (issue #749):
the vocabulary (failed for every step; the verdict
outcomes fail and unproved for the prove step alone), the
rows (retry bare or mapped, re-enter naming an earlier
declared step, park carrying its question, recommendation,
default and deadline — all four), the drift refusals (a row
for an undeclared step, a row for an outcome the step
cannot return, duplicate rows the parser would silently
overwrite), the coverage judgement (every outcome an
enabled step can return owes a row — an unrouted stop is a
defect of the declaration; a disabled step owes none, and
rows written for one stand), the rendering (the standing
table on the check's face, the named absence without one,
the built-in recurrence row), and the stops module's own
read (no table stands as None, not as a defect).

Fixture trees are temporary directories carrying a written
declaration and its language files; no test touches a live
declaration.
"""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.flowcheck import parse_declaration, read_flow
from gameright.core.flowstops import step_outcomes, stops_read

NOW = datetime(2026, 12, 15, 8, 0, 0, tzinfo=timezone.utc)

SHIPPED = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow/gather-assembly
  understand:
    kind: agent
    language: flow/understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow/implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow/prove
"""

PARK_PROVE_FAILED = """\
    failed:
      route: park
      question: The prove binding itself failed — is the prove setup sound?
      recommendation: Read the failure in the run record before rerunning.
      default: Start a new run once the setup is repaired.
      deadline: Before the next run is scheduled.
"""

PARK_UNPROVED = """\
    unproved:
      route: park
      question: Prove judged nothing — which case should have judged this change?
      recommendation: Name the missing case, then rerun prove.
      default: The run stands unproved and a new run is started.
      deadline: Before the change is called proved.
"""

TABLE = """\
stops:
  gather:
    failed: retry
  understand:
    failed: retry
  implement:
    failed: retry
  prove:
    fail:
      route: re-enter
      step: implement
""" + PARK_PROVE_FAILED + PARK_UNPROVED

LANGUAGES = (
    "flow/gather-assembly",
    "flow/understand",
    "flow/implement",
    "flow/prove",
)


def write_tree(root: Path, declaration: str | None) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    for ref in LANGUAGES:
        path = design / f"{ref}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {ref}\n\nStep language.\n", encoding="utf-8")
    if declaration is not None:
        (design / "flow.yaml").write_text(declaration, encoding="utf-8")
    return root


def read(root: Path):
    return read_flow(root / "design" / "flow.yaml", root, NOW)


def problems_of(text: str) -> list[str]:
    _steps, problems, _seeds = parse_declaration(text)
    return problems


class VocabularyTests(unittest.TestCase):
    def test_every_step_can_return_failed(self):
        steps, problems, _seeds = parse_declaration(SHIPPED)
        self.assertEqual(problems, [])
        for step in steps:
            self.assertIn("failed", step_outcomes(step))

    def test_verdict_outcomes_belong_to_the_prove_step_alone(self):
        steps, problems, _seeds = parse_declaration(SHIPPED)
        self.assertEqual(problems, [])
        by_name = {step["name"]: step for step in steps}
        self.assertEqual(
            step_outcomes(by_name["prove"]), ("failed", "fail", "unproved")
        )
        self.assertEqual(step_outcomes(by_name["gather"]), ("failed",))

    def test_a_prove_impl_under_another_name_returns_no_verdict(self):
        text = SHIPPED.replace("  prove:\n", "  verify:\n")
        steps, problems, _seeds = parse_declaration(text)
        self.assertEqual(problems, [])
        by_name = {step["name"]: step for step in steps}
        self.assertEqual(step_outcomes(by_name["verify"]), ("failed",))


class StandingTableTests(unittest.TestCase):
    def test_the_shipped_pipeline_with_its_table_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED + TABLE)
            found, detail = read(root)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["stops"], 6)
            routes = detail["routes"]
            self.assertEqual(routes["gather"]["failed"], {"route": "retry"})
            self.assertEqual(
                routes["prove"]["fail"],
                {"route": "re-enter", "step": "implement"},
            )
            park = routes["prove"]["unproved"]
            self.assertEqual(park["route"], "park")
            self.assertIn("which case", park["question"])

    def test_the_table_renders_on_the_check_face(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED + TABLE)
            found, _detail = read(root)
            text = "\n".join(found.lines)
            self.assertIn("prove/fail — re-enter implement", text)
            self.assertIn("gather/failed — retry once", text)
            self.assertIn("prove/unproved — park — question:", text)
            self.assertIn("the same stop twice parks", text)

    def test_no_table_is_a_named_absence_not_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED)
            found, detail = read(root)
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["stops"], 0)
            self.assertIsNone(detail["routes"])
            text = "\n".join(found.lines)
            self.assertIn("no routing table declared", text)

    def test_stops_read_reports_no_table_as_none(self):
        steps, problems, _seeds = parse_declaration(SHIPPED)
        self.assertEqual(problems, [])
        routes, stop_problems = stops_read(SHIPPED, steps)
        self.assertIsNone(routes)
        self.assertEqual(stop_problems, [])

    def test_a_project_step_routes_like_any_other(self):
        text = (
            SHIPPED
            + "  triage:\n"
            + "    kind: command\n"
            + "    run: gameright status lag-check\n"
            + "    needs: [record]\n"
            + TABLE.replace(
                "  prove:\n", "  triage:\n    failed: retry\n  prove:\n"
            )
        )
        problems = problems_of(text)
        self.assertEqual(problems, [])


class CoverageTests(unittest.TestCase):
    def test_a_missing_row_is_an_unrouted_stop(self):
        text = SHIPPED + TABLE.replace(PARK_UNPROVED, "")
        problems = problems_of(text)
        self.assertTrue(
            any("prove/unproved" in p and "unrouted" in p for p in problems),
            problems,
        )

    def test_a_step_with_no_entry_owes_every_outcome(self):
        text = SHIPPED + TABLE.replace("  gather:\n    failed: retry\n", "")
        problems = problems_of(text)
        self.assertTrue(
            any("gather/failed" in p and "unrouted" in p for p in problems),
            problems,
        )

    def test_the_check_fails_over_an_unrouted_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), SHIPPED + TABLE.replace(PARK_UNPROVED, ""))
            found, _detail = read(root)
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertEqual(found.fields["state"], "defective")

    def test_an_invalid_row_is_not_also_called_unrouted(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed: bounce\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("not a disposition" in p for p in problems), problems)
        self.assertFalse(
            any("gather/failed" in p and "unrouted" in p for p in problems),
            problems,
        )

    def test_a_disabled_step_owes_no_rows(self):
        text = (
            SHIPPED.replace(
                "  prove:\n    kind: harness\n    impl: prove-cases\n",
                "  prove:\n    kind: harness\n    impl: prove-cases\n"
                "    enabled: false\n    why: baseline week\n",
            )
            + TABLE.replace("  prove:\n", "  prove:\n").replace(
                PARK_PROVE_FAILED + PARK_UNPROVED, ""
            ).replace(
                "    fail:\n      route: re-enter\n      step: implement\n", ""
            )
        )
        problems = problems_of(text)
        self.assertEqual(problems, [])

    def test_rows_for_a_disabled_step_stand_ready(self):
        text = SHIPPED.replace(
            "    impl: prove-cases\n    language: flow/prove\n",
            "    impl: prove-cases\n    language: flow/prove\n"
            "    enabled: false\n",
        ) + TABLE
        problems = problems_of(text)
        self.assertEqual(problems, [])


class DriftTests(unittest.TestCase):
    def test_a_row_for_an_undeclared_step_refuses(self):
        text = SHIPPED + TABLE + "  sweep:\n    failed: retry\n"
        problems = problems_of(text)
        self.assertTrue(
            any("'sweep'" in p and "does not declare" in p for p in problems),
            problems,
        )

    def test_a_verdict_outcome_on_a_plain_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed: retry\n    fail: retry\n",
        )
        problems = problems_of(text)
        self.assertTrue(
            any("gather/fail" in p and "cannot return" in p for p in problems),
            problems,
        )

    def test_a_duplicate_step_entry_refuses(self):
        text = SHIPPED + TABLE + "  gather:\n    failed: retry\n"
        problems = problems_of(text)
        self.assertTrue(
            any("'gather'" in p and "more than once" in p for p in problems),
            problems,
        )

    def test_a_duplicate_row_refuses(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed: retry\n    failed: retry\n",
        )
        problems = problems_of(text)
        self.assertTrue(
            any("gather/failed" in p and "more than once" in p for p in problems),
            problems,
        )

    def test_an_empty_table_refuses(self):
        problems = problems_of(SHIPPED + "stops: {}\n")
        self.assertTrue(any("declares no rows" in p for p in problems), problems)

    def test_a_non_mapping_table_refuses(self):
        problems = problems_of(SHIPPED + "stops: [retry]\n")
        self.assertTrue(any("not a mapping" in p for p in problems), problems)


class RowShapeTests(unittest.TestCase):
    def test_an_unknown_disposition_refuses(self):
        text = SHIPPED + TABLE.replace("failed: retry", "failed: bounce", 1)
        problems = problems_of(text)
        self.assertTrue(any("not a disposition" in p for p in problems), problems)

    def test_retry_carries_no_payload(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed:\n      route: retry\n      step: implement\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("carries no payload" in p for p in problems), problems)

    def test_reenter_names_no_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "    fail:\n      route: re-enter\n      step: implement\n",
            "    fail:\n      route: re-enter\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("names no step" in p for p in problems), problems)

    def test_reenter_an_undeclared_step_refuses(self):
        text = SHIPPED + TABLE.replace("step: implement", "step: sweep")
        problems = problems_of(text)
        self.assertTrue(
            any("'sweep'" in p and "does not declare" in p for p in problems),
            problems,
        )

    def test_reenter_its_own_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "  implement:\n    failed: retry\n",
            "  implement:\n    failed:\n      route: re-enter\n      step: implement\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("its own step" in p for p in problems), problems)

    def test_reenter_a_later_step_refuses(self):
        text = SHIPPED + TABLE.replace(
            "  gather:\n    failed: retry\n",
            "  gather:\n    failed:\n      route: re-enter\n      step: prove\n",
        )
        problems = problems_of(text)
        self.assertTrue(any("declared" in p and "after" in p for p in problems), problems)

    def test_park_missing_a_part_refuses(self):
        text = SHIPPED + TABLE.replace(
            "      deadline: Before the change is called proved.\n", ""
        )
        problems = problems_of(text)
        self.assertTrue(
            any("no deadline" in p for p in problems), problems
        )

    def test_a_bare_park_refuses_for_its_missing_parts(self):
        text = SHIPPED + TABLE.replace(PARK_UNPROVED, "    unproved: park\n")
        problems = problems_of(text)
        self.assertTrue(any("no question" in p for p in problems), problems)

    def test_a_row_of_no_shape_refuses(self):
        text = SHIPPED + TABLE.replace("failed: retry", "failed: [retry]", 1)
        problems = problems_of(text)
        self.assertTrue(any("one word" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
