"""The opposite-route review (issue #746): the reviewer
seat is chosen by route distance from the builder over the
profiles a tree declares — the farthest seat wins, ties
break by declaration order, a seat differing only in engine
is the opposite-engine disposition, and a roster naming no
profile but the builder seats the builder under the named
same-engine disposition rather than a silent fallback. The
seat and its reason stand denominated on the flow record;
the review completes under ADE's verdict grammar — APPROVE
on the first line, or a patch — and a deposit speaking
neither records a failed review. The surfaces: the handler,
a CLI dispatch, the MCP write classification.

Fixture trees are temporary directories carrying a written
flow declaration and a routes declaration; the pipeline
runs through its own runners with stub executors, so the
review seats over a real run's sealed diff.
"""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli, definitions, flowreview, mcp
from gameright.core.agentroutes import PRESETS
from gameright.core.contract import Reporter
from gameright.core.flowreview import execute_review, pick_seat, read_verdict, route_distance
from gameright.core.flowrun import execute_gather
from gameright.core.flowsteps import execute_step
from gameright.core.registry import Context, Registry
from gameright.core.routedecl import Profile

NOW = datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc)
TASK = "Fix the receipts gate watermark race"

ASSEMBLY = """\
steps:
  gather:
    kind: harness
    impl: assembly
    language: flow-gather-assembly
  understand:
    kind: agent
    language: flow-understand
    needs: [packet, task]
    produces: [approach]
  implement:
    kind: agent
    language: flow-implement
    needs: [task, approach]
    produces: [diff]
  prove:
    kind: harness
    impl: prove-cases
    language: flow-prove
"""

CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| receipts gate — the hourly receipts completeness gate | `src/receipts.py` |
"""

ROUTES = """\
boot:
  routes:
    local:
    cloud:
    web:
  profiles:
    local-builder:
      route: local
    cloud-reviewer:
      route: cloud
    web-reviewer:
      route: web
"""

ROUTES_ENGINE_ONLY = """\
boot:
  routes:
    local:
  profiles:
    local-builder:
      route: local
    local-reviewer:
      route: local
"""

ROUTES_SAME_ONLY = """\
boot:
  routes:
    local:
  profiles:
    local-builder:
      route: local
"""

ROUTES_NO_PROFILES = """\
boot:
  routes:
    local:
