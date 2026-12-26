from flowreviewkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.agentroutes import PRESETS
from gameright.core.flowreview import execute_review, pick_seat, read_verdict, route_distance
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from flowreviewkit import APPROACH, APPROVE, NOW, PATCH, ROUTES_NO_PROFILES, TASK, built_tree, deposit, fake_builder, profile, review_of, run_review, write_tree


class PickSeatTests(unittest.TestCase):
    def test_route_distance_names_the_differing_axes(self):
        self.assertEqual(
            route_distance(PRESETS["local"], PRESETS["cloud"]),
            ("reach", "code"),
        )
        self.assertEqual(
            route_distance(PRESETS["local"], PRESETS["web"]),
            ("reach", "code", "execution", "persistence"),
        )
        self.assertEqual(
            route_distance(PRESETS["local"], PRESETS["local"]), ())

    def test_the_farthest_seat_wins(self):
        builder = profile("local-builder", "local")
        roster = [
            builder,
            profile("cloud-reviewer", "cloud"),
            profile("web-reviewer", "web"),
        ]
        seat = pick_seat(builder, roster)
        self.assertEqual(seat["reviewer"].name, "web-reviewer")
        self.assertEqual(seat["disposition"], "opposite-route")
        self.assertEqual(
            seat["distance"],
            ("reach", "code", "execution", "persistence"),
        )
        self.assertIn("greatest route distance", seat["reason"])

    def test_a_tie_breaks_by_declaration_order(self):
        builder = profile("local-builder", "local")
        roster = [
            builder,
            profile("cloud-first", "cloud"),
            profile("cloud-second", "cloud"),
        ]
        seat = pick_seat(builder, roster)
        self.assertEqual(seat["reviewer"].name, "cloud-first")
        self.assertIn("cloud-second", seat["reason"])
        self.assertIn("declaration order breaks the tie", seat["reason"])

    def test_a_same_route_seat_differs_in_engine_alone(self):
        builder = profile("local-builder", "local")
        roster = [builder, profile("local-reviewer", "local")]
        seat = pick_seat(builder, roster)
        self.assertEqual(seat["reviewer"].name, "local-reviewer")
        self.assertEqual(seat["disposition"], "opposite-engine")
        self.assertEqual(seat["distance"], ())
        self.assertIn("differs in engine alone", seat["reason"])

    def test_a_builder_only_roster_names_the_same_engine_disposition(self):
        builder = profile("local-builder", "local")
        seat = pick_seat(builder, [builder])
        self.assertEqual(seat["reviewer"].name, "local-builder")
        self.assertEqual(seat["disposition"], "same-engine")
        self.assertIn("same-engine", seat["reason"])
        self.assertIn("rather than fallen back to silently", seat["reason"])


class ReadVerdictTests(unittest.TestCase):
    def test_approve_on_the_first_line_approves(self):
        form, paths, problem = read_verdict(APPROVE)
        self.assertEqual((form, paths, problem), ("approved", [], ""))

    def test_approve_may_follow_blank_lines_and_carry_prose(self):
        form, _paths, _problem = read_verdict(
            "\n\nAPPROVE\nThe rest is commentary.\n")
        self.assertEqual(form, "approved")

    def test_approved_is_not_approve(self):
        form, _paths, problem = read_verdict("APPROVED\n")
        self.assertEqual(form, "")
        self.assertIn("APPROVE on the first line", problem)

    def test_a_patch_speaks_with_its_paths(self):
        form, paths, problem = read_verdict(PATCH)
        self.assertEqual(form, "patch")
        self.assertEqual(paths, ["src/receipts.py"])
        self.assertEqual(problem, "")

    def test_plain_prose_speaks_no_verdict(self):
        form, _paths, problem = read_verdict(
            "This looks fine to me, ship it.\n")
        self.assertEqual(form, "")
        self.assertIn("neither verdict form", problem)


class RefusalTests(unittest.TestCase):
    def test_no_run_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-run")

    def test_a_run_without_implement_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            status, lines, _fields, _record = execute_gather(
                root, root / "design" / "flow.yaml", task=TASK,
                run_id="run1", moment=NOW, packet_builder=fake_builder,
            )
            self.assertEqual(status, "PASS", lines)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-implement")

    def test_an_awaiting_implement_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp))
            execute_gather(
                root, root / "design" / "flow.yaml", task=TASK,
                run_id="run1", moment=NOW, packet_builder=fake_builder,
            )
            execute_step(
                root, root / "design" / "flow.yaml",
                step_name="understand", task=TASK, run_id="run1",
                moment=NOW, agent_executor=deposit(APPROACH),
            )
            status, lines, _fields, _record = execute_step(
                root, root / "design" / "flow.yaml",
                step_name="implement", task=TASK, run_id="run1",
                moment=NOW,
            )
            self.assertEqual(status, "INFO", lines)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "implement-not-done")

    def test_an_undeclared_builder_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, builder_name="nobody")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "builder-undeclared")
            self.assertIn("local-builder", "\n".join(lines))

    def test_no_builder_named_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, builder_name=None)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-builder")

    def test_a_roster_without_profiles_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp, ROUTES_NO_PROFILES)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-roster")

    def test_no_routes_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp, None)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "no-roster")

    def test_a_task_mismatch_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, task="A different task")
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "task-mismatch")

    def test_a_different_builder_at_completion_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            run_review(root)
            status, lines, fields, _record = run_review(
                root, builder_name="cloud-reviewer",
                agent_executor=deposit(APPROVE))
            self.assertEqual(status, "FAIL", lines)
            self.assertEqual(fields["error"], "builder-mismatch")
            self.assertEqual(review_of(root)["state"], "awaiting")