"""

APPROACH = (
    "The receipts gate holds its watermark across the batch.\n\n"
    "Approach: name the race in the gate's read, then order the "
    "watermark write after the batch closes.\n"
)

DIFF = (
    "diff --git a/src/receipts.py b/src/receipts.py\n"
    "--- a/src/receipts.py\n"
    "+++ b/src/receipts.py\n"
    "@@ -1 +1 @@\n"
    "-watermark written at batch open\n"
    "+watermark written at batch close\n"
)

PATCH = (
    "diff --git a/src/receipts.py b/src/receipts.py\n"
    "--- a/src/receipts.py\n"
    "+++ b/src/receipts.py\n"
    "@@ -1 +1 @@\n"
    "-watermark written at batch close\n"
    "+watermark written when the batch receipt is filed\n"
)

APPROVE = "APPROVE — the diff does what the approach names.\n"


def profile(name, route):
    return Profile(name=name, route=route, vector=dict(PRESETS[route]))


def write_tree(root: Path, routes: str | None = ROUTES) -> Path:
    design = root / "design"
    design.mkdir(parents=True, exist_ok=True)
    (design / "flow.yaml").write_text(ASSEMBLY, encoding="utf-8", newline="\n")
    (design / "code-map.md").write_text(CODEMAP, encoding="utf-8", newline="\n")
    if routes is not None:
        (design / "routes.yaml").write_text(routes, encoding="utf-8", newline="\n")
    return root


class FakePacket:
    def __init__(self, lines, missing=()):
        self.lines = lines
        self.missing = list(missing)


def fake_builder(root, target, registry):
    return FakePacket([f"# Context packet: {target}", f"body for {target}"])


def deposit(text: str):
    def run(assignment):
        assignment["artefact_path"].write_text(text, encoding="utf-8", newline="\n")
    return run


def deposit_nothing(assignment):
    return None


def deposit_empty(assignment):
    assignment["artefact_path"].write_text("", encoding="utf-8")


def record_of(root: Path, run_id: str = "run1") -> dict:
    path = root / "flow-runs" / run_id / "record.json"
    return json.loads(path.read_text(encoding="utf-8"))


def review_of(root: Path, run_id: str = "run1") -> dict:
    reviews = record_of(root, run_id).get("reviews") or []
    if not reviews:
        raise AssertionError("no review stands in the record")
    return reviews[0]


def build_run(root: Path) -> Path:
    status, lines, _fields, _record = execute_gather(
        root, root / "design" / "flow.yaml", task=TASK,
        run_id="run1", moment=NOW, packet_builder=fake_builder,
    )
    assert status == "PASS", lines
    status, lines, _fields, _record = execute_step(
        root, root / "design" / "flow.yaml", step_name="understand",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(APPROACH),
    )
    assert status == "PASS", lines
    status, lines, _fields, _record = execute_step(
        root, root / "design" / "flow.yaml", step_name="implement",
        task=TASK, run_id="run1", moment=NOW,
        agent_executor=deposit(DIFF),
    )
    assert status == "PASS", lines
    return root


def built_tree(tmp: str, routes: str | None = ROUTES) -> Path:
    return build_run(write_tree(Path(tmp), routes))


def run_review(root: Path, **kwargs):
    kwargs.setdefault("task", None)
    kwargs.setdefault("run_id", "run1")
    kwargs.setdefault("builder_name", "local-builder")
    kwargs.setdefault("moment", NOW)
    return execute_review(root, **kwargs)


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


class ReviewRunTests(unittest.TestCase):
    def test_seating_denominates_the_seat_on_the_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            self.assertEqual(fields["reviewer"], "web-reviewer")
            self.assertEqual(fields["disposition"], "opposite-route")
            entry = review_of(root)
            self.assertEqual(entry["act"], "review")
            self.assertEqual(entry["state"], "awaiting")
            self.assertEqual(entry["builder"]["profile"], "local-builder")
            self.assertEqual(entry["builder"]["route"], "local")
            seat = entry["seat"]
            self.assertEqual(seat["reviewer"], "web-reviewer")
            self.assertEqual(seat["route"], "web")
            self.assertEqual(
                seat["distance"],
                ["reach", "code", "execution", "persistence"])
            self.assertIn("greatest route distance", seat["reason"])
            judged = entry["reviews"]
            self.assertEqual(judged["step"], "implement")
            self.assertEqual(judged["attempt"], 1)
            data = DIFF.encode("utf-8")
            self.assertEqual(
                judged["diff"]["sha256"],
                hashlib.sha256(data).hexdigest())
            self.assertEqual(judged["diff"]["bytes"], len(data))
            self.assertEqual(
                entry["assignment"]["artefact"],
                "flow-runs/run1/review.md")
            body = "\n".join(lines)
            self.assertIn("opposite-route", body)
            self.assertIn("web-reviewer", body)

    def test_an_awaiting_review_rerenders_without_a_second_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            run_review(root)
            status, lines, fields, _record = run_review(
                root, builder_name=None)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["state"], "awaiting")
            self.assertEqual(len(record_of(root)["reviews"]), 1)

    def test_an_approve_deposit_completes_the_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, agent_executor=deposit(APPROVE))
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["verdict"], "approved")
            data = APPROVE.encode("utf-8")
            self.assertEqual(
                fields["sha256"], hashlib.sha256(data).hexdigest())
            entry = review_of(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(entry["verdict"]["form"], "approved")
            self.assertEqual(
                entry["verdict"]["artefact"]["path"],
                "flow-runs/run1/review.md")
            self.assertEqual(
                entry["verdict"]["artefact"]["sha256"],
                hashlib.sha256(data).hexdigest())

    def test_a_patch_deposit_completes_with_its_paths_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, fields, _record = run_review(
                root, agent_executor=deposit(PATCH))
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["verdict"], "patch")
            entry = review_of(root)
            self.assertEqual(entry["state"], "done")
            self.assertEqual(entry["verdict"]["form"], "patch")
            self.assertEqual(
                entry["verdict"]["paths"], ["src/receipts.py"])
            self.assertIn("a patch", "\n".join(lines))

    def test_a_done_review_reports_its_standing_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            run_review(root, agent_executor=deposit(APPROVE))
            status, lines, fields, _record = run_review(
                root, builder_name=None)
            self.assertEqual(status, "PASS", lines)
            self.assertEqual(fields["state"], "done")
            self.assertEqual(fields["verdict"], "approved")
            self.assertEqual(len(record_of(root)["reviews"]), 1)

    def test_a_deposit_speaking_no_verdict_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, _fields, _record = run_review(
                root, agent_executor=deposit("Looks fine to me.\n"))
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("neither verdict form", entry["detail"])

    def test_a_session_depositing_nothing_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, _fields, _record = run_review(
                root, agent_executor=deposit_nothing)
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("produced no review", entry["detail"])

    def test_an_empty_deposit_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, lines, _fields, _record = run_review(
                root, agent_executor=deposit_empty)
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("is empty", entry["detail"])

    def test_a_vanished_diff_records_a_failed_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            (root / "flow-runs" / "run1" / "diff.patch").unlink()
            status, lines, _fields, _record = run_review(root)
            self.assertEqual(status, "FAIL", lines)
            entry = review_of(root)
            self.assertEqual(entry["state"], "failed")
            self.assertIn("does not stand in the tree", entry["detail"])

    def test_the_same_engine_disposition_seats_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp, ROUTES_SAME_ONLY)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["disposition"], "same-engine")
            self.assertEqual(fields["reviewer"], "local-builder")
            entry = review_of(root)
            self.assertEqual(entry["seat"]["disposition"], "same-engine")
            self.assertIn("same-engine", "\n".join(lines))

    def test_the_engine_only_disposition_seats_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp, ROUTES_ENGINE_ONLY)
            status, lines, fields, _record = run_review(root)
            self.assertEqual(status, "INFO", lines)
            self.assertEqual(fields["disposition"], "opposite-engine")
            self.assertEqual(fields["reviewer"], "local-reviewer")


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


class SurfaceTests(unittest.TestCase):
    def run_handler(self, root: Path, **arg_overrides):
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        args = SimpleNamespace(
            root=str(root), task="", task_file="", run="run1",
            builder="local-builder", verdict="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        ctx = Context(registry.get("flow", "review"), args, out, registry)
        status, fields = flowreview.flow_review(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_handler_seats_and_completes_by_deposit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, fields, out = self.run_handler(root)
            self.assertEqual(status, "INFO", out)
            self.assertEqual(fields["state"], "awaiting")
            verdict_file = Path(tmp) / "session-review.md"
            verdict_file.write_text(APPROVE, encoding="utf-8", newline="\n")
            status, fields, out = self.run_handler(
                root, builder="", verdict=str(verdict_file))
            self.assertEqual(status, "PASS", out)
            self.assertEqual(fields["verdict"], "approved")
            self.assertEqual(review_of(root)["state"], "done")

    def test_the_handler_refuses_without_a_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            status, fields, out = self.run_handler(root, run="")
            self.assertEqual(status, "FAIL", out)
            self.assertEqual(fields["error"], "no-run")

    def test_the_review_command_is_a_write_for_mcp(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("flow", "review")
        self.assertTrue(mcp.command_writes(command, {}))
        self.assertEqual(mcp.ACCESS["flow review"], "write")

    def test_the_command_dispatches_through_the_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = built_tree(tmp)
            stream = io.StringIO()
            code = cli.main(
                ["flow", "review",
                 "--root", str(root),
                 "--run", "run1",
                 "--builder", "local-builder"],
                stream=stream,
                log_root=Path(tmp) / "logs",
            )
            output = stream.getvalue()
            self.assertEqual(code, 0, output)
            self.assertIn("awaiting", output)
            self.assertIn("RESULT", output)


if __name__ == "__main__":
    unittest.main()
